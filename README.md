# Web Steganography

Aplikasi web Flask untuk menyembunyikan pesan teks di gambar JPEG memakai
algoritma F3 pada koefisien DCT, lalu mengekstraknya kembali dengan password.

## Cara kerja

1. Pesan dienkripsi dengan AES-256-GCM. Kuncinya dibuat dari password (scrypt).
2. Koefisien AC dibagi menjadi 16 kelompok: 8 rentang frekuensi untuk luminance dan
   8 untuk chrominance. Password menentukan urutan koefisien di dalam tiap kelompok.
3. Simulated Annealing mencari urutan kelompok dengan perkiraan MSE terkecil.
   Tetangga sebuah solusi adalah urutan yang dua kelompoknya ditukar.
4. Urutan terbaik disimpan di header, jadi penerima hanya butuh password.

Header dan enkripsi menambah 40 byte ke setiap pesan. Kodenya ada di
`app/stego_sa.py`, dan parameter Simulated Annealing ada di bagian atas file itu.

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

Pesan bisa diketik langsung atau diunggah sebagai file. Quality JPEG bisa dipilih dari
50 sampai 90.

Batasan: gambar `.jpg`/`.jpeg` maksimal 16 megapiksel, pesan `.txt` UTF-8, dan
total upload maksimal 10 MB. Panjang pesan yang muat tergantung detail gambarnya.

Untuk mode debug saat development, jalankan `$env:FLASK_DEBUG = "1"` dulu. Jangan
dipakai di server publik.

## Mengubah tampilan

`static/css/main.css` adalah hasil build Tailwind. Kalau memakai class baru di
`templates/` atau mengubah `static/src/input.css`, build ulang:

```powershell
npm install
npx tailwindcss -i ./static/src/input.css -o ./static/css/main.css
```

## Test

```powershell
pip install -r requirements-dev.txt
python -m pytest
```

## CLI (F3 biasa)

CLI ini memakai F3 tanpa password dan tanpa Simulated Annealing, untuk pembanding.
Hasilnya tidak bisa dibaca lewat web, dan sebaliknya.

```powershell
python app/jsteg_f3.py encode -i foto.jpg -f pesan.txt -o stego.jpg
python app/jsteg_f3.py decode -i stego.jpg
python app/psnr.py foto.jpg stego.jpg
```

## Kredit

Encoder dan decoder JPEG serta implementasi awal F3 berasal dari kode Jatin Mandav dan
Yogy Kwan (`app/jsteg_f3.py`, `app/B.py`), lalu dimodifikasi.

Foto contoh di halaman depan berasal dari dataset scikit-image (`data.coffee`, Rachel
Michetti, CC0). Font Schibsted Grotesk memakai lisensi OFL (`static/fonts/OFL.txt`).
