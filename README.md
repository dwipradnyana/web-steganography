# Image Steganography with F3 and Simulated Annealing

A web app (Vue and Flask) that hides text messages in JPEG images, using the F3 algorithm
on the DCT coefficients, and reads them back with a password.

![Writing a message on the back of a photo](docs/write-message.jpg)

## Features

- Hides messages in JPG or PNG photos, including emoji and accented letters
- Encrypts the message with a password (AES-256-GCM)
- Uses Simulated Annealing to find the embedding order that changes the photo the least
- Shows how long a message can be as soon as a photo is chosen
- Shows the MSE, the PSNR and a map of the changed pixels, compared with plain F3
- Works on desktop and phone screens
- Does not store photos or messages on the server

## Screenshots

| Result and measurements | Reading a message | On a phone |
|---|---|---|
| <img src="docs/result.jpg" alt="Result page with a table of PSNR and MSE" width="380"> | <img src="docs/read-message.jpg" alt="A message that was read from a photo" width="380"> | <img src="docs/phone.jpg" alt="The message form on a phone screen" width="180"> |

## Technology

| Part | Built with |
|---|---|
| Frontend | Vue 3, TypeScript, Vite |
| Backend | Python, Flask |
| Image processing | NumPy, Pillow, and a custom JPEG encoder and decoder |
| Encryption | cryptography (AES-256-GCM), scrypt |
| Tests | pytest |

## How it works

1. The message is encrypted with AES-256-GCM. The key is derived from the password with
   scrypt.
2. The AC coefficients are split into 16 groups: 8 frequency ranges for luminance and 8 for
   chrominance. The password decides the order of the coefficients inside each group.
3. Simulated Annealing searches for the order of the groups with the lowest estimated MSE.
   A neighbor of a solution is the same order with two groups swapped.
4. The best order is stored in a header, so the recipient only needs the password.

The header and the encryption add 40 bytes to every message. The code is in
`app/stego_sa.py`, with the Simulated Annealing parameters at the top of the file.

## Results

PSNR against the same JPEG without a message, so it measures only the effect of the
embedding. Higher is better.

| Photo | Message | F3, quality 50 | SA, quality 50 | F3, quality 80 | SA, quality 80 |
|---|---|---|---|---|---|
| astronaut | 256 bytes | 38.35 dB | **45.23 dB** | 43.44 dB | **52.53 dB** |
| coffee | 256 bytes | 37.23 dB | **44.76 dB** | 43.01 dB | **52.30 dB** |
| chelsea | 256 bytes | 38.24 dB | **45.02 dB** | 43.82 dB | **52.28 dB** |
| astronaut | 600 bytes | 34.39 dB | **41.34 dB** | 39.88 dB | **49.13 dB** |
| coffee | 600 bytes | 32.66 dB | **40.13 dB** | 38.99 dB | **48.91 dB** |
| chelsea | 600 bytes | 34.75 dB | **39.77 dB** | 39.65 dB | **48.86 dB** |

The test photos come from the scikit-image dataset, resized to 384×256. The SA values are
the average of 10 runs with different passwords (the largest standard deviation is
0.10 dB).

Against the original photo, the PSNR improves by only 0.3 to 1.1 dB, because most of the
change comes from the JPEG compression.

## Limitations

- The message is lost if the resulting photo is edited, resized or compressed again.
- Resistance to steganalysis has not been tested.
- A forgotten password cannot be recovered.

## Project structure

```
app.py              Flask server and API
app/
  stego_sa.py       Encryption, Simulated Annealing, embedding and extraction
  jsteg_f3.py       Plain F3 for comparison, with a command line interface
  jpeg_encoder.py   JPEG encoder
  jpeg_decoder.py   JPEG decoder
  psnr.py           MSE and PSNR
  B.py              Quantization, Huffman and zigzag tables
frontend/src/       Vue interface
tests/              Automated tests
docs/               Images for this README
```

## Getting started (Windows PowerShell)

You need Python 3.12 and Node.js 22. Set up the project once:

```powershell
git clone https://github.com/dwipradnyana/web-steganography.git
cd web-steganography
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
cd frontend
npm install
npm run build
cd ..
```

Run the app:

```powershell
.venv\Scripts\python.exe app.py
```

Open http://127.0.0.1:5000.

Send the resulting photo as a file, for example as a document or an email attachment. Chat
apps that compress photos destroy the message.

Photos can be up to 16 megapixels and 10 MB. How long a message can be depends on the
detail in the photo and on the quality setting. The limit is counted in UTF-8 bytes, so
accented letters and emoji take 2 to 4.

## Changing the interface

The interface is in `frontend/src`. Run `app.py` as described above, then in another
terminal:

```powershell
cd frontend
npm run dev
```

Open the address that Vite shows. Changes appear immediately. When you are done, run
`npm run build` so that Flask serves the new version.

## API

| Endpoint | Fields | Response |
|---|---|---|
| `POST /api/capacity` | `photo`, `quality` | The number of bytes that fit |
| `POST /api/hide` | `photo`, `message`, `password`, `quality` (50 or 80) | One JSON object per line: progress, then the result with its MSE and PSNR |
| `POST /api/read` | `photo`, `password` | The message, or 404 |

To run Flask in debug mode during development, set `$env:FLASK_DEBUG = "1"` first. Do not
use it on a public server.

## Running the tests

```powershell
.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.venv\Scripts\python.exe -m pytest
```

## Plain F3 on the command line

These commands use F3 without a password and without Simulated Annealing, for comparison.
The web app cannot read their output, and they cannot read the output of the web app.

```powershell
.venv\Scripts\python.exe app/jsteg_f3.py encode -i photo.jpg -f message.txt -o stego.jpg
.venv\Scripts\python.exe app/jsteg_f3.py decode -i stego.jpg
.venv\Scripts\python.exe app/psnr.py photo.jpg stego.jpg
```

## Credits

The JPEG encoder and decoder and the original F3 implementation are based on code by Jatin
Mandav and Yogy Kwan (`app/jsteg_f3.py`, `app/B.py`), with changes.

The photo in the screenshots comes from the scikit-image dataset (`data.coffee`, by Rachel
Michetti, CC0).

The Gabarito and Patrick Hand fonts are licensed under the OFL.
