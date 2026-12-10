import io
import os
import sys
from uuid import uuid4

from flask import Flask, render_template, request, send_from_directory
from PIL import Image, UnidentifiedImageError
from werkzeug.utils import secure_filename

app_directory = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.join(app_directory, 'app'))

import stego_sa
from jsteg_f3 import Encoder, MessageTooLong
from psnr import compare

app = Flask(__name__)

IMAGE_EXTENSIONS = {'jpg', 'jpeg'}
MESSAGE_EXTENSIONS = {'txt'}
MAX_UPLOAD_MB = 10
MAX_MEGAPIXELS = 16
QUALITIES = (50, 60, 70, 80, 90)
QUALITY_DEFAULT = 50
app.config['MAX_CONTENT_LENGTH'] = MAX_UPLOAD_MB * 1024 * 1024
app.config['MAX_FORM_MEMORY_SIZE'] = app.config['MAX_CONTENT_LENGTH']
app.config['DOWNLOAD_FOLDER'] = os.path.join(app_directory, 'download')


class InvalidInput(Exception):
    """A problem with the user's input; the text is shown on the page."""


def get_upload(field, label, extensions):
    file = request.files.get(field)
    if file is None or file.filename == '':
        raise InvalidInput(f'Please select a {label} file.')
    if file.filename.rpartition('.')[2].lower() not in extensions:
        allowed = ' or '.join(f'.{extension}' for extension in sorted(extensions, reverse=True))
        raise InvalidInput(f'The {label} must be a {allowed} file.')
    return file


def read_cover(file):
    try:
        image = Image.open(file.stream)
        width, height = image.size
        if width * height > MAX_MEGAPIXELS * 1_000_000:
            raise InvalidInput(f'The image is larger than {MAX_MEGAPIXELS} megapixels.')
        image.load()
    except (UnidentifiedImageError, Image.DecompressionBombError, OSError):
        raise InvalidInput('The cover image is not a valid image.')
    return image


def read_message():
    """Return the typed or uploaded message as UTF-8 bytes."""
    # Browsers send line breaks in a textarea as CRLF.
    typed = request.form.get('message_text', '').replace('\r\n', '\n')
    file = request.files.get('message')
    if file is None or file.filename == '':
        if not typed:
            raise InvalidInput('Please type a message or select a message file.')
        return typed.encode('utf-8')
    if typed:
        raise InvalidInput('Please type a message or select a message file, not both.')

    file = get_upload('message', 'message', MESSAGE_EXTENSIONS)
    try:
        text = file.read().decode('utf-8-sig')
    except UnicodeDecodeError:
        raise InvalidInput('The message file must be UTF-8 text.')
    if not text:
        raise InvalidInput('The message file is empty.')
    return text.encode('utf-8')


def get_quality():
    quality = request.form.get('quality', str(QUALITY_DEFAULT))
    if quality not in map(str, QUALITIES):
        raise InvalidInput('Please select a quality from the list.')
    return int(quality)


@app.context_processor
def form_defaults():
    return {'qualities': QUALITIES, 'quality_default': QUALITY_DEFAULT}


def measure(encoder, stego, message, quality):
    cover, plain_f3 = io.BytesIO(), io.BytesIO()
    encoder.write_cover(cover)
    cover_image, stego_image = Image.open(cover), Image.open(stego)
    comparisons = [
        ('Stego image vs original image', *compare(encoder.image, stego_image)),
        ('Stego image vs JPEG without message', *compare(cover_image, stego_image)),
    ]
    try:
        encoder.out = plain_f3
        encoder.write(message)
        comparisons.append(
            ('Plain F3 vs JPEG without message', *compare(cover_image, Image.open(plain_f3))))
    except MessageTooLong:
        pass
    return {
        'quality': quality,
        'message_bytes': len(message),
        'capacity_bytes': stego_sa.capacity(encoder),
        'comparisons': comparisons,
    }


def get_password():
    password = request.form.get('password', '')
    if not password:
        raise InvalidInput('Please enter a password.')
    return password


@app.errorhandler(413)
def upload_too_large(error):
    template = 'extract.html' if request.path == '/extract' else 'embed.html'
    return render_template(
        template, error=f'The upload is larger than {MAX_UPLOAD_MB} MB.'), 413


@app.route("/")
def index():
    return render_template("home.html")


@app.route('/embed', methods=['POST', 'GET'])
def encode():
    if request.method == 'GET':
        return render_template('embed.html')

    try:
        file = get_upload('file', 'cover image', IMAGE_EXTENSIONS)
        data = read_message()
        quality = get_quality()
        password = get_password()
        image = read_cover(file)
    except InvalidInput as error:
        return render_template('embed.html', form=request.form, error=error)

    try:
        # The encoder output must be stored as is: saving it again through PIL
        # would recompress the JPEG and destroy the embedded message.
        stego = io.BytesIO()
        encoder = Encoder(image, quality, stego)
        stego_sa.embed(encoder, data, password, stego)
        metrics = measure(encoder, stego, data, quality)
    except MessageTooLong as error:
        return render_template('embed.html', form=request.form, error=(
            f'The message is too long: it is {len(data)} bytes, but only about '
            f'{error.capacity} bytes fit in this image.'))
    except Exception:
        app.logger.exception('Embedding failed')
        return render_template(
            'embed.html', form=request.form,
            error='The message could not be embedded in this image.')

    stem = os.path.splitext(secure_filename(file.filename))[0] or 'image'
    filename = f'stego_{stem}_{uuid4().hex}.jpg'
    os.makedirs(app.config['DOWNLOAD_FOLDER'], exist_ok=True)
    with open(os.path.join(app.config['DOWNLOAD_FOLDER'], filename), 'wb') as output:
        output.write(stego.getvalue())

    return render_template('embed.html', stego_filename=filename, metrics=metrics)


@app.route('/download/<filename>')
def download(filename):
    return send_from_directory(app.config['DOWNLOAD_FOLDER'], filename)


@app.route("/extract", methods=['POST', 'GET'])
def decode():
    if request.method == 'GET':
        return render_template('extract.html')

    try:
        file = get_upload('file', 'stego image', IMAGE_EXTENSIONS)
        password = get_password()
    except InvalidInput as error:
        return render_template('extract.html', error=error)

    try:
        message = stego_sa.extract(file.read(), password).decode('utf-8')
    except (stego_sa.MessageNotFound, UnicodeDecodeError) as error:
        app.logger.info('Extraction failed: %r', error)
        return render_template('extract.html', error=(
            'No readable message was found. The password is wrong, or the image '
            'has no message or was changed after embedding.'))

    return render_template('extract.html', decoded_message=message)


if __name__ == "__main__":
    app.run(debug=os.environ.get('FLASK_DEBUG') == '1')
