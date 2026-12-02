# Optimasi Performa dan Diagram Dinamis Berdasarkan Eksperimen Aktual

## 1. Percepatan pemrosesan

Versi ini menggunakan backend Numba JIT secara selektif pada Proposed Filter
untuk citra besar. Taguchi dan Jaeckel memakai NumPy tervektorisasi karena pada
benchmark lokal jalur tersebut setara atau lebih cepat. Mean tidak melakukan
sorting, Median memakai `np.partition`, dan Proposed versi NumPy memakai prefix
sum untuk menghindari penjumlahan ulang jendela pusat yang saling tumpang tindih.
Estimasi MAD mengambil patch secara batch.

Numba dapat dipasang dengan `pip install numba`. Kompilasi JIT pertama kali
mungkin menambah waktu awal; GUI melakukan warm-up sebelum menjalankan Proposed
Filter pada citra besar. Catat spesifikasi perangkat dan pisahkan waktu kompilasi
dari runtime steady-state bila melaporkan waktu komputasi.

## 2. Citra noisy dalam output

Setiap kombinasi citra, noise, parameter, dan ukuran jendela menyimpan:

- `original.png`: citra referensi bersih;
- `noisy.png`: citra setelah noise yang dipilih benar-benar diterapkan;
- `<filter>.png`: hasil filter yang dipilih;
- `<filter>_alpha_map.png`: peta alpha lokal;
- `comparison.png`: montase original, noisy, dan seluruh hasil;
- `color_luminance_histogram.png`: histogram luminansi actual dari data run.

## 3. Diagram metrik berdasarkan noise yang dipilih

Modul `adaptive_atmf/actual_diagnostics.py` membaca `metrics_raw.csv` dari
run saat ini. Diagram tidak menjalankan simulasi tambahan dengan parameter
tetap. Sumbu x atau bidang heatmap mengikuti parameter yang benar-benar dipilih:

| Noise model | Parameter pada diagram |
|---|---|
| Gaussian | sigma (standar deviasi Gaussian) |
| Salt-and-Pepper | density (proporsi total piksel yang diganti) |
| Speckle | sigma (standar deviasi noise multiplikatif) |
| Poisson | poisson peak (count level; peak lebih rendah berarti noise relatif lebih kuat) |
| Uniform | amplitude pada U(-a,a) |
| Mixed | sigma × density jika keduanya bervariasi; kurva satu parameter jika hanya satu bervariasi |

Satu citra dan satu ukuran jendela dibuatkan diagram tersendiri, sehingga
perbedaan konten gambar atau window size tidak digabung tanpa penjelasan.
Untuk grafik garis, error bar adalah standar deviasi atas pengulangan aktual.
Heatmap menampilkan nilai rata-rata per sel; variasinya dapat diperiksa di
`metrics_raw.csv`/`metrics_summary.csv`. Jika hanya satu tingkat noise dipilih,
grafik berupa perbandingan langsung antaralgoritma, bukan kurva parameter.

Metrik yang dapat diplot: SNR, PSNR, SSIM, MSE, MAE, dan runtime. SNR mengikuti
Persamaan (16) paper:

`SNR = 10 log10(sum(s^2) / sum((y-s)^2))`.

Untuk ekstensi RGB, penjumlahan energi mencakup semua piksel dan tiga kanal.
SNR berbeda dari PSNR; PSNR memakai peak intensity/data range. GUI memberi label
keduanya secara terpisah.

## 4. Diagram permukaan dan histogram citra aktual

Saat pengguna memilih folder kondisi hasil eksperimen, GUI membaca tepat file
`original.png`, `noisy.png`, dan hasil filter pada folder tersebut. GUI membuat:

1. Permukaan 3-D dan histogram intensitas luminansi untuk citra asli, noisy,
   dan tiap hasil filter yang dipilih.
2. Histogram residual `Noisy − Original` untuk distribusi gangguan aktual.
3. Histogram residual `Restored − Original` untuk error rekonstruksi tiap filter.

Luminansi dihitung sebagai `Y = 0.299R + 0.587G + 0.114B`. Peta permukaan
diturunkan ukurannya hingga sisi maksimum 48 sampel **hanya untuk plot**; citra
filter dan perhitungan metrik tetap memakai resolusi asli. Surface/histogram
mewakili pengulangan pertama yang disimpan; kurva/heatmap merangkum semua
pengulangan aktual pada `metrics_raw.csv`.

## 5. Cara mengaktifkan

Di sidebar GUI aktifkan **Buat diagram berdasarkan hasil eksperimen ini**.
Setelah eksperimen selesai, seluruh diagram metrik yang tersedia (SNR, PSNR,
SSIM, MSE, MAE, dan runtime) ditampilkan sekaligus tanpa dropdown pemilih
metrik. Diagram performa berada di `results/actual_diagnostics/`.

Pilih kondisi gambar pada bagian perbandingan citra hanya untuk melihat
permukaan 3-D, histogram intensitas, dan histogram residual dari citra aktual.
Legenda histogram residual ditempatkan di atas diagram, terpisah dari area
batang histogram. Surface dan histogram kondisi berada di folder kondisi
masing-masing.

## 6. Batas interpretasi

- Diagram ini merupakan analisis ulang dari data eksperimen pengguna, bukan
  digitasi grafik pada paper.
- Surface/histogram actual RGB menggunakan proyeksi luminansi agar data warna
  dapat ditampilkan sebagai satu permukaan skalar. Ini bukan metode filtering
  baru dan tidak mengubah data RGB.
- Untuk satu titik parameter, tidak tepat menggambar tren garis; karena itu
  aplikasi menampilkan bar comparison.
- SNR dan PSNR tidak boleh diperlakukan sebagai metrik yang sama.
- Filter I Restrepo-Bovik tidak ditampilkan sebagai hasil program karena
  implementasi selector aslinya belum direkonstruksi secara lengkap.
