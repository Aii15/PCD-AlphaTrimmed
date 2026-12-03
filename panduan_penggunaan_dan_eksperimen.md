# Panduan Operasional, Eksperimen, dan Validasi Sistem

Dokumen ini menetapkan prosedur operasional standar (*Standard Operating Procedure*) untuk menjalankan eksperimen melalui antarmuka grafis (GUI) maupun antarmuka baris perintah (CLI), menginterpretasikan berkas keluaran, serta melaksanakan protokol pengujian sistem.

---

## 1. Antarmuka Grafis Berbasis Web (Streamlit GUI)

Proyek ini menyediakan antarmuka grafis interaktif berbasis Streamlit yang terhubung langsung ke mesin orkestrasi `run_experiment` yang sama dengan CLI, sehingga menjamin konsistensi hasil dan meniadakan duplikasi kode algoritma.

Untuk meluncurkan antarmuka grafis dari direktori akar proyek, jalankan perintah:
```bash
streamlit run app.py
```

### Alur Kerja dan Fitur Analitis GUI:
1. **Input Citra Referensi:** Unggah satu atau beberapa citra RGB bersih (*ground-truth*). Sistem akan membangkitkan derau sintetis dari citra referensi tersebut untuk mengukur kinerja restorasi secara terukur.
2. **Konfigurasi Parameter Eksperimen:** Panel navigasi samping (*sidebar*) menyediakan pengaturan model gangguan dan parameter filter yang dilengkapi dengan panel informasi (*expander*) mengenai karakteristik matematis setiap derau. Pengaturan spesifik algoritma—seperti ambang batas $T$ (*Proposed*), rentang kandidat $\alpha$ (*Jaeckel*), serta ukuran sampel MAD dan mode varians (*Taguchi*)—ditampilkan secara kontekstual sesuai algoritma yang dipilih.
3. **Visualisasi Dinamis Berbasis Data Aktual:**
   * **Inspeksi Visual & Peta $\alpha$:** Menampilkan perbandingan berdampingan (*side-by-side*) antara citra referensi, citra terkorupsi, citra hasil restorasi, serta distribusi spasial nilai $\alpha$ yang dipilih oleh filter adaptif.
   * **Grafik Kinerja Metrik:** Sistem secara otomatis menyesuaikan visualisasi berdasarkan variabel bebas yang diuji: kurva garis dengan bilah galat (*error bars* simpangan baku) untuk variasi satu parameter, *heatmap* dua dimensi untuk variasi simultan parameter $\sigma$ dan densitas impuls pada derau *Mixed*, atau diagram batang komparatif untuk pengujian parameter tunggal.
   * **Analisis Permukaan Luminansi 3D & Histogram:** Membangkitkan visualisasi permukaan 3D pada kanal luminansi ($Y = 0.299R + 0.587G + 0.114B$), histogram distribusi intensitas, serta histogram residual langsung dari berkas citra hasil eksperimen. Tata letak legenda ditempatkan pada ruang kosong terdedikasi di bagian atas bingkai diagram guna mencegah tumpang tindih dengan kurva data.
4. **Ekspor Data & Laporan:** Tabel evaluasi dan berkas CSV utama diformat menggunakan nomenklatur bahasa Indonesia yang deskriptif (misalnya `Rata-rata SNR (Pers. 16, dB)` dan `Waktu proses total (detik)`). Berkas CSV teknis dengan penamaan variabel internal juga disediakan secara terpisah untuk keperluan audit kode dan reproduksibilitas. Seluruh artefak keluaran GUI diarsipkan secara otomatis di bawah direktori `outputs/gui_runs/`.

---

## 2. Antarmuka Baris Perintah (CLI) untuk Eksperimen Sistematis

Untuk eksekusi eksperimen berskala besar (*batch processing*) yang otomatis dan terstruktur, gunakan skrip `main.py`.

### A. Protokol Pengujian Enam Model Gangguan

* **1. Derau Gaussian:**
  ```bash
  python main.py --images dataset/peppers.png --noise gaussian --sigmas 0.02 0.05 0.10 0.15 --window-sizes 3 5 7 --repeats 5 --output results/gaussian
  ```

* **2. Derau Salt-and-Pepper:**
  ```bash
  python main.py --images dataset/peppers.png --noise salt_pepper --densities 0.05 0.10 0.20 0.30 --window-sizes 3 5 7 --repeats 5 --output results/salt_pepper
  ```

* **3. Derau Speckle:**
  ```bash
  python main.py --images dataset/peppers.png --noise speckle --sigmas 0.02 0.05 0.10 0.15 --window-sizes 3 5 7 --repeats 5 --output results/speckle
  ```

* **4. Derau Poisson** *(nilai puncak/peak yang lebih rendah mengindikasikan tingkat derau relatif yang lebih tinggi)*:
  ```bash
  python main.py --images dataset/peppers.png --noise poisson --poisson-peaks 10 20 40 80 --window-sizes 3 5 7 --repeats 5 --output results/poisson
  ```

* **5. Derau Uniform:**
  ```bash
  python main.py --images dataset/peppers.png --noise uniform --amplitudes 0.02 0.05 0.10 0.15 --window-sizes 3 5 7 --repeats 5 --output results/uniform
  ```

* **6. Derau Mixed (Kombinasi Gaussian + Salt-and-Pepper):**
  ```bash
  python main.py --images dataset/peppers.png --noise mixed --sigmas 0.02 0.05 0.10 --densities 0.05 0.10 0.20 --window-sizes 3 5 7 --repeats 5 --output results/mixed
  ```

### B. Eksekusi Multi-Citra dan Konfigurasi Lanjutan

* **Evaluasi Himpunan Citra Uji Sekaligus:**
  ```bash
  python main.py --images dataset/peppers.png dataset/baboon.png dataset/lena.png --noise gaussian --sigmas 0.05 0.10 --window-sizes 5 --repeats 5 --output results/multi_image
  ```

* **Konfigurasi Mode Estimasi Varians Filter Taguchi:**
  Gunakan argumen `--variance-mode` untuk menentukan sumber informasi varians derau bagi estimator Taguchi:
  * `--variance-mode estimated` *(Bawaan / Default)*: Mengestimasi varians global secara terpisah untuk kanal R, G, dan B menggunakan median dari estimasi *scaled-MAD* lokal sesuai Persamaan (15) pada literatur rujukan (Öten & de Figueiredo, 2004). Metode ini mengasumsikan bahwa sebagian besar jendela sampel bersifat konstan secara lokal; tekstur kompleks dan tepi tajam dapat menimbulkan bias estimasi.
  * `--variance-mode oracle`: Menggunakan peta varians kondisional analitik yang dihitung langsung dari citra referensi bersih dan parameter model gangguan. Mode ini merupakan **eksperimen teoretis (*oracle*)** untuk mengukur batas atas kinerja algoritma dan tidak merepresentasikan metode restorasi buta pada citra nyata.

  Contoh eksekusi mode *oracle*:
  ```bash
  python main.py --images dataset/peppers.png --noise gaussian --sigmas 0.05 --variance-mode oracle --output results/taguchi_oracle
  ```

---

## 3. Struktur Artefak Keluaran (*Output Artifacts*)

Setiap sesi eksekusi menghasilkan hierarki berkas terstruktur di dalam direktori tujuan (`--output`):

### A. Direktori Akar Eksperimen
* `metrics_raw.csv`: Catatan pengukuran lengkap untuk setiap filter dan setiap pengulangan (*repeat*), mencakup seluruh metrik kualitas citra, waktu eksekusi pemfilteran, waktu estimasi varians, serta *random seed* yang digunakan.
* `metrics_summary.csv`: Agregasi statistik yang memuat nilai rerata (*mean*) dan simpangan baku (*standard deviation*) untuk setiap kombinasi kondisi pengujian.
* `run_manifest.json`: Berkas manifes konfigurasi sistem lengkap untuk menjamin ketertelusuran (*traceability*) dan reproduksibilitas eksperimen.
* Grafik kurva evaluasi PSNR terhadap variasi parameter gangguan (dihasilkan secara otomatis apabila terdapat lebih dari satu tingkat parameter derau).

### B. Sub-direktori Kondisi Spesifik (Citra / Tingkat Derau / Ukuran Jendela)
* `original.png` dan `noisy.png`: Citra bersih referensi dan realisasi citra terkorupsi pada pengulangan pertama.
* `<nama_filter>.png`: Citra hasil restorasi untuk masing-masing estimator yang dievaluasi.
* `<nama_filter>_alpha.png`: Representasi visual peta nilai $\alpha$ lokal (dirata-ratakan lintas kanal RGB untuk keperluan visualisasi).
* `comparison.png`: Montase perbandingan visual terpadu yang menyandingkan citra referensi, citra berderau, dan seluruh hasil restorasi metode.
* `condition.json`: Metadata parameter spesifik dan *random seed* untuk kondisi pengujian terkait.

---

## 4. Prinsip Reproduksibilitas dan Protokol Validasi

### Keadilan Komparasi (*Experimental Fairness*)
Pada setiap siklus pengulangan (*repeat*), mesin eksperimen membangkitkan satu realisasi derau menggunakan *random seed* yang tercatat. Seluruh algoritma yang dipilih memproses **realisasi citra berderau yang identik** sebelum sistem membangkitkan realisasi untuk pengulangan berikutnya. Untuk menjaga validitas ilmiah, gunakan himpunan citra uji dan konfigurasi parameter yang seragam bagi seluruh metode tanpa melakukan penyetelan parameter (*hyperparameter tuning*) yang bias terhadap data uji tertentu.

### Pengujian Integritas Perangkat Lunak (*Unit Testing*)
Jalankan rangkaian pengujian unit otomatis dari direktori akar proyek untuk memverifikasi validitas pembangkitan derau, konsistensi dimensi tensor RGB, serta akurasi komputasi metrik:

```bash
python -m unittest discover -s tests -v
```

*(Catatan Validasi: Keberhasilan eksekusi pengujian unit menjamin kebenaran teknis implementasi perangkat lunak, namun tetap harus dilengkapi dengan verifikasi perhitungan analitik manual dan tinjauan asumsi statistik pada laporan penelitian).*