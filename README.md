# Adaptive Alpha-Trimmed Mean Filter untuk Reduksi Derau Citra RGB

[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)
[![Framework](https://img.shields.io/badge/UI-Streamlit-FF4B4B.svg)](https://streamlit.io/)
[![Domain](https://img.shields.io/badge/Domain-Digital%20Image%20Processing-success.svg)]()

Repositori penelitian komputasional yang modular dan dapat direproduksi (*reproducible*) untuk studi ilmiah:

> **Analisis Kinerja Adaptive Alpha-Trimmed Mean Filter dalam Mereduksi Derau pada Berbagai Model Gangguan Citra Berwarna**

Perangkat lunak ini merupakan kerangka kerja pengujian (*benchmarking framework*) untuk mengevaluasi kinerja tiga estimator pembanding non-adaptif (*baseline*) dan tiga estimator *alpha-trimmed* adaptif pada citra berwarna (RGB) di bawah **tiga model gangguan (*noise*) sintetis utama** (**Gaussian, Salt-and-Pepper, dan Mixed**). Sistem menghasilkan citra terestorasi, peta distribusi parameter $\alpha$ lokal, montase perbandingan visual, diagram diagnostik dinamis, serta pencatatan statistik metrik yang terstruktur.

---

## Pratinjau Hasil Eksperimen

Berikut adalah contoh keluaran montase perbandingan visual (`comparison.jpg`) yang dihasilkan secara otomatis oleh sistem pada skenario pengujian derau campuran:

![Perbandingan Visual Hasil Restorasi](comparison.png)

---

## Arsitektur Dokumentasi

Dokumentasi proyek dibagi menjadi tiga berkas utama agar struktur repositori tetap ringkas, rapi, dan mudah ditelusuri:

| Berkas Dokumentasi | Cakupan Pembahasan |
| :--- | :--- |
| **`README.md`** *(Dokumen ini)* | Ringkasan eksekutif, pratinjau hasil, struktur direktori, instalasi lingkungan kerja, dan panduan pengujian cepat (*Quick Start*). |
| **[`LANDASAN_TEORI.md`](LANDASAN_TEORI.md)** | Formulasi matematis algoritma filter, rasionalisasi pengecualian Filter I, pemodelan 3 derau utama, strategi kanal RGB, optimasi komputasi, dan batasan ilmiah. |
| **[`PANDUAN_PENGGUNAAN.md`](PANDUAN_PENGGUNAAN.md)** | Prosedur operasional standar antarmuka baris perintah (CLI), antarmuka grafis (GUI Streamlit), visualisasi diagram diagnostik dinamis, dan struktur keluaran. |

---

## Struktur Direktori Proyek

```text
adaptive_atmf_project/
├── main.py                     # Titik masuk antarmuka baris perintah (CLI)
├── app.py                      # Titik masuk antarmuka grafis berbasis web (Streamlit)
├── create_demo_image.py        # Utilitas pembangkit citra sintetis untuk verifikasi sistem
├── requirements.txt            # Spesifikasi dependensi pustaka Python
├── README.md                   # Ringkasan eksekutif dan panduan cepat
├── LANDASAN_TEORI.md           # Dokumentasi metodologi, formulasi matematis, dan batasan ilmiah
├── PANDUAN_PENGGUNAAN.md       # Panduan teknis operasional CLI, GUI, dan diagram diagnostik
├── CATATAN_PERUBAHAN.md        # Log pembaruan versi perangkat lunak
├── adaptive_atmf/              # Paket inti pemrosesan dan eksperimen
│   ├── __init__.py
│   ├── image_io.py             # Modul I/O dan normalisasi rentang dinamis citra
│   ├── noise_models.py         # Implementasi tiga model gangguan stokastik (Gaussian, S&P, Mixed)
│   ├── variance.py             # Estimator varians derau lokal dan global (MAD)
│   ├── metrics.py              # Komputasi metrik evaluasi objektif (SNR, PSNR, SSIM, MSE, MAE)
│   ├── processing.py           # Orkestrasi pemfilteran independen per kanal RGB
│   ├── experiment.py           # Mesin eksekusi eksperimen dan pencatatan metadata
│   ├── visualization.py        # Pembangkit grafik analitis, peta alpha, dan montase citra
│   ├── actual_diagnostics.py   # Pembangkit diagram metrik, permukaan 3-D, dan histogram aktual
│   └── filters/                # Implementasi algoritma estimator
│       ├── __init__.py
│       ├── common.py           # Operasi jendela geser (sliding window) dan pengurutan
│       ├── baselines.py        # Arithmetic Mean, Median, dan Fixed ATMF
│       ├── taguchi.py          # Filter II: Estimator adaptif berbasis aktivitas lokal (Taguchi)
│       ├── jaeckel.py          # Filter III: Estimator adaptif berbasis varians asimtotik (Jaeckel)
│       └── proposed.py         # Metode Utama: ATMF adaptif berbasis kriteria simetri lokal
└── tests/
    └── test_project.py         # Rangkaian pengujian unit otomatis (unit testing)
```

---

## Instalasi Lingkungan Kerja

Sistem ini mensyaratkan **Python versi 3.10 atau lebih baru**. Sangat disarankan menggunakan lingkungan virtual (*virtual environment*) yang terisolasi:

1. **Inisialisasi lingkungan virtual:**
   ```bash
   python -m venv .venv
   ```

2. **Aktivasi lingkungan virtual:**
   * **Windows (PowerShell):**
     ```powershell
     .venv\Scripts\Activate.ps1
     ```
   * **Linux / macOS:**
     ```bash
     source .venv/bin/activate
     ```

3. **Instalasi dependensi:**
   ```bash
   pip install -r requirements.txt
   ```
   *(Opsional)* Instalasi akselerator komputasi **Numba** untuk mempercepat eksekusi *Proposed Filter* pada citra beresolusi besar:
   ```bash
   pip install numba
   ```

---

## Verifikasi Sistem (*Quick Start*)

Sebelum menjalankan eksperimen penelitian berskala penuh, lakukan verifikasi fungsionalitas alur kerja (*pipeline*) menggunakan citra uji sintetis:

1. **Pembangkitan citra uji sintetis:**
   ```bash
   python create_demo_image.py --output dataset/demo_rgb.png --size 256
   ```
   *(Catatan Metodologis: Citra sintetis ini semata-mata ditujukan untuk memverifikasi integritas perangkat lunak. Untuk keperluan publikasi ilmiah, gunakan citra alami standar dengan sumber yang terdokumentasi).*

2. **Eksekusi simulasi pengujian singkat (CLI):**
   ```bash
   python main.py --images dataset/demo_rgb.png --noise mixed --sigmas 0.05 --densities 0.10 --window-sizes 5 --repeats 2 --output results/demo
   ```

3. **Eksekusi antarmuka grafis (GUI Streamlit):**
   ```bash
   streamlit run app.py
   ```

4. **Eksekusi pengujian unit (*unit tests*):**
   ```bash
   python -m unittest discover -s tests -v
   ```

---

## Referensi Literatur Utama

* R. Öten dan R. J. P. de Figueiredo, “Adaptive Alpha-Trimmed Mean Filters Under Deviations From Assumed Noise Model,” *IEEE Transactions on Image Processing*, vol. 13, no. 5, pp. 627–639, Mei 2004, doi: `10.1109/TIP.2003.821115`.
* A. Restrepo dan A. C. Bovik, “Adaptive Trimmed Mean Filters for Image Restoration,” *IEEE Transactions on Acoustics, Speech, and Signal Processing*, vol. 36, no. 8, pp. 1326–1337, Agustus 1988, doi: `10.1109/29.1660`.
