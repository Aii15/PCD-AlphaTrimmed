# Petunjuk Penggunaan Program

## 1. Tujuan

Program ini merupakan kerangka eksperimen untuk penelitian **Analisis Kinerja Adaptive Alpha-Trimmed Mean Filter dalam Mereduksi Derau pada Berbagai Model Gangguan Citra Berwarna**. Program membangkitkan noise sintetis dari citra bersih, menjalankan beberapa filter pada citra noisy yang sama, lalu mencatat metrik kualitas dan waktu komputasi.

## 2. Persiapan citra

Gunakan citra RGB berwarna yang dianggap bersih sebagai referensi. Letakkan citra pada folder `dataset/` atau gunakan path lengkap. Citra dibaca oleh OpenCV, diubah dari BGR ke RGB, lalu dinormalisasi ke rentang [0,1].

Contoh struktur:

```text
adaptive_atmf_project/
├── main.py
├── app.py
├── dataset/
│   ├── peppers.png
│   └── baboon.png
└── ...
```

Metrik MSE, MAE, PSNR, dan SSIM pada program ini adalah full-reference; karena itu citra bersih diperlukan sebagai pembanding.

Untuk uji jalan pertama tanpa mengunduh dataset, buat citra sintetis demo:

```powershell
python create_demo_image.py --output dataset/demo_rgb.png --size 256
```

Citra tersebut hanya untuk demonstrasi software, bukan satu-satunya dataset untuk hasil ilmiah. Untuk artikel, gunakan beberapa citra natural RGB bersih yang sumber dan lisensinya dicatat.

## 3. Instalasi

Disarankan Python 3.10 atau lebih baru.

```bash
python -m venv .venv
```

PowerShell Windows:

```powershell
.venv\Scripts\Activate.ps1
```

Linux/macOS:

```bash
source .venv/bin/activate
```

Kemudian:

```bash
pip install -r requirements.txt
```

## 4. Demonstrasi pertama

Mulailah dari satu citra, satu model noise, satu ukuran jendela, dan dua pengulangan agar proses cepat dan mudah diperiksa:

```powershell
python main.py --images dataset/peppers.png --noise mixed --sigmas 0.05 --densities 0.10 --window-sizes 5 --repeats 2 --output results/demo
```

Ganti `dataset/peppers.png` dengan path citra yang benar.

## 5. Eksperimen per model noise

| Model | Parameter yang divariasikan | Contoh perintah |
|---|---|---|
| Gaussian | sigma | `--noise gaussian --sigmas 0.02 0.05 0.10 0.15` |
| Salt-and-Pepper | density | `--noise salt_pepper --densities 0.05 0.10 0.20 0.30` |
| Speckle | sigma | `--noise speckle --sigmas 0.02 0.05 0.10 0.15` |
| Poisson | peak | `--noise poisson --poisson-peaks 10 20 40 80` |
| Uniform | amplitude | `--noise uniform --amplitudes 0.02 0.05 0.10 0.15` |
| Mixed | sigma × density | `--noise mixed --sigmas 0.02 0.05 0.10 --densities 0.05 0.10 0.20` |

Tambahkan `--window-sizes 3 5 7 --repeats 5` untuk membandingkan ukuran jendela dan melakukan lima pengulangan independen.

Contoh Gaussian lengkap:

```powershell
python main.py --images dataset/peppers.png --noise gaussian --sigmas 0.02 0.05 0.10 0.15 --window-sizes 3 5 7 --repeats 5 --output results/gaussian
```

## 6. Filter yang tersedia

| Nama pada CLI | Metode |
|---|---|
| `mean` | Arithmetic Mean Filter |
| `median` | Median Filter |
| `fixed_atmf` | Fixed Alpha-Trimmed Mean Filter |
| `taguchi` | Taguchi Adaptive Filter / Filter II |
| `jaeckel` | Jaeckel Adaptive Filter / Filter III |
| `proposed` | Proposed symmetry-based Adaptive Alpha-Trimmed Mean Filter |

Untuk memilih filter tertentu, tambahkan misalnya:

```powershell
--filters mean median fixed_atmf taguchi jaeckel proposed
```

## 7. Parameter penting

- `--window-sizes`: ukuran jendela harus ganjil dan minimal 3.
- `--alpha`: alpha tetap untuk baseline Fixed ATMF; default 0.20.
- `--threshold`: ambang simetri T pada Proposed Filter; default 0.5 sesuai paper.
- `--jaeckel-alpha-min` dan `--jaeckel-alpha-max`: rentang pencarian alpha Jaeckel; default 0.15–0.45.
- `--variance-mode estimated`: estimasi varians Taguchi memakai median MAD lokal (default dan disarankan untuk skenario tanpa informasi noise).
- `--variance-mode oracle`: menggunakan peta varians analitis yang tersedia karena eksperimen sintetis memiliki citra bersih dan model gangguan. Mode ini bukan blind denoising dan harus dilaporkan terpisah.
- `--seed`: seed awal untuk reproduksibilitas.
- `--batch-rows`: banyak baris yang diproses per batch; dapat diturunkan jika RAM terbatas.

## 8. Hasil yang dihasilkan

Folder keluaran berisi:

- `original.png`: citra bersih.
- `noisy.png`: citra setelah penambahan gangguan.
- `mean.png`, `median.png`, dan file filter lain: hasil restorasi.
- `*_alpha_map.png`: peta nilai alpha lokal; untuk visualisasi RGB dirata-ratakan antar kanal.
- `comparison.png`: montase perbandingan citra.
- `condition.json`: parameter kondisi pengujian.
- `metrics_raw.csv`: data tiap filter pada tiap pengulangan, termasuk waktu filter, waktu estimasi varians, dan runtime total. Untuk Taguchi pada mode `estimated`, runtime total memasukkan biaya estimasi varians MAD; filter lain tidak dibebani biaya tersebut.
- `metrics_summary.csv`: rata-rata dan standar deviasi.
- `run_manifest.json`: konfigurasi keseluruhan eksperimen.
- `plot_psnr_vs_*.png`: grafik PSNR ketika suatu parameter memiliki lebih dari satu nilai.

## 9. Pengujian kode

Dari folder utama proyek, jalankan:

```bash
python -m unittest discover -s tests -v
```

Pengujian unit memeriksa generator noise, rentang output filter, bentuk citra RGB, dan sanity check metrik. Pengujian ini bukan pengganti validasi matematis dan eksperimen ilmiah.

## 10. Hal yang harus disampaikan ketika presentasi

1. Paper acuan merumuskan filter untuk sampel skalar; proyek ini melakukan ekstensi RGB dengan memfilter kanal secara independen.
2. Taguchi membutuhkan varians noise. Default program mengestimasi varians menggunakan median MAD lokal. MAD mempunyai konsistensi Gaussian dan dapat bias pada tekstur atau model noise non-Gaussian.
3. Mode oracle menggunakan informasi teoritis dari proses noise sintetis; itu bukan metode praktis jika citra bersih tidak tersedia.
4. Clipping ke [0,1] mengubah distribusi noise di sekitar batas intensitas.
5. Filter I Restrepo-Bovik tidak diimplementasikan sebagai metode eksekusi karena memerlukan statistik impulsivitas, quasi-range untuk deteksi tepi, serta kalibrasi ambang yang tervalidasi. Program tidak mengklaim implementasi Filter I.
6. Satu citra noisy yang sama digunakan untuk seluruh filter dan ukuran jendela pada kombinasi citra/kondisi/repeat yang sama. Dengan demikian, perubahan hasil dapat dibandingkan tanpa mengganti realisasi noise.
7. Waktu runtime Taguchi pada mode `estimated` memasukkan biaya estimasi varians MAD. Noise generation dan pembacaan file tidak dimasukkan ke runtime filter.
8. Hasil eksperimen tidak boleh diasumsikan selalu memenangkan Proposed Filter. Analisis harus berdasarkan hasil pada setiap model gangguan, kekuatan noise, ukuran jendela, dan citra.

Rincian persamaan dan landasan matematis berbahasa Indonesia terdapat di `LANDASAN_TEORI.md` (versi bahasa Inggris tersedia di `THEORY.md`). Daftar pertanyaan yang mungkin diajukan dosen terdapat di `PANDUAN_PRESENTASI.md`.


## Antarmuka GUI (Streamlit)

Jalankan aplikasi dari direktori utama proyek setelah instalasi dependensi:

```bash
streamlit run app.py
```

GUI menyediakan:

1. Unggah satu atau beberapa citra bersih dalam format PNG, JPG/JPEG, BMP, atau TIFF.
2. Pilih Gaussian, Salt-and-Pepper, Speckle, Poisson, Uniform, atau Mixed Gaussian + Salt-and-Pepper.
3. Pilih satu tingkat gangguan atau beberapa tingkat untuk eksperimen bertingkat.
4. Pilih algoritma Mean, Median, Fixed ATMF, Proposed Filter.
5. Atur ukuran jendela, alpha baseline, threshold T, rentang alpha Jaeckel, mode varians Taguchi, jumlah pengulangan, random seed, serta batch rows.
6. Telaah tabel metrik, ringkasan mean/standar deviasi, citra perbandingan, hasil tiap filter, dan peta alpha.
7. Unduh CSV metrik atau satu arsip ZIP berisi input dan hasil eksperimen.

GUI menggunakan fungsi `run_experiment` yang sama dengan `main.py`; perhitungan filter tidak diduplikasi di lapisan antarmuka. File hasil GUI disimpan dalam `outputs/gui_runs/`.

**Catatan:** file yang diunggah harus berupa citra bersih sebagai ground truth. Aplikasi membangkitkan gangguan sintetis dari citra tersebut. Metrik MSE, MAE, PSNR, dan SSIM dihitung terhadap citra input bersih.

Untuk pengujian cepat, pilih satu citra kecil, satu model noise, satu nilai intensitas, ukuran jendela 3 atau 5, satu pengulangan, dan dua atau tiga algoritma. Setelah alur dipahami, tingkatkan jumlah citra, level noise, ukuran jendela, dan pengulangan.

## Percepatan dan diagram diagnostik

Versi terbaru menyertakan backend Numba untuk Proposed Filter pada citra yang
cukup besar. Taguchi dan Jaeckel memakai NumPy vektorisasi karena pada
benchmark lokal backend tersebut lebih cepat. Pada pemakaian pertama kernel
Numba harus dikompilasi; aplikasi melakukan warm-up sebelum memulai filter jika
Proposed Filter dipakai pada citra besar. Jalankan kembali untuk pengukuran
waktu steady-state. Jika Numba tidak tersedia, GUI menggunakan backend NumPy.

Hasil utama setiap kondisi juga menyimpan `noisy.png`, selain `original.png`
dan citra restorasi. `comparison.png` merangkum seluruh citra. File
`color_luminance_histogram.png` membandingkan histogram luminansi citra RGB.

Pada GUI, aktifkan **Buat diagram berdasarkan hasil eksperimen ini** untuk
membuat grafik metrik dari data run aktual. Pilih metrik diagram, dengan
`SNR_dB` mengikuti definisi energi pada Persamaan (16) paper dan PSNR tetap
tersedia sebagai metrik terpisah. Grafik disimpan dalam
`results/actual_diagnostics/`.

Pada bagian hasil, pilih folder kondisi untuk membangkitkan diagram citra aktual:

- permukaan 3-D luminansi dari citra asli, noisy, dan hasil filter;
- histogram intensitas luminansi dari citra yang sama;
- histogram residual `Noisy − Original` dan `Restored − Original`.

Diagram tidak menjalankan ulang generator noise. Grafik metrik bersumber dari
`metrics_raw.csv`; permukaan dan histogram bersumber dari file citra aktual yang
tersimpan pada folder kondisi terpilih. Untuk mixed noise, dua parameter yang
bervariasi ditampilkan sebagai heatmap sigma × impulse density. Jika hanya satu
parameter bervariasi, grafik menjadi kurva; untuk satu kondisi, grafik menjadi
perbandingan antaralgoritma.

## Keterangan noise, parameter, dan tabel berbahasa jelas

Pada sidebar GUI, setiap model gangguan disertai ringkasan sifatnya dan arti parameter yang dipakai:

- **Gaussian**: derau aditif normal; sigma adalah simpangan baku dan variansnya sigma kuadrat.
- **Salt-and-Pepper**: impuls hitam/putih; densitas menunjukkan proporsi total piksel yang diganti.
- **Speckle**: derau multiplikatif; kekuatan gangguan bergantung pada intensitas piksel.
- **Poisson**: derau pencacahan; tingkat puncak yang lebih kecil menghasilkan derau relatif lebih kuat.
- **Uniform**: derau aditif seragam pada interval negatif sampai positif amplitudo.
- **Mixed**: kombinasi Gaussian dan Salt-and-Pepper; sigma dan densitas impuls diatur terpisah.

Parameter filter juga diberi keterangan: ukuran jendela adalah ukuran lingkungan ganjil, alpha adalah proporsi pemangkasan di masing-masing ekor, threshold T mengatur toleransi kriteria simetri Proposed, rentang alpha menentukan kandidat Jaeckel, dan MAD mengontrol jumlah jendela sampel untuk estimasi varians Taguchi.

Di tampilan tabel dan berkas CSV yang diunduh melalui tombol utama, nama kolom diubah menjadi istilah yang mudah dibaca (misalnya `Rata-rata SNR sesuai Pers. (16) (dB)` dan `Waktu proses total (detik)`). Berkas CSV teknis dengan nama kolom internal tetap tersedia di bagian unduhan teknis untuk reproduksibilitas.

Histogram intensitas dan residual menempatkan kotak legenda di dalam area diagram. Batas sumbu vertikal diperluas untuk menyediakan ruang kosong di atas kurva/batang, sehingga legenda tidak menutupi data histogram.

## Perbaikan keterbacaan GUI

- Histogram intensitas dan histogram residual menempatkan legenda di dalam bingkai diagram, pada ruang kosong khusus di atas data sehingga tidak menimpa kurva atau batang histogram.
- Nama kolom tabel dan CSV unduhan utama ditulis dalam Bahasa Indonesia, misalnya **Rata-rata SNR (Pers. 16, dB)**, **Simpangan baku PSNR (dB)**, **Ukuran jendela (piksel)**, dan **Waktu proses total (detik)**. CSV teknis tetap tersedia terpisah untuk kebutuhan audit.
- Bagian model gangguan menjelaskan karakteristik setiap noise dan arti parameternya. Pengaturan filter juga disertai bantuan singkat tentang fungsi setiap parameter.
