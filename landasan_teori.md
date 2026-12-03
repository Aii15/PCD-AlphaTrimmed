# Landasan Teori, Pemodelan Derau, dan Batasan Ilmiah

Dokumen ini memaparkan landasan metodologis, formulasi matematis algoritma filter, pemodelan tiga gangguan utama, definisi metrik evaluasi, serta arsitektur optimasi komputasi pada proyek *Adaptive Alpha-Trimmed Mean Filter (ATMF)*. Landasan teoritis utama mengacu pada literatur Remzi Öten dan Rui J. P. de Figueiredo (2004).

---

## 1. Model Citra dan *Order Statistics*

Citra masukan dibaca dalam ruang warna RGB dan dinormalisasi ke dalam rentang intensitas kontinu $f(x,y,c) \in [0, 1]$, di mana $c \in \{R, G, B\}$. Jendela ketetanggaan lokal berbentuk persegi berukuran $w \times w$ (dengan $w$ bilangan ganjil) memuat $n = w^2 = 2N + 1$ sampel skalar per kanal. Pada batas tepi citra, diterapkan teknik *reflection padding* guna mempertahankan dimensi spasial keluaran.

Sampel lokal di dalam jendela diurutkan secara menaik untuk membentuk statistik urutan (*order statistics*):
$$x_{(1)} \le x_{(2)} \le \dots \le x_{(n)}$$

---

## 2. Formulasi Algoritma Filter

### 2.1 *Alpha-Trimmed Mean Filter* (ATMF) Dasar
Untuk parameter pemangkasan per ekor $0 \le \alpha < 0.5$, banyaknya sampel ekstrem yang dibuang dari masing-masing ujung distribusi adalah $k = \lfloor \alpha n \rfloor$. Estimator *inner alpha-trimmed mean* dirumuskan sebagai:
$$m_n(\alpha) = \frac{1}{n - 2k} \sum_{j = k + 1}^{n - k} x_{(j)}$$

* **Sifat Batas:** Jika $\alpha = 0$, estimator identik dengan *Arithmetic Mean*. Jika $\alpha \to 0.5$, estimator konvergen menuju *Median* ($x_{(N+1)}$).

### 2.2 Taksonomi Enam Metode yang Dievaluasi

| Kategori | Metode | Formulasi & Mekanisme Pemilihan Parameter |
| :--- | :--- | :--- |
| **Pembanding Non-Adaptif** | **Arithmetic Mean** | $y = \frac{1}{n}\sum_{j=1}^n x_j$. Optimal untuk derau Gaussian aditif pada area homogen, namun mengaburkan tepi. |
| **Pembanding Non-Adaptif** | **Median** | $y = x_{(N+1)}$. Memiliki *breakdown point* 50% terhadap impuls, namun berpotensi menghapus detail halus. |
| **Pembanding Non-Adaptif** | **Fixed ATMF** | Menggunakan $m_n(\alpha)$ dengan nilai $\alpha$ konstan (bawaan $\alpha = 0.20$) di seluruh piksel citra. |
| **Pembanding Adaptif** | **Taguchi (Filter II)** | Menghitung varians sinyal $\widehat{\sigma}_s^2(i) = \max(s_i^2 - \sigma_n^2(i), 0)$ dan koefisien aktivitas $k_i = \frac{\widehat{\sigma}_s^2(i)}{\widehat{\sigma}_s^2(i) + \sigma_n^2(i)}$, lalu menetapkan $\alpha_i = \frac{(n-1)k_i}{2n}$. |
| **Pembanding Adaptif** | **Jaeckel (Filter III)** | Memilih $\widehat{\alpha}_{\text{opt}} = \arg\min_{\alpha \in \mathcal{A}} V_n(\alpha)$ pada interval $\mathcal{A} \subseteq [0.15, 0.45]$ dengan meminimalkan estimasi varians asimtotik *Winsorized*:<br>$$V_n(\alpha) = \frac{1}{(1-2\alpha)^2} \left[ \frac{1}{n}\sum_{j=k+1}^{n-k}(x_{(j)} - m_n(\alpha))^2 + \alpha(x_{(k+1)} - m_n(\alpha))^2 + \alpha(x_{(n-k)} - m_n(\alpha))^2 \right]$$ |
| **Metode Utama** | **Proposed ATMF** | Menghitung rerata pusat $A_i = \frac{1}{2i+1}\sum_{j=N-i}^{N+i} x_{(j)}$ untuk radius $i=0,\dots,N$ yang berkorespondensi dengan $\alpha_i = \frac{N-i}{n}$. Kandidat diterima dari arah median menuju mean selama memenuhi kriteria beda hingga simetri lokal:<br>$$D_i = n |A_i - A_{i+1}| \le T \quad (T = 0.5)$$ |

### Rasionalisasi Pengecualian Filter I (Restrepo–Bovik)
**Filter I (Restrepo–Bovik) secara eksplisit tidak disertakan dalam eksekusi komparatif.** Metode asli tahun 1988 tersebut memerlukan statistik impulsivitas ekor (*tail-impulsivity*) serta statistik *quasi-range* untuk deteksi tepi yang bergantung pada ambang batas (*threshold*) hasil kalibrasi Monte-Carlo spesifik per ukuran jendela. Selain itu, evaluasi komparatif akhir pada makalah Öten & de Figueiredo (2004) berfokus pada Taguchi, Jaeckel, dan *Proposed Filter*, serta mencatat sensitivitas tinggi Filter I terhadap penyimpangan model derau.

---

## 3. Pemodelan Tiga Gangguan Utama (Noise Models)

Versi perangkat lunak ini memfokuskan evaluasi secara mendalam pada tiga skenario gangguan fundamental untuk citra ternormalisasi $f \in [0, 1]$:

1. **Gaussian Additive Noise:**
   $$g = f + n, \qquad n \sim \mathcal{N}(0, \sigma^2)$$
   Derau aditif normal ber-mean nol dibangkitkan secara independen pada masing-masing kanal R, G, dan B dengan varians $\sigma^2$.

2. **Salt-and-Pepper Impulse Noise:**
   Dengan densitas impuls total $p \in [0, 1]$, piksel spasial digantikan dengan nilai ekstrem minimum $0$ (*pepper*) dengan probabilitas $p/2$, nilai maksimum $1$ (*salt*) dengan probabilitas $p/2$, atau dipertahankan ($f$) dengan probabilitas $1-p$. Pembangkitan menggunakan satu *mask* spasial per piksel RGB sehingga seluruh kanal pada koordinat terdampak berubah menjadi hitam atau putih secara serentak. Momen kondisional error $e = g - f$ sebelum *clipping* adalah:
   $$\mathbb{E}[e \mid f] = p\left(\frac{1}{2} - f\right), \qquad \operatorname{Var}(e \mid f) = \frac{p}{2}\left[f^2 + (1-f)^2\right] - p^2\left(\frac{1}{2} - f\right)^2$$

3. **Mixed Gaussian + Salt-and-Pepper Noise:**
   Citra terlebih dahulu dikenai derau aditif Gaussian dengan simpangan baku $\sigma$, kemudian diikuti oleh penggantian impuls *Salt-and-Pepper* dengan densitas total $p$. Model majemuk ini membentuk distribusi lokal multimodal yang menyimpang dari asumsi distribusi simetris unimodal. Varians kondisional teoretis sebelum *clipping* dirumuskan sebagai:
   $$\operatorname{Var}(e \mid f) = (1-p)\sigma^2 + \frac{p}{2}\left[f^2 + (1-f)^2\right] - \left[p\left(\frac{1}{2} - f\right)\right]^2$$

### Efek Pemotongan Rentang Dinamis (*Clipping*)
Seluruh citra terkorupsi dipotong (*clipped*) ke interval $[0, 1]$ untuk merepresentasikan batas saturasi citra digital 8-bit. Operasi *clipping* ini memodifikasi ekor distribusi probabilitas di sekitar batas $0$ dan $1$ sehingga varians empiris pasca-*clipping* sedikit berbeda dari varians analitis pra-*clipping*.

---

## 4. Metrik Evaluasi Objektif

Untuk mengukur kinerja restorasi terhadap citra referensi bersih $f$ dan citra terestorasi $g_r$ dengan total elemen $N_p = H \times W \times 3$:

* **Mean Squared Error (MSE):** $\mathrm{MSE} = \frac{1}{N_p}\sum_{x,y,c}(f - g_r)^2$ *(lebih rendah lebih baik)*.
* **Mean Absolute Error (MAE):** $\mathrm{MAE} = \frac{1}{N_p}\sum_{x,y,c}|f - g_r|$ *(lebih rendah lebih baik)*.
* **Signal-to-Noise Ratio (SNR — Persamaan 16 Paper):**
  $$\mathrm{SNR} = 10\log_{10}\left(\frac{\sum_{x,y,c} f(x,y,c)^2}{\sum_{x,y,c} (g_r(x,y,c) - f(x,y,c))^2}\right) \;\text{dB}$$
  *(Catatan: SNR berbasis energi sinyal ini merupakan metrik yang berbeda secara definisi dari PSNR dan dilaporkan secara terpisah).*
* **Peak Signal-to-Noise Ratio (PSNR):** $\mathrm{PSNR} = 10\log_{10}\left(\frac{1}{\mathrm{MSE}}\right) \;\text{dB}$ *(lebih tinggi lebih baik)*.
* **Structural Similarity Index (SSIM):** Mengukur kesamaan luminansi, kontras, dan informasi struktural lokal menggunakan implementasi `scikit-image` dengan `data_range=1.0`.

---

## 5. Optimasi Arsitektur Komputasi & Batasan Ilmiah

### Akselerasi Kinerja (*Benchmark-Driven Optimization*)
* **Proposed Filter:** Menggunakan struktur data *prefix sums* pada jalur NumPy standar, serta memanfaatkan kernel kompilasi paralel **Numba JIT** secara selektif pada citra beresolusi besar guna menghindari alokasi matriks jendela geser secara simultan. (Hasil numerik tervalidasi identik dengan referensi NumPy dalam toleransi absolut $10^{-6}$).
* **Taguchi & Jaeckel:** Dipertahankan pada *backend* NumPy tervektorisasi penuh (*fully vectorized*) karena terbukti lebih efisien pada dimensi pengujian standar.
* **Mean & Median:** Mean dieksekusi tanpa pengurutan, sedangkan Median memanfaatkan partisi elemen ke-$k$ (`np.partition`).

### Batasan Ruang Lingkup Ilmiah
1. **Ekstensi RGB *Channel-Wise*:** Algoritma diterapkan secara independen pada kanal R, G, dan B; bukan merupakan *vector-order-statistic filter* dan tidak memodelkan kovariansi lintas kanal warna.
2. **Mode Varians Taguchi:** Mode `estimated` menggunakan estimasi global berbasis median $1.483 \times \mathrm{MAD}$ lokal (Pers. 15 paper) yang dapat terbias pada area bertekstur padat. Mode `oracle` menggunakan peta varians analitis sintetis dan wajib dilaporkan terpisah sebagai skenario non-buta (*non-blind*).
3. **Kesesuaian Klaim:** Kinerja algoritma bergantung pada karakteristik citra, jenis gangguan, intensitas derau, dan ukuran jendela; tidak ada klaim superioritas universal pada seluruh kondisi.