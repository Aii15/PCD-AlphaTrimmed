# Adaptive Alpha-Trimmed Mean Filter for RGB Image Denoising

A modular, reproducible Python research project for the study:

> **Analisis Kinerja Adaptive Alpha-Trimmed Mean Filter dalam Mereduksi Derau pada Berbagai Model Gangguan Citra Berwarna**

The project compares three non-adaptive baselines and three adaptive alpha-trimmed estimators on RGB images under six synthetic noise models. It produces restored images, alpha maps, comparison figures, raw experimental measurements, and mean/standard-deviation summaries.

## 1. What is implemented?

| Category | Method | Purpose |
|---|---|---|
| Baseline | Arithmetic Mean | Averages all samples in a local window |
| Baseline | Median | Robust order-statistic reference |
| Baseline | Fixed Alpha-Trimmed Mean | Conventional ATMF with fixed alpha |
| Adaptive comparison | Taguchi (Filter II) | Selects alpha using local activity and noise variance |
| Adaptive comparison | Jaeckel (Filter III) | Selects alpha by minimizing an empirical Winsorized asymptotic-variance estimate |
| Main method | Proposed symmetry-based adaptive ATMF | Selects the retained central support from the local symmetry criterion |

**Filter I (Restrepo-Bovik) is intentionally not included in the executable comparison.** Its original 1988 method uses both a tail-impulsivity statistic and a quasi-range edge statistic, with Monte-Carlo-calibrated thresholds. A faithful implementation would require a separately validated selector/edge-detection module for the chosen neighborhood sizes. The 2004 paper's final comparison focuses on Taguchi, Jaeckel, and the proposed method, and its conclusion notes Filter I's sensitivity to deviations from its assumed noise model. This project therefore avoids a partial approximation presented as the original method. The theoretical scope and omission are documented in `LANDASAN_TEORI.md` and `PANDUAN_PRESENTASI.md`.

## 2. Noise models

1. **Gaussian:** additive white Gaussian noise, `g = f + n`, `n ~ N(0, sigma^2)`.
2. **Salt-and-Pepper:** a spatial pixel is replaced with black or white with total probability `p`, each with probability `p/2`.
3. **Speckle:** multiplicative Gaussian noise, `g = f + f*n`.
4. **Poisson:** shot/counting noise, `g = Poisson(f*P)/P`.
5. **Uniform:** additive noise `u ~ U(-a,a)`, with variance `a^2/3`.
6. **Mixed:** Gaussian corruption followed by salt-and-pepper pixel replacement.

Noise is clipped to `[0,1]` by default to represent the finite dynamic range of normalized 8-bit images. The clipping step changes the probability distribution near the intensity limits; this is recorded in the experiment metadata.

## 3. RGB handling

The reference estimators are scalar-valued. This project applies each estimator independently to the R, G, and B channels. This makes the extension to color images explicit and reproducible, but it is **not** a vector-order-statistic color filter and does not model cross-channel covariance. This limitation should be stated in the article and during the presentation.

## 4. Folder structure

```text
adaptive_atmf_project/
├── main.py                 # command-line interface
├── app.py                  # Streamlit graphical interface
├── create_demo_image.py
├── requirements.txt
├── README.md
├── THEORY.md
├── LANDASAN_TEORI.md
├── PANDUAN_PENGGUNAAN.md
├── PANDUAN_PRESENTASI.md
├── adaptive_atmf/
│   ├── __init__.py
│   ├── image_io.py
│   ├── noise_models.py
│   ├── variance.py
│   ├── metrics.py
│   ├── processing.py
│   ├── experiment.py
│   ├── visualization.py
│   └── filters/
│       ├── __init__.py
│       ├── common.py
│       ├── baselines.py
│       ├── taguchi.py
│       ├── jaeckel.py
│       └── proposed.py
└── tests/
    └── test_project.py
```

## 5. Installation

Python 3.10 or newer is recommended.

```bash
python -m venv .venv
```

Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

Linux/macOS:

```bash
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

## 6. Run the graphical interface (GUI)

The project includes a Streamlit GUI. It calls the same `run_experiment` engine as the command-line interface, so filtering algorithms are not duplicated. From the project root, run:

```bash
streamlit run app.py
```

The browser interface lets you upload one or more clean RGB images, choose one of six noise models, configure the noise levels, select filters and window sizes, set repetitions and random seed, and inspect comparison montages, alpha maps, metric tables, and downloadable CSV/ZIP results. Uploaded images and GUI outputs are written under `outputs/gui_runs/`.

Use clean reference images. The interface synthesizes noise from those images; it does not infer a ground-truth clean reference from an already corrupted input. The GUI is an interface to the same experiment runner, not a separate filtering implementation.

## 7. Run a small demonstration first

For a quick software test, generate a synthetic demo image:

```bash
python create_demo_image.py --output dataset/demo_rgb.png --size 256
```

This synthetic image is for checking the pipeline only. Use several natural clean RGB images with documented sources for the research article. Then run:

```bash
python main.py --images dataset/demo_rgb.png --noise mixed \
  --sigmas 0.05 --densities 0.10 --window-sizes 5 \
  --repeats 2 --output results/demo
```

Windows PowerShell can use the command on one line:

```powershell
python main.py --images dataset/demo_rgb.png --noise mixed --sigmas 0.05 --densities 0.10 --window-sizes 5 --repeats 2 --output results/demo
```

## 8. Run the noise-model experiments

Gaussian:

```bash
python main.py --images dataset/peppers.png --noise gaussian --sigmas 0.02 0.05 0.10 0.15 --window-sizes 3 5 7 --repeats 5 --output results/gaussian
```

Salt-and-Pepper:

```bash
python main.py --images dataset/peppers.png --noise salt_pepper --densities 0.05 0.10 0.20 0.30 --window-sizes 3 5 7 --repeats 5 --output results/salt_pepper
```

Speckle:

```bash
python main.py --images dataset/peppers.png --noise speckle --sigmas 0.02 0.05 0.10 0.15 --window-sizes 3 5 7 --repeats 5 --output results/speckle
```

Poisson (a lower peak means stronger relative shot noise):

```bash
python main.py --images dataset/peppers.png --noise poisson --poisson-peaks 10 20 40 80 --window-sizes 3 5 7 --repeats 5 --output results/poisson
```

Uniform:

```bash
python main.py --images dataset/peppers.png --noise uniform --amplitudes 0.02 0.05 0.10 0.15 --window-sizes 3 5 7 --repeats 5 --output results/uniform
```

Mixed Gaussian + Salt-and-Pepper (all sigma-density combinations):

```bash
python main.py --images dataset/peppers.png --noise mixed --sigmas 0.02 0.05 0.10 --densities 0.05 0.10 0.20 --window-sizes 3 5 7 --repeats 5 --output results/mixed
```

Multiple clean images can be evaluated together:

```bash
python main.py --images dataset/peppers.png dataset/baboon.png dataset/lena.png --noise gaussian --sigmas 0.05 0.10 --window-sizes 5 --repeats 5 --output results/multi_image
```

## 9. Taguchi noise-variance modes

The Taguchi estimator requires a noise-variance value.

- `--variance-mode estimated` (default): estimates a global variance separately for R, G, and B using a median of local scaled-MAD estimates. This follows the robust estimation strategy described in Eq. (15) of the 2004 paper. The estimator assumes many sampled windows are approximately locally constant. Texture and edges may bias it.
- `--variance-mode oracle`: passes the analytic conditional variance map available because the synthetic clean image and corruption model are known. This is an **oracle experiment**, not a blind denoising method. It should be labeled separately and not presented as a practical estimate for unknown real images.

Do not mix results from these two modes in one unqualified ranking.

## 10. Main output files

For each image/noise-level/window-size condition:

- `original.png`, `noisy.png`
- one restored image per selected algorithm
- one alpha map per filter (mean alpha across RGB channels for display)
- `comparison.png`
- `condition.json` with parameters and random seed

At the experiment root:

- `metrics_raw.csv`: one row per filter and repeat, including filter runtime and noise-variance-estimation runtime
- `metrics_summary.csv`: mean and standard deviation per condition
- `run_manifest.json`: complete run configuration
- PSNR plots for varying noise parameters, where applicable

## 11. Reproducibility and fair comparison

Each repeat creates one noisy realization. All selected filters process the exact same realization before the next repeat is generated. Seeds are written to the raw results. Report the number of independent repeats, image names, noise parameters, window sizes, and Taguchi variance mode.

Use a consistent set of clean images and conditions for every filter. Do not select the best parameter for one algorithm using the test results and then compare it with untuned competitors without disclosing that procedure.

## 12. Unit tests

Run from the project root:

```bash
python -m unittest discover -s tests -v
```

These tests check noise generation, basic estimator behavior, RGB output shape/range, and metric sanity. Passing unit tests does not replace validation against hand-computed examples or a full scientific review of the model assumptions.

## 13. Scientific scope and limitations

- The program is a research benchmark, not a claim that one filter is always optimal.
- The main proposed algorithm is the paper's symmetry-based finite-window procedure; the threshold `T=0.5` matches the setting used in the paper's experiments.
- Jaeckel's discrete alpha search is configured to `[0.15, 0.45]`, consistent with the experimental interval discussed in the paper. Change it only as a declared experiment parameter.
- Taguchi depends on noise-variance quality. Results using estimated and oracle variance answer different questions.
- The per-channel RGB extension can produce color shifts and ignores cross-channel correlation.
- Clipping causes a deviation from the ideal additive Gaussian model near 0 and 1.
- Median, PSNR, SSIM, runtime, and visual quality measure different properties. Interpret them together.

## Reference

R. Öten and R. J. P. de Figueiredo, “Adaptive Alpha-Trimmed Mean Filters Under Deviations From Assumed Noise Model,” *IEEE Transactions on Image Processing*, vol. 13, no. 5, pp. 627–639, May 2004, doi: 10.1109/TIP.2003.821115.

A. Restrepo and A. C. Bovik, “Adaptive Trimmed Mean Filters for Image Restoration,” *IEEE Transactions on Acoustics, Speech, and Signal Processing*, vol. 36, no. 8, pp. 1326–1337, Aug. 1988, doi: 10.1109/29.1660.

## Performance and paper-style analysis

Performance work is benchmark-driven: Mean reduces windows without sorting,
Median uses a single kth-element partition, local MAD samples are vectorized,
and the Proposed Filter uses prefix sums in its NumPy path. An optional Numba
JIT backend is used by Proposed on sufficiently large images (at least
512x512 per channel); it avoids materializing all sliding windows. Taguchi and
Jaeckel retain the NumPy vectorized backend because it is at least as fast on
the tested image sizes. The NumPy implementation remains available with
`use_acceleration=False` for validation.

The Streamlit GUI displays the clean image, the selected noisy image, and a
selected restored image side-by-side. It also creates a luminance histogram for
the actual RGB experiment.

When enabled, the paper-diagnostic suite generates new experimental figures
analogous to Figs. 2-7 in Oten & de Figueiredo (2004): SNR versus Gaussian
variance, clipping histograms, SNR versus impulse density for constant and
step-edge signals, and 3-D surface/histogram views. These are rerun experiments,
not digitized data from the publication. The scalar diagnostic patterns are
kept separate from the principal RGB image experiments.

See `PANDUAN_OPTIMASI_DAN_DIAGRAM.md` for assumptions, exact test conditions,
SNR definition, and interpretation limits.

## 14. Dynamic diagrams from the selected experiment

The GUI now generates analytical diagrams **from the actual run**, rather than running a second fixed-parameter diagnostic simulation. It reads `metrics_raw.csv` and the exact `original.png`, `noisy.png`, and restored images saved for the selected image/noise/window condition.

- The primary metric plot uses the selected noise model and its varied parameter: sigma for Gaussian/Speckle, impulse density for Salt-and-Pepper, amplitude for Uniform, and Poisson peak for Poisson.
- For mixed Gaussian + Salt-and-Pepper, if both sigma and density vary, the GUI creates a metric heatmap over the actual sigma-density grid. If only one parameter varies, it creates a line chart; if neither varies, it creates a direct method comparison.
- The selected metric can be SNR (Eq. 16 of the reference paper), PSNR, SSIM, MSE, MAE, or runtime. SNR and PSNR are different quantities and must not be interchanged.
- For a selected saved condition, the GUI creates luminance 3-D surfaces, luminance histograms, and residual histograms from the actual RGB files. The surface is a downsampled luminance visualization, not a new algorithm output.
- Each image and window size is plotted separately to avoid silently combining unlike image content or neighborhood sizes. Error bars represent standard deviation across observations/repeats in the actual result table.

No additional noise realizations are generated for these figures. The 3-D surface/histogram panel shows the first saved realization for the chosen condition, while metric curves/heatmaps summarize the recorded repeats. The RGB surface uses luminance `Y = 0.299R + 0.587G + 0.114B`.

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

### Pembaruan tampilan: dropdown penjelasan dan label diagram
Penjelasan model gangguan dan parameter ditampilkan melalui expander agar
sidebar lebih ringkas. Pengaturan algoritma-spesifik ditampilkan hanya saat
algoritma terkait dipilih. Diagram metrik memakai label sumbu yang ringkas dan
judul/subjudul terpisah agar tidak saling bertumpuk.
