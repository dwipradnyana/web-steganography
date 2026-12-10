# Web Steganography

Aplikasi web Flask untuk menyembunyikan pesan teks di gambar JPEG memakai
algoritma F3 pada koefisien DCT, lalu mengekstraknya kembali.

## Menjalankan (Windows PowerShell)

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python app.py
```

Buka http://127.0.0.1:5000. Gambar hasil disimpan di folder `download/`.

Jangan edit atau kompres ulang gambar hasil (misalnya dikirim sebagai foto lewat
aplikasi chat), karena pesan di dalamnya akan rusak.

## Test

```powershell
pip install -r requirements-dev.txt
python -m pytest
```

## CLI

```powershell
python app/jsteg_f3.py encode -i foto.jpg -f pesan.txt -o stego.jpg
python app/jsteg_f3.py decode -i stego.jpg
```
