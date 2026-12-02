# Validation Report — Dynamic Actual-Run Diagram Build

## Automated checks

- Python syntax compilation: passed for `app.py`, `main.py`, all package modules, and tests.
- Unit tests: 16 passed in the current validation run.
- Numba-vs-NumPy parity: Taguchi, Jaeckel, and Proposed outputs and alpha maps matched the reference within absolute tolerance `1e-6` in unit tests.
- MAD vectorization: matched the scalar local-MAD reference calculation to floating-point precision.
- End-to-end RGB experiment: completed with the selected noise, selected filters, repeated realizations, saved original/noisy/restored images, alpha maps, image montages, raw/summary CSV, and manifest.
- Dynamic mixed-noise diagram: verified a real run with two sigma values, two impulse densities, and three selected algorithms. The resulting sigma-density heatmap was generated from `metrics_raw.csv`.
- Actual-condition diagrams: verified the luminance 3-D surface panel, intensity histogram, and residual histogram using saved `original.png`, `noisy.png`, and selected output files. No second noise realization was generated for visualization.
- SNR metric: verified SNR is infinite for exact reconstruction and finite for a noisy RGB reconstruction.

## Diagram semantics

- The performance plot/heatmap uses the actual recorded observations, grouped by image and window size. Line charts include standard-deviation error bars; heatmap cells show means and the raw/summary CSV retains the variability data.
- The 3-D surface uses luminance `Y=0.299R+0.587G+0.114B` from the actual first saved realization. It is downsampled for plotting only; the filter and metric calculations use the original image resolution.
- The residual plot shows `Noisy − Original` and `Restored − Original` for the current selected condition.
- `SNR_dB` follows the paper's energy-based Eq. (16), extended by summing energy across all RGB channels. It is not PSNR.
- For mixed noise, a sigma-density heatmap is emitted only when both dimensions vary; one varying parameter produces a line chart; a single condition produces an algorithm comparison bar chart.

## Scientific scope

- No new synthetic constant-field or step-edge diagnostics are launched behind the user's back. The GUI diagrams now come from the selected actual image, noise model, noise parameters, selected algorithms, window sizes, and repeat records.
- The paper's scalar/grayscale experimental figures are not claimed as color-image results. Actual RGB surfaces are represented as luminance maps and clearly labeled as such.
- Filter I is not claimed as implemented; selected methods determine the algorithms shown in the actual charts.

## GUI verification limitation

Python syntax compilation and backend/integration tests passed. A live Streamlit browser session was not launched in this environment because Streamlit is not installed there. Install dependencies from `requirements.txt` and run `streamlit run app.py` locally for final browser/UI verification.

## Pembaruan tampilan dashboard (2 Desember 2026)

Permintaan pembaruan:
- Semua diagram performa aktual ditampilkan bersamaan, tanpa dropdown pemilih diagram/metrik.
- Histogram residual menempatkan legend di luar area plot, pada baris terpisah di bagian atas.

Implementasi:
- GUI membuat seluruh metrik yang tersedia di `metrics_raw.csv`: `SNR_dB`, `PSNR_dB`, `SSIM`, `MSE`, `MAE`, dan `runtime_seconds`.
- Setiap metrik ditampilkan pada panel tersendiri. Jika eksperimen memuat beberapa citra/jendela, diagram dipisahkan menurut citra dan ukuran jendela.
- Ringkasan performa dalam GUI menampilkan mean dan standar deviasi seluruh metrik per algoritma; metrik dengan satuan berbeda tidak dipaksakan ke satu sumbu grafik.
- Legenda histogram residual dipindahkan ke figure-level legend di atas judul dan area histogram.
- `generate_all_metric_figures()` membaca CSV satu kali lalu membentuk semua diagram metrik yang tersedia.

Validasi pembaruan:
- `python -m compileall -q app.py adaptive_atmf tests`: lulus.
- `python -m unittest discover -s tests -v`: 17 pengujian lulus.
- Uji integrasi contoh: enam metrik menghasilkan enam diagram aktual (Gaussian, dua nilai sigma, satu ukuran jendela); diagram residual berhasil dibuat dan diperiksa secara visual, dengan legend tidak menutupi histogram.

Batas validasi: Streamlit belum tersedia pada lingkungan pengujian ini, sehingga rendering halaman browser tidak diverifikasi secara langsung. Sintaks dan alur backend yang dipanggil GUI sudah diperiksa.


## Validasi revisi tampilan dan penamaan

- Histogram intensitas luminansi dan histogram residual kini menempatkan legenda di dalam bingkai sumbu, dengan ruang kosong vertikal yang disediakan di bagian atas agar legenda tidak menimpa garis/batang histogram.
- Tabel GUI dan CSV unduhan utama menggunakan nama kolom berbahasa Indonesia yang mudah dibaca. CSV teknis dengan nama kolom internal tetap dipertahankan terpisah untuk audit dan pengolahan lanjutan.
- Label grafik dan nama berkas diagram metrik diperjelas. Nama internal metrik hanya dipakai di struktur data yang diperlukan program.
- Sidebar menampilkan ringkasan enam model gangguan serta keterangan untuk parameter noise dan parameter filter.
- Pengujian versi revisi: 20 unit test lulus; `compileall` berhasil. Dua histogram aktual telah dibuat dan diperiksa secara visual.
- Rendering aplikasi Streamlit pada browser belum dijalankan di lingkungan ini karena Streamlit tidak tersedia pada runtime pengujian.

## Final GUI readability revision

- Final automated verification after the readability revision: 20/20 unit tests pass.
- Python source compilation (`compileall`) passes.
- Actual luminance and residual histogram PNGs were generated from a test RGB image. In both plots the legend is inside the axes frame and placed in a reserved upper band; the bars/curves remain visible below it.
- Pure GUI formatting helpers were tested for algorithm names, noise names, friendly metric column labels, and readable condition labels.
- A Streamlit browser session was not launched in this environment because Streamlit is not installed in the runtime. Install dependencies and run `streamlit run app.py` locally to verify browser-specific rendering.

## Revisi dropdown penjelasan dan tata letak grafik (2 Desember 2026)

- Penjelasan model gangguan diubah dari kotak informasi yang selalu terbuka menjadi expander yang dapat dibuka/tutup per model terpilih.
- Penjelasan parameter filter juga menggunakan expander tersendiri agar sidebar lebih ringkas dan konsisten dengan daftar penjelasan algoritma.
- Parameter khusus hanya ditampilkan jika algoritmanya dipilih: alpha untuk Fixed ATMF, threshold T untuk Proposed, rentang alpha untuk Jaeckel, serta mode varians dan jumlah sampel MAD untuk Taguchi. Nilai default internal tetap disediakan untuk menjaga antarmuka ke mesin eksperimen.
- Label sumbu diagram dipersingkat (contoh `SNR (dB; Pers. 16)`) sedangkan judul dan subjudul memuat konteks metrik, citra, serta ukuran jendela secara terpisah. Ini mencegah label sumbu vertikal bertabrakan dengan judul panjang.
- Plot SNR satu-kondisi dibuat ulang dari data uji dan diperiksa secara visual; judul, subjudul, label sumbu, dan label algoritma memiliki ruang terpisah.
- Validasi terbaru: 22/22 unit test lulus; `python -m compileall -q .` lulus.
- GUI Streamlit belum diuji dalam sesi browser pada runtime ini karena Streamlit tidak terpasang. Rendering interaktif tetap perlu diperiksa setelah instalasi lokal.
