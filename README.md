# Steganografi Gambar dengan F3 dan Simulated Annealing

Aplikasi web (Vue dan Flask) untuk menyembunyikan pesan teks di gambar JPEG memakai
algoritma F3 pada koefisien DCT, lalu membacanya kembali dengan kata sandi.

![Menulis pesan di balik foto](docs/tulis-pesan.jpg)

## Fitur

- Menyembunyikan pesan di foto JPG atau PNG, termasuk emoji dan huruf beraksen
- Enkripsi pesan dengan kata sandi (AES-256-GCM)
- Urutan penyisipan yang dicari dengan Simulated Annealing supaya foto sesedikit mungkin
  berubah
- Informasi kapasitas pesan begitu foto dipilih
- MSE, PSNR, dan peta piksel yang berubah, dibandingkan dengan F3 biasa
- Tampilan untuk komputer dan HP
- Foto dan pesan tidak disimpan di server

## Tampilan

| Hasil dan pengukuran | Membaca pesan | Versi HP |
|---|---|---|
| <img src="docs/hasil.jpg" alt="Halaman hasil dengan tabel PSNR dan MSE" width="380"> | <img src="docs/baca-pesan.jpg" alt="Pesan yang berhasil dibaca" width="380"> | <img src="docs/versi-hp.jpg" alt="Form pesan di layar HP" width="180"> |

## Teknologi

| Bagian | Yang dipakai |
|---|---|
| Tampilan (frontend) | Vue 3, TypeScript, Vite |
| Server (backend) | Python, Flask |
| Pengolahan gambar | NumPy, Pillow, serta penulis dan pembaca JPEG sendiri |
| Enkripsi | cryptography (AES-256-GCM), scrypt |
| Pengujian | pytest |

## Cara kerja

1. Pesan dienkripsi dengan AES-256-GCM. Kuncinya dibuat dari kata sandi (scrypt).
2. Koefisien AC dibagi menjadi 16 kelompok: 8 rentang frekuensi untuk kecerahan
   (luminance) dan 8 untuk warna (chrominance). Kata sandi menentukan urutan koefisien di dalam tiap kelompok.
3. Simulated Annealing mencari urutan kelompok dengan perkiraan MSE terkecil.
   Tetangga sebuah solusi adalah urutan yang dua kelompoknya ditukar.
4. Urutan terbaik disimpan di bagian awal data (header), jadi penerima hanya butuh kata
   sandi.

Bagian awal dan enkripsi menambah 40 byte ke setiap pesan. Kodenya ada di
`app/stego_sa.py`, dan parameter Simulated Annealing ada di bagian atas file itu.

## Hasil pengujian

PSNR terhadap JPEG yang sama tanpa pesan, jadi hanya mengukur efek penyisipan. Makin
tinggi makin baik.

| Foto | Pesan | F3, kualitas 50 | SA, kualitas 50 | F3, kualitas 80 | SA, kualitas 80 |
|---|---|---|---|---|---|
| astronaut | 256 byte | 38,35 dB | **45,23 dB** | 43,44 dB | **52,53 dB** |
| coffee | 256 byte | 37,23 dB | **44,76 dB** | 43,01 dB | **52,30 dB** |
| chelsea | 256 byte | 38,24 dB | **45,02 dB** | 43,82 dB | **52,28 dB** |
| astronaut | 600 byte | 34,39 dB | **41,34 dB** | 39,88 dB | **49,13 dB** |
| coffee | 600 byte | 32,66 dB | **40,13 dB** | 38,99 dB | **48,91 dB** |
| chelsea | 600 byte | 34,75 dB | **39,77 dB** | 39,65 dB | **48,86 dB** |

Foto uji berasal dari dataset scikit-image, diperkecil menjadi 384×256. Nilai SA adalah
rata-rata 10 percobaan dengan kata sandi berbeda (simpangan baku paling besar 0,10 dB).

Terhadap foto asli, kenaikan PSNR-nya hanya 0,3 sampai 1,1 dB, karena sebagian besar
perubahan berasal dari kompresi JPEG.

## Keterbatasan

- Pesan hilang kalau gambar hasil diedit, diperkecil, atau dikompres ulang.
- Ketahanan terhadap steganalisis belum diuji.
- Kata sandi yang lupa tidak bisa dipulihkan.

## Struktur folder

```
app.py              Server Flask dan API
app/
  stego_sa.py       Enkripsi, Simulated Annealing, penyisipan, dan pembacaan pesan
  jsteg_f3.py       F3 biasa sebagai pembanding, bisa dari terminal
  jpeg_encoder.py   Penulis JPEG (encoder)
  jpeg_decoder.py   Pembaca JPEG (decoder)
  psnr.py           MSE dan PSNR
  B.py              Tabel kuantisasi, Huffman, dan zigzag
frontend/src/       Tampilan Vue
tests/              Pengujian otomatis
docs/               Gambar untuk README
```

## Menjalankan (Windows PowerShell)

Butuh Python 3.12 dan Node.js 22. Persiapan, cukup sekali:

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

Menjalankan aplikasi:

```powershell
.venv\Scripts\python.exe app.py
```

Buka http://127.0.0.1:5000.

Jangan edit atau kompres ulang gambar hasil (misalnya dikirim sebagai foto lewat
aplikasi chat), karena pesan di dalamnya akan rusak.

Batasan: foto JPG atau PNG maksimal 16 megapiksel dan 10 MB. Panjang pesan yang muat
tergantung detail dan kualitas fotonya. Batasnya dihitung dalam byte UTF-8, jadi huruf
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

| Alamat | Data yang dikirim | Jawaban |
|---|---|---|
| `POST /api/capacity` | `photo`, `quality` | Jumlah byte yang muat |
| `POST /api/hide` | `photo`, `message`, `password`, `quality` (kualitas, 50 atau 80) | Satu JSON per baris: kemajuan proses, lalu hasil beserta MSE dan PSNR |
| `POST /api/read` | `photo`, `password` | Pesan, atau 404 |

Untuk melihat rincian kesalahan saat mengembangkan (mode debug), jalankan `$env:FLASK_DEBUG = "1"` dulu. Jangan
dipakai di server publik.

## Menjalankan pengujian

```powershell
.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.venv\Scripts\python.exe -m pytest
```

## Memakai F3 biasa lewat terminal

Perintah ini memakai F3 tanpa kata sandi dan tanpa Simulated Annealing, untuk pembanding.
Hasilnya tidak bisa dibaca lewat web, dan sebaliknya.

```powershell
python app/jsteg_f3.py encode -i foto.jpg -f pesan.txt -o stego.jpg
python app/jsteg_f3.py decode -i stego.jpg
python app/psnr.py foto.jpg stego.jpg
```

## Kredit

Penulis dan pembaca JPEG serta implementasi awal F3 berasal dari kode Jatin Mandav dan
Yogy Kwan (`app/jsteg_f3.py`, `app/B.py`), lalu dimodifikasi.

Foto contoh di README berasal dari dataset scikit-image (`data.coffee`, Rachel Michetti,
CC0).

Font Gabarito dan Patrick Hand memakai lisensi OFL.
