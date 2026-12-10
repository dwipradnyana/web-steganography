# Web Steganography

Aplikasi web (Vue + Flask) untuk menyembunyikan pesan teks di gambar JPEG memakai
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

Butuh Python 3.12 dan Node.js 22. Persiapan, cukup sekali:

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
cd frontend
npm install
npm run build
cd ..
```

Menjalankan aplikasi:

```powershell
.venv\Scripts\python.exe app.py
```

Buka http://127.0.0.1:5000. Foto dan pesan tidak disimpan di server.

Jangan edit atau kompres ulang gambar hasil (misalnya dikirim sebagai foto lewat
aplikasi chat), karena pesan di dalamnya akan rusak.

Batasan: foto JPG atau PNG maksimal 16 megapiksel dan 10 MB. Panjang pesan yang muat
tergantung detail dan quality fotonya. Batasnya dihitung dalam byte UTF-8, jadi huruf
beraksen dan emoji memakan 2 sampai 4.

## Mengubah tampilan

Kode tampilan ada di `frontend/src`. Jalankan `app.py` seperti di atas, lalu di terminal
lain:

```powershell
cd frontend
npm run dev
```

Buka alamat yang ditampilkan Vite. Perubahan langsung terlihat. Setelah selesai, jalankan
`npm run build` supaya Flask memakai versi terbaru.

## API

| Alamat | Isian | Jawaban |
|---|---|---|
| `POST /api/capacity` | `photo`, `quality` | Jumlah byte yang muat |
| `POST /api/hide` | `photo`, `message`, `password`, `quality` (50 atau 80) | Satu JSON per baris: progres, lalu hasil beserta MSE dan PSNR |
| `POST /api/read` | `photo`, `password` | Pesan, atau 404 |

Untuk mode debug saat development, jalankan `$env:FLASK_DEBUG = "1"` dulu. Jangan
dipakai di server publik.

## Test

```powershell
.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.venv\Scripts\python.exe -m pytest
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

Font Gabarito dan Patrick Hand memakai lisensi OFL.
