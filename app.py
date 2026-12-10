import base64
import io
import json
import os
import queue
import sys
import threading

from flask import Flask, request, send_from_directory
from PIL import Image, ImageChops, UnidentifiedImageError
from werkzeug.utils import secure_filename

app_directory = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.join(app_directory, 'app'))

import stego_sa
from jsteg_f3 import Encoder, MessageTooLong
from psnr import compare

FRONTEND = os.path.join(app_directory, 'frontend', 'dist')
app = Flask(__name__, static_folder=FRONTEND, static_url_path='')

IMAGE_EXTENSIONS = {'jpg', 'jpeg', 'png'}
QUALITIES = (50, 80)
QUALITY_DEFAULT = 80
PREVIEW_SIZE = (1200, 1200)
DIFFERENCE_GAIN = 64
MAX_UPLOAD_MB = 10
MAX_MEGAPIXELS = 16
app.config['MAX_CONTENT_LENGTH'] = MAX_UPLOAD_MB * 1024 * 1024
app.config['MAX_FORM_MEMORY_SIZE'] = app.config['MAX_CONTENT_LENGTH']


class InvalidInput(Exception):
    """A problem with the user's input; the text is shown next to `field`."""

    def __init__(self, field, text):
        super().__init__(text)
        self.field = field


class Cancelled(Exception):
    """The browser closed the connection."""


@app.errorhandler(InvalidInput)
def invalid_input(error):
    return {'error': str(error), 'field': error.field}, 400


@app.errorhandler(413)
def upload_too_large(error):
    return {'error': f'This photo is larger than {MAX_UPLOAD_MB} MB.', 'field': 'photo'}, 413


def get_photo():
    file = request.files.get('photo')
    if file is None or file.filename == '':
        raise InvalidInput('photo', 'Choose a photo.')
    return file


def read_cover(file):
    if file.filename.rpartition('.')[2].lower() not in IMAGE_EXTENSIONS:
        raise InvalidInput('photo', 'Choose a JPG or PNG photo.')
    try:
        image = Image.open(file.stream)
        width, height = image.size
        if width * height > MAX_MEGAPIXELS * 1_000_000:
            raise InvalidInput('photo', f'This photo is larger than {MAX_MEGAPIXELS} megapixels.')
        image.load()
    except (UnidentifiedImageError, Image.DecompressionBombError, OSError, SyntaxError):
        raise InvalidInput('photo', 'This file is not a photo we can read.')
    return image


def get_password():
    password = request.form.get('password', '')
    if not password:
        raise InvalidInput('password', 'Enter a password.')
    return password


def get_quality():
    quality = request.form.get('quality', str(QUALITY_DEFAULT))
    if quality not in map(str, QUALITIES):
        raise InvalidInput('quality', 'Choose a quality from the list.')
    return int(quality)


def data_url(jpeg):
    return 'data:image/jpeg;base64,' + base64.b64encode(jpeg).decode()


def preview_url(image):
    image = image.copy()
    image.thumbnail(PREVIEW_SIZE)
    buffer = io.BytesIO()
    image.save(buffer, 'JPEG', quality=95, subsampling=0)
    return data_url(buffer.getvalue())


def difference(cover_image, stego_image):
    """Return the changed pixels on black, amplified to make them visible."""
    return ImageChops.difference(cover_image, stego_image).point(
        lambda value: min(value * DIFFERENCE_GAIN, 255))


def measure(encoder, stego, message):
    """Compare the result, and plain F3 with the same message, with two references."""
    cover = io.BytesIO()
    encoder.write_cover(cover)
    cover_image, stego_image = Image.open(cover), Image.open(stego)

    def method(name, image):
        message_only = compare(cover_image, image)
        original = compare(encoder.image, image)
        # JSON has no infinity: None means that the images are identical.
        return {
            'name': name,
            'message_only': {'mse': message_only[0], 'psnr': finite(message_only[1])},
            'original': {'mse': original[0], 'psnr': finite(original[1])},
        }

    methods = [method('Simulated Annealing', stego_image)]
    try:
        encoder.out = io.BytesIO()
        encoder.write(message)
        methods.append(method('Plain F3', Image.open(encoder.out)))
    except MessageTooLong:
        pass
    return {
        'methods': methods,
        'before': preview_url(cover_image),
        'changes': preview_url(difference(cover_image, stego_image)),
        'gain': DIFFERENCE_GAIN,
    }


def finite(value):
    return None if value == float('inf') else value


def hide_message(image, message, password, quality, filename, report):
    """Hide `message` and return the result; `report` gets a step (1-4) and a share (0-1)."""
    report(1, 0)
    stego = io.BytesIO()
    encoder = Encoder(image, quality, stego)
    report(2, 0.3)
    # The encoder output must be sent as is: saving it again through PIL
    # would recompress the JPEG and destroy the embedded message.
    stego_sa.embed(
        encoder, message, password, stego,
        on_progress=lambda done: report(3, 0.35 + 0.5 * done))
    report(4, 0.85)
    stem = os.path.splitext(secure_filename(filename))[0] or 'photo'
    return {
        'photo': data_url(stego.getvalue()),
        'filename': f'{stem}-hidden.jpg',
        'quality': quality,
        'used': len(message),
        'capacity': stego_sa.capacity(encoder),
        'measurements': measure(encoder, stego, message),
    }


@app.post('/api/capacity')
def capacity():
    """Tell how many bytes fit in the photo, before anything is hidden."""
    encoder = Encoder(read_cover(get_photo()), get_quality(), io.BytesIO())
    return {'capacity': stego_sa.capacity(encoder)}


@app.post('/api/hide')
def hide():
    """Stream one JSON object per line: progress, then a result or an error."""
    photo = get_photo()
    message = request.form.get('message', '').replace('\r\n', '\n').encode('utf-8')
    if not message:
        raise InvalidInput('message', 'Write a message.')
    job = (read_cover(photo), message, get_password(), get_quality(), photo.filename)

    events = queue.Queue()
    cancelled = threading.Event()

    def report(step, done):
        if cancelled.is_set():
            raise Cancelled
        events.put({'step': step, 'done': done})

    def work():
        try:
            events.put({'result': hide_message(*job, report)})
        except Cancelled:
            pass
        except MessageTooLong as error:
            events.put({'field': 'message', 'error': (
                f'The message is too long. Only about {error.capacity} characters fit.')})
        except Exception:
            app.logger.exception('Hiding failed')
            events.put({'field': 'photo', 'error': 'The message could not be hidden in this photo.'})

    def stream():
        threading.Thread(target=work, daemon=True).start()
        try:
            while True:
                event = events.get()
                yield json.dumps(event) + '\n'
                if 'step' not in event:
                    return
        finally:
            cancelled.set()

    return app.response_class(stream(), mimetype='application/x-ndjson')


@app.post('/api/read')
def read():
    photo = get_photo()
    password = get_password()
    try:
        return {'message': stego_sa.extract(photo.read(), password).decode('utf-8')}
    except (stego_sa.MessageNotFound, UnicodeDecodeError) as error:
        app.logger.info('Reading failed: %r', error)
        return {'error': 'No message found.', 'field': None}, 404


@app.get('/')
@app.get('/read')
def page():
    if not os.path.exists(os.path.join(FRONTEND, 'index.html')):
        return 'The interface is not built yet. Run "npm install" and "npm run build" in frontend/.', 503
    return send_from_directory(FRONTEND, 'index.html')


if __name__ == "__main__":
    app.run(debug=os.environ.get('FLASK_DEBUG') == '1')
