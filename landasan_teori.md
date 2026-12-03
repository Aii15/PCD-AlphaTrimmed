# Landasan Teori, Pemodelan Derau, dan Batasan Ilmiah

Dokumen ini memaparkan landasan metodologis, formulasi matematis model gangguan, strategi ekstensi pemrosesan citra berwarna, optimalisasi arsitektur komputasi, serta batasan ruang lingkup ilmiah dari proyek *Adaptive Alpha-Trimmed Mean Filter (ATMF)*.

---

## 1. Taksonomi Algoritma Filter

Sistem mengimplementasikan enam estimator statistik urutan (*order-statistic*) dan rata-rata bergerak yang dikelompokkan ke dalam tiga kategori evaluasi:

| Kategori | Metode | Mekanisme Kerja & Karakteristik Estimasi |
| :--- | :--- | :--- |
| **Pembanding Non-Adaptif** (*Baseline*) | *Arithmetic Mean* | Menghitung rerata aritmetika seluruh sampel dalam jendela lokal. Optimal secara statistik untuk derau Gaussian aditif murni, namun menyebabkan degradasi ketajaman tepi (*edge blurring*). |
| **Pembanding Non-Adaptif** (*Baseline*) | *Median* | Mengambil nilai tengah dari urutan sampel lokal. Memiliki ketangguhan (*breakdown point*) tinggi terhadap derau impulsif (*salt-and-pepper*), namun kurang efisien pada derau distribusi normal. |
| **Pembanding Non-Adaptif** (*Baseline*) | *Fixed Alpha-Trimmed Mean* | Menerapkan pemangkasan persentase sampel ekstrem secara konstan berdasarkan parameter $\alpha$ tetap di seluruh domain spasial citra. |
| **Pembanding Adaptif** | *Taguchi (Filter II)* | Menyesuaikan parameter pemangkasan $\alpha$ secara lokal berdasarkan rasio antara aktivitas statistik jendela lokal dan estimasi varians derau. |
| **Pembanding Adaptif** | *Jaeckel (Filter III)* | Menentukan nilai $\alpha$ optimal dengan meminimalkan estimasi empiris varians asimtotik *Winsorized* pada setiap jendela lokal. |
| **Metode Utama** | *Proposed Symmetry-Based ATMF* | Menentukan lebar dukungan pusat (*central support*) yang dipertahankan secara adaptif berdasarkan evaluasi kriteria simetri distribusi sampel lokal. |

### Rasionalisasi Pengecualian Filter I (Restrepo–Bovik)
**Filter I (Restrepo–Bovik) secara eksplisit tidak disertakan dalam komparasi eksekusi.** Formulasi asli tahun 1988 mengombinasikan statistik impulsivitas ekor (*tail-impulsivity*) dengan statistik tepi *quasi-range* yang bergantung pada ambang batas (*threshold*) hasil kalibrasi simulasi Monte-Carlo. Implementasi yang akurat secara teoretis menuntut modul deteksi tepi serta selektor yang dikalibrasi ulang secara terpisah untuk setiap ukuran jendela spasial. Lebih lanjut, evaluasi komparatif akhir pada literatur rujukan utama (Öten & de Figueiredo, 2004) berfokus pada komparasi antara Taguchi, Jaeckel, dan metode yang diusulkan, serta menyoroti kelemahan Filter I terhadap penyimpangan model derau. Oleh karena itu, kerangka kerja ini menghindari penyertaan aproksimasi parsial yang dapat membiaskan validitas komparasi.

---

## 2. Formulasi Enam Model Gangguan (Derau)

Seluruh model gangguan dibangkitkan secara sintetis pada citra dengan rentang intensitas ternormalisasi $f \in [0, 1]$:

1. **Gaussian:** Derau putih aditif normal dengan distribusi $n \sim \mathcal{N}(0, \sigma^2)$:
   $$g = f + n$$
2. **Salt-and-Pepper (Impulsif):** Korupsi piksel spasial yang mengganti intensitas asli menjadi nilai ekstrem minimum ($0$) atau maksimum ($1$) dengan probabilitas total $p$, masing-masing memiliki probabilitas kemunculan $p/2$.
3. **Speckle:** Derau multiplikatif yang proporsional terhadap intensitas sinyal lokal dengan $n \sim \mathcal{N}(0, \sigma^2)$:
   $$g = f + f \cdot n$$
4. **Poisson:** Derau pencacahan foton (*shot noise*) yang bergantung pada intensitas piksel dan parameter skala puncak $P$ (nilai $P$ yang lebih kecil merepresentasikan tingkat derau relatif yang lebih tinggi):
   $$g = \frac{\text{Poisson}(f \cdot P)}{P}$$
5. **Uniform:** Derau aditif dengan fungsi kepadatan probabilitas seragam $u \sim \mathcal{U}(-a, a)$ dan varians teoretis $\sigma_u^2 = a^2 / 3$:
   $$g = f + u$$
6. **Mixed (Campuran):** Degradasi majemuk yang menerapkan derau aditif Gaussian terlebih dahulu, kemudian diikuti oleh penggantian piksel impulsif *Salt-and-Pepper*.

### Efek Pemotongan Rentang Dinamis (*Clipping*)
Secara bawaan (*default*), intensitas piksel hasil penambahan derau dipotong (*clipped*) ke dalam interval $[0, 1]$ untuk merepresentasikan keterbatasan rentang dinamis citra digital 8-bit yang dinormalisasi. Operasi *clipping* ini menginduksi distorsi pada ekor distribusi probabilitas di sekitar batas saturasi $0$ dan $1$. Perilaku ini dicatat secara eksplisit dalam metadata eksperimen untuk menjaga akurasi analisis statistik.

---

## 3. Strategi Pemrosesan Citra Berwarna (RGB)

Estimator statistik urutan yang dirujuk dalam literatur dasar diformulasikan untuk sinyal skalar (citra derajat keabuan / *grayscale*). Dalam kerangka kerja ini, setiap algoritma diterapkan secara **independen pada masing-masing kanal kromatik R, G, dan B** (*marginal ordering / component-wise filtering*).

* **Keunggulan Metodologis:** Pendekatan pemrosesan per kanal menjamin transparansi algoritmik, kemudahan reproduksi eksperimen, serta kompatibilitas langsung dengan formulasi skalar asli.
* **Keterbatasan Komputasional:** Pendekatan ini **bukan** merupakan filter statistik urutan vektor (*vector-order-statistic filter*) dan tidak memodelkan korelasi maupun kovariansi antar-kanal warna. Akibatnya, terdapat potensi munculnya artefak pergeseran warna (*chromaticity shift*) pada kondisi derau berintensitas tinggi. Keterbatasan ini wajib didokumentasikan dalam pembahasan hasil penelitian.

---

## 4. Arsitektur Kinerja dan Optimalisasi Komputasi

Optimalisasi efisiensi eksekusi dirancang berdasarkan pengujian tolok ukur (*benchmark-driven optimization*):
* **Arithmetic Mean:** Menggunakan reduksi penjumlahan matriks secara langsung tanpa melalui operasi pengurutan (*sorting*).
* **Median:** Memanfaatkan algoritma partisi seleksi elemen ke-$k$ (*kth-element partition*) yang memiliki kompleksitas waktu linier rata-rata, menggantikan pengurutan penuh.
* **Estimasi Varians (MAD):** Komputasi *Median Absolute Deviation* lokal diimplementasikan secara tervektorisasi penuh (*fully vectorized*).
* **Proposed Filter:** Memanfaatkan struktur data *prefix sums* pada jalur NumPy standar, serta dilengkapi akselerasi kompilasi *Just-In-Time* opsional menggunakan **Numba JIT** untuk citra beresolusi tinggi (minimal $512 \times 512$ piksel per kanal) guna mencegah alokasi memori seluruh jendela geser secara simultan. Jalur eksekusi NumPy murni tetap dipertahankan melalui parameter `use_acceleration=False` sebagai referensi validasi numerik.
* **Taguchi & Jaeckel:** Dipertahankan pada *backend* NumPy tervektorisasi karena terbukti memberikan efisiensi waktu eksekusi yang optimal pada dimensi citra pengujian standar.

---

## 5. Ruang Lingkup dan Batasan Ilmiah

1. **Tujuan Tolok Ukur:** Perangkat lunak ini berfungsi sebagai instrumen evaluasi komparatif yang objektif, bukan untuk membuktikan superioritas mutlak satu metode pada seluruh spektrum gangguan.
2. **Konfigurasi Parameter Rujukan:** Ambang batas kriteria simetri pada metode utama (*Proposed*) ditetapkan pada $T = 0.5$, dan ruang pencarian diskrit parameter $\alpha$ pada metode **Jaeckel** dibatasi pada interval $[0.15, 0.45]$ sesuai dengan parameter eksperimental pada makalah Öten & de Figueiredo (2004). Setiap modifikasi pada konstanta ini harus dideklarasikan secara eksplisit.
3. **Sensitivitas Estimasi Varians Taguchi:** Kinerja estimator Taguchi bergantung secara langsung pada akurasi estimasi varians derau. Hasil yang diperoleh melalui mode estimasi buta (*estimated*) dan mode *oracle* menjawab hipotesis penelitian yang berbeda dan tidak diperkenankan untuk digabungkan dalam satu tabel pemeringkatan tanpa pemisahan label yang jelas.
4. **Interpretasi Multi-Metrik:** Metrik evaluasi objektif (**PSNR, SSIM, SNR, MSE, MAE**) merepresentasikan karakteristik fidelitas sinyal dan kemiripan struktural yang berbeda dari efisiensi waktu komputasi maupun persepsi kualitas visual. Seluruh indikator harus dianalisis secara holistik.