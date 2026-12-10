import io
import os
import sys
from uuid import uuid4

from flask import Flask, render_template, request, send_from_directory
from PIL import Image
from werkzeug.utils import secure_filename

app_directory = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.join(app_directory, 'app'))

from jsteg_f3 import Decoder, Encoder

app = Flask(__name__)

ALLOWED_EXTENSIONS = {'jpg', 'jpeg', 'txt'}
QUALITY_DEFAULT = 50
app.config['DOWNLOAD_FOLDER'] = os.path.join(app_directory, 'download')


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def upload_error(*files):
    """Return an error message if any uploaded file is missing or unsupported."""
    if any(file is None or file.filename == '' for file in files):
        return 'Please select every required file.'
    if not all(allowed_file(file.filename) for file in files):
        return 'Unsupported file format.'
    return None


@app.route("/")
def index():
    return render_template("home.html")


@app.route('/embed', methods=['POST', 'GET'])
def encode():
    if request.method == 'GET':
        return render_template('embed.html')

    file = request.files.get('file')
    message = request.files.get('message')
    error = upload_error(file, message)
    if error:
        return render_template('embed.html', error=error)

    try:
        data = message.read().decode('utf-8')
        # The encoder output must be stored as is: saving it again through PIL
        # would recompress the JPEG and destroy the embedded message.
        stego = io.BytesIO()
        Encoder(Image.open(file.stream), QUALITY_DEFAULT, stego).write(data)
    except Exception:
        app.logger.exception('Embedding failed')
        return render_template(
            'embed.html', error='The message could not be embedded in this image.')

    stem = os.path.splitext(secure_filename(file.filename))[0] or 'image'
    filename = f'stego_{stem}_{uuid4().hex}.jpg'
    os.makedirs(app.config['DOWNLOAD_FOLDER'], exist_ok=True)
    with open(os.path.join(app.config['DOWNLOAD_FOLDER'], filename), 'wb') as output:
        output.write(stego.getvalue())

    return render_template('embed.html', stego_filename=filename)


@app.route('/download/<filename>')
def download(filename):
    return send_from_directory(app.config['DOWNLOAD_FOLDER'], filename)


@app.route("/extract", methods=['POST', 'GET'])
def decode():
    if request.method == 'GET':
        return render_template('extract.html')

    file = request.files.get('file')
    error = upload_error(file)
    if error:
        return render_template('extract.html', error=error)

    try:
        output = io.StringIO()
        Decoder(file.read(), output).read()
    except Exception:
        app.logger.exception('Extraction failed')
        return render_template(
            'extract.html', error='No readable message was found in this image.')

    return render_template('extract.html', decoded_message=output.getvalue())


if __name__ == "__main__":
    app.run(debug=True)
