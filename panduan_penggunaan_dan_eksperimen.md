# Panduan Operasional CLI, GUI, dan Diagram Diagnostik

Dokumen ini merupakan panduan teknis standar untuk menjalankan eksperimen melalui antarmuka baris perintah (*Command-Line Interface*), antarmuka grafis berbasis web (*Streamlit GUI*), serta memahami interpretasi keluaran dan diagram diagnostik dinamis.

---

## 1. Persiapan Dataset dan Protokol Uji

1. **Citra Referensi Bersih:** Siapkan satu atau beberapa citra RGB bersih sebagai *ground truth* (format `.png`, `.jpg`, `.bmp`, atau `.tiff`) di dalam direktori `dataset/`.
2. **Normalisasi & Evaluasi:** Sistem mengonversi citra masukan ke ruang warna RGB dan menormalisasi intensitas ke interval $[0, 1]$. Seluruh metrik kualitas (SNR, PSNR, SSIM, MSE, MAE) dihitung menggunakan metode *full-reference* terhadap citra bersih tersebut.
3. **Perbandingan Berpasangan (*Paired Comparison*):** Pada setiap pengulangan (*repeat*) dan kombinasi parameter, sistem membangkitkan **satu realisasi citra terkorupsi yang identik** untuk diproses oleh seluruh algoritma yang dipilih, menjamin objektivitas komparasi.

---

## 2. Pengoperasian Antarmuka Baris Perintah (CLI)

### 2.1 Daftar Algoritma (`--filters`)
| Identifikator CLI | Nama Metode |
| :--- | :--- |
| `mean` | Arithmetic Mean Filter |
| `median` | Median Filter |
| `fixed_atmf` | Fixed Alpha-Trimmed Mean Filter |
| `taguchi` | Taguchi Adaptive Filter (Filter II) |
| `jaeckel` | Jaeckel Adaptive Filter (Filter III) |
| `proposed` | Proposed Symmetry-Based Adaptive ATMF |

### 2.2 Skenario Perintah Eksperimen per Model Derau

1. **Derau Gaussian (Variasi $\sigma$):**
   ```bash
   python main.py --images dataset/peppers.png --noise gaussian --sigmas 0.02 0.05 0.10 0.15 --window-sizes 3 5 7 --repeats 5 --output results/gaussian
   ```

2. **Derau Salt-and-Pepper (Variasi Densitas $p$):**
   ```bash
   python main.py --images dataset/peppers.png --noise salt_pepper --densities 0.05 0.10 0.20 0.30 --window-sizes 3 5 7 --repeats 5 --output results/salt_pepper
   ```

3. **Derau Mixed Gaussian + Salt-and-Pepper (Kombinasi $\sigma \times p$):**
   ```bash
   python main.py --images dataset/peppers.png --noise mixed --sigmas 0.02 0.05 0.10 --densities 0.05 0.10 0.20 --window-sizes 3 5 7 --repeats 5 --output results/mixed
   ```

### 2.3 Parameter Konfigurasi Lanjutan
* `--window-sizes`: Daftar ukuran jendela ganjil (misal: `3 5 7`).
* `--alpha`: Fraksi pemangkasan per ekor untuk `fixed_atmf` (bawaan: `0.20`).
* `--threshold`: Ambang toleransi simetri $T$ untuk `proposed` (bawaan: `0.5`).
* `--jaeckel-alpha-min` / `--jaeckel-alpha-max`: Batas pencarian $\alpha$ pada Jaeckel (bawaan: `0.15` hingga `0.45`).
* `--variance-mode`: Pilih `estimated` (estimasi buta berbasis MAD lokal, bawaan) atau `oracle` (peta varians analitis sintetis; laporkan secara terpisah).
* `--seed`: Nilai *random seed* awal untuk reproduksibilitas eksperimen.
* `--batch-rows`: Jumlah baris pemrosesan per *batch* untuk mengontrol penggunaan memori RAM.

---

## 3. Pengoperasian Antarmuka Grafis (Streamlit GUI)

Jalankan aplikasi web interaktif dari direktori akar proyek:
```bash
streamlit run app.py
```

### Fitur Utama & Alur Kerja GUI
1. **Konfigurasi Adaptif di *Sidebar*:**
   * Unggah satu atau beberapa citra RGB bersih.
   * Pilih model gangguan (**Gaussian**, **Salt-and-Pepper**, atau **Mixed**) dalam mode *Satu tingkat* maupun *Eksperimen bertingkat*.
   * Parameter spesifik algoritma (seperti *Threshold T*, *Rentang Alpha Jaeckel*, dan *Mode Varians Taguchi*) ditampilkan secara kontekstual hanya ketika algoritma terkait dipilih. Penjelasan teknis tiap parameter tersedia melalui menu lipat (*expander*).
2. **Akselerasi Numba & *Warm-Up*:**
   * Jika pustaka `numba` terpasang dan *Proposed Filter* dijalankan pada citra beresolusi besar, aplikasi otomatis melakukan tahap *warm-up* kompilasi JIT sebelum eksekusi agar pengukuran waktu komputasi tetap akurat.
3. **Inspeksi Visual & Unduhan Terstruktur:**
   * Menampilkan perbandingan berdampingan antara citra asli, citra terkorupsi (`noisy.png`), dan citra terestorasi beserta peta distribusi $\alpha$.
   * Tabel ringkasan dan berkas CSV utama menyajikan nama kolom berbahasa Indonesia yang mudah dibaca (misal: `Rata-rata SNR sesuai Pers. (16) (dB)`, `Waktu proses total (detik)`), sementara berkas CSV teknis dengan nama variabel internal tetap tersedia pada bagian unduhan teknis.

---

## 4. Diagram Diagnostik Dinamis dari Eksperimen Aktual

Modul `adaptive_atmf/actual_diagnostics.py` membangkitkan grafik analitis **langsung dari data run saat ini** (`metrics_raw.csv` dan berkas citra aktual pada folder kondisi), tanpa menjalankan simulasi ulang dengan parameter tetap.

### 4.1 Diagram Performa Metrik (`results/actual_diagnostics/`)
Aktifkan opsi **"Buat diagram berdasarkan hasil eksperimen ini"** pada *sidebar*. Sistem akan menampilkan seluruh metrik (**SNR Pers. 16, PSNR, SSIM, MSE, MAE, dan Runtime**) secara bersamaan:
* **Kurva Tren (1 Parameter Bervariasi):** Menampilkan grafik garis dengan *error bar* berupa simpangan baku lintas pengulangan aktual.
* **Peta Panas / *Heatmap* (Mixed Noise 2 Parameter Bervariasi):** Menampilkan matriks rata-rata kinerja pada grid $\sigma \times \text{density}$ untuk setiap algoritma.
* **Diagram Batang (Kondisi Tunggal):** Menampilkan perbandingan langsung antar-algoritma apabila hanya satu titik intensitas derau yang diuji.
* *Catatan:* Setiap citra dan ukuran jendela diplot secara terpisah untuk menjaga validitas analisis.

### 4.2 Diagram Permukaan 3-D & Histogram Aktual
Dengan memilih folder kondisi pada panel perbandingan citra di GUI, sistem mengekstrak proyeksi luminansi ($Y = 0.299R + 0.587G + 0.114B$) dari `original.png`, `noisy.png`, dan citra terestorasi untuk menghasilkan:
1. **Permukaan 3-D Luminansi:** Visualisasi topografi intensitas spasial (di-*downsample* maksimal 48 sampel per sisi khusus untuk kelancaran *rendering* grafis; pemrosesan filter tetap menggunakan resolusi penuh).
2. **Histogram Intensitas Luminansi:** Distribusi tingkat keabuan citra asli, terkorupsi, dan hasil restorasi.
3. **Histogram Residual:** Menampilkan sebaran gangguan aktual (`Noisy − Original`) serta error rekonstruksi masing-masing filter (`Restored − Original`) dengan legenda yang ditempatkan di area kosong di atas kurva agar tidak menutupi data.

---

## 5. Struktur Berkas Keluaran (*Output*)

Seluruh keluaran GUI tersimpan di bawah `outputs/gui_runs/run_YYYYMMDD_HHMMSS/results/` (atau direktori `--output` pada CLI):

* **Pada Direktori Akar Eksperimen:**
  * `metrics_raw.csv`: Catatan metrik mentah per filter dan per pengulangan (mencakup waktu eksekusi filter dan waktu estimasi varians).
  * `metrics_summary.csv`: Statistik rata-rata dan simpangan baku per kondisi pengujian.
  * `run_manifest.json`: Rekaman lengkap konfigurasi parameter dan spesifikasi lingkungan eksekusi.
  * `actual_diagnostics/`: Kumpulan grafik performa metrik lintas kondisi.
* **Pada Setiap Sub-Folder Kondisi (`<citra>/<noise>/<parameter>/w<ukuran>/`):**
  * `original.png`, `noisy.png`, dan `<nama_filter>.png`
  * `<nama_filter>_alpha_map.png`: Visualisasi spasial nilai $\alpha$ lokal (dirata-ratakan antar kanal RGB).
  * `comparison.png`: Montase gabungan seluruh citra hasil restorasi.
  * `color_luminance_histogram.png`, `surface_3d_*.png`, dan `residual_histogram_*.png`
  * `condition.json`: Metadata parameter spesifik dan *random seed* kondisi tersebut.