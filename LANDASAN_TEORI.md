# Landasan Teori dan Pemetaan ke Implementasi

Dokumen ini menjelaskan persamaan yang menjadi dasar implementasi dalam proyek. Landasan utama filter adaptif mengacu pada Remzi Öten dan Rui J. P. de Figueiredo (2004), *Adaptive Alpha-Trimmed Mean Filters Under Deviations From Assumed Noise Model*, IEEE Transactions on Image Processing, 13(5), 627–639, DOI: 10.1109/TIP.2003.821115.

## 1. Model citra dan representasi

Citra masukan dibaca sebagai RGB dan dinormalisasi ke rentang intensitas `[0,1]`. Setiap kanal diproses sebagai sinyal skalar. Untuk citra bersih `f(x,y,c)` dan citra terdistorsi `g(x,y,c)`, model aditif umum dituliskan:

\[
 g(x,y,c)=f(x,y,c)+n(x,y,c).
\]

Jendela berukuran `w x w` memuat `n=w^2` sampel pada setiap kanal. Ukuran jendela yang digunakan harus ganjil sehingga jumlah sampel ganjil, yaitu `n=2N+1`. Pada batas citra digunakan *reflect padding*.

**Catatan ekstensi warna:** paper merumuskan estimator pada sampel skalar. Program menerapkannya secara independen pada kanal R, G, dan B. Karena tidak ada pengurutan vektor RGB atau model korelasi antarkanal, metode ini disebut ekstensi *channel-wise*, bukan filter vektor warna.

## 2. Order Statistics

Sampel lokal diurutkan secara menaik:

\[
 x_{(1)}\leq x_{(2)}\leq\dots\leq x_{(n)}.
\]

Sampel terurut tersebut disebut *order statistics*. Median dan Alpha-Trimmed Mean memilih atau menghitung nilai berdasarkan urutan ini. Pengurutan membuat filter dapat membedakan nilai pusat dari nilai ekstrem dalam satu jendela.

## 3. Alpha-Trimmed Mean Filter

Untuk parameter `0 <= alpha < 0.5`, jumlah sampel yang dipangkas pada setiap ekor adalah:

\[
 k=\lfloor\alpha n\rfloor.
\]

Estimator *inner alpha-trimmed mean* adalah:

\[
 m_n(\alpha)=\frac{1}{n-2k}\sum_{j=k+1}^{n-k}x_{(j)}.
\]

Alpha menunjukkan fraksi pemangkasan **per ekor**. Jika `n=25` dan `alpha=0.20`, maka lima sampel terendah dan lima sampel tertinggi dibuang. Jumlah yang dibuang secara keseluruhan adalah sepuluh sampel, bukan lima sampel.

Sifat penting:

- `alpha=0`: semua sampel digunakan sehingga sama dengan arithmetic mean.
- Alpha yang semakin besar: semakin banyak sampel ekstrem dibuang.
- Alpha mendekati 0.5: estimator mendekati median.
- Alpha harus kurang dari 0.5 agar masih ada sampel yang dipertahankan.

## 4. Filter pembanding non-adaptif

### 4.1 Arithmetic Mean Filter

\[
 y=\frac{1}{n}\sum_{j=1}^{n}x_j.
\]

Seluruh sampel diberi bobot sama. Mean sederhana dan efektif untuk gangguan aditif bermean nol pada area halus, tetapi sensitif terhadap pencilan.

### 4.2 Median Filter

Untuk `n=2N+1`:

\[
 y=x_{(N+1)}.
\]

Median adalah sampel tengah setelah pengurutan. Median robust terhadap pencilan impulsif, tetapi dapat menghilangkan detail tipis dan tekstur.

### 4.3 Fixed Alpha-Trimmed Mean

Metode ini menggunakan persamaan ATMF dengan alpha tetap untuk seluruh jendela. Program menggunakan alpha default 0.20. Metode ini menjadi baseline untuk menilai manfaat adaptasi alpha.

## 5. Taguchi Adaptive Filter (Filter II)

Taguchi mengatur alpha menurut aktivitas lokal dan estimasi varians noise. Misalkan `s_i^2` adalah varians sampel pengamatan pada jendela ke-i dan `sigma_n^2(i)` adalah varians noise pada jendela tersebut. Varians sinyal diperkirakan dengan:

\[
 \widehat{\sigma}_{s}^{2}(i)=\max\left(s_i^2-\sigma_n^2(i),0\right).
\]

Koefisien aktivitas lokal:

\[
 k_i=\frac{\widehat{\sigma}_{s}^{2}(i)}{\widehat{\sigma}_{s}^{2}(i)+\sigma_n^2(i)},\qquad 0\leq k_i\leq1.
\]

Parameter alpha yang digunakan:

\[
 \alpha_i=\frac{(n-1)k_i}{2n}.
\]

Output jendela adalah `m_n(alpha_i)`. Jika variasi pengamatan lebih banyak dijelaskan oleh noise, estimasi varians sinyal menjadi kecil dan alpha turun, sehingga filter lebih menyerupai mean. Jika aktivitas sinyal besar dibandingkan varians noise, alpha meningkat dan lebih banyak sampel ekstrem dipangkas.

**Kebutuhan varians noise:** Taguchi membutuhkan nilai varians noise. Paper membahas estimasi robust berdasarkan MAD lokal. Program menyediakan dua mode:

1. `estimated`: menghitung MAD pada banyak jendela lokal, mengalikan median skala lokal dengan 1.483, mengambil median antarlokasi, lalu menguadratkannya. Ini mengikuti strategi pada persamaan (15) paper.
2. `oracle`: memakai peta varians analitis yang diketahui karena noise dibangkitkan dari citra bersih sintetis. Ini merupakan eksperimen oracle, bukan kondisi blind denoising. Hasilnya wajib dilaporkan terpisah.

MAD didefinisikan:

\[
 \mathrm{MAD}=\operatorname{median}_j\left|x_j-\operatorname{median}(x)\right|.
\]

Faktor 1.483 merupakan faktor konsistensi skala untuk distribusi Gaussian. Estimasi dapat bias jika banyak jendela berisi tekstur atau tepi, dan tidak otomatis menjadi estimasi varians yang tepat untuk semua model noise non-Gaussian.

## 6. Jaeckel Adaptive Filter (Filter III)

Jaeckel memilih alpha yang meminimalkan estimasi varians asimtotik dari estimator trimmed mean. Paper menggunakan pendekatan *Winsorized Variance*. Untuk kandidat `alpha=k/n`, dengan batas sampel yang dipertahankan `x_(k+1)` dan `x_(n-k)`, estimasi yang diimplementasikan adalah:

\[
 V_n(\alpha)=\frac{1}{(1-2\alpha)^2}\left[
 \frac{1}{n}\sum_{j=k+1}^{n-k}(x_{(j)}-m_n(\alpha))^2
 +\alpha(x_{(k+1)}-m_n(\alpha))^2
 +\alpha(x_{(n-k)}-m_n(\alpha))^2
 \right].
\]

Kemudian dipilih:

\[
 \widehat{\alpha}_{opt}=\underset{\alpha\in\mathcal A}{\operatorname{argmin}}V_n(\alpha).
\]

Kumpulan kandidat `A` dibatasi agar `alpha*n` merupakan bilangan bulat dan alpha tidak mencapai 0.5. Program menggunakan rentang default `[0.15,0.45]` yang dibahas untuk eksperimen paper. Untuk setiap kandidat alpha, program menghitung trimmed mean dan skor varians, lalu memilih skor minimum.

*Trimming* membuang sampel ekstrem dari rata-rata. *Winsorization* membatasi kontribusi sampel ekstrem pada batas sampel pusat yang dipertahankan. Keduanya terkait, tetapi bukan operasi yang sama.

## 7. Filter I Restrepo-Bovik (konteks teori, tidak dijalankan)

Paper 2004 juga meninjau Filter I dari Restrepo dan Bovik. Skema tersebut memilih satu dari beberapa inner/outer trimmed-mean estimators berdasarkan statistik impulsivitas lokal, dan publikasi asalnya juga menggunakan statistik *quasi-range* untuk mendeteksi tepi. Nilai ambang ditentukan melalui simulasi Monte Carlo dan bergantung pada ukuran sampel serta asumsi distribusi noise.

Secara konseptual, statistik impulsivitas dipakai untuk memilih mean yang sesuai dengan panjang ekor noise: mean biasa untuk noise mendekati Gaussian, trimmed mean untuk ekor yang lebih berat, dan estimator yang lebih menekankan sampel ekstrem untuk distribusi berekor pendek. Statistik quasi-range membedakan jendela halus dari jendela yang mengandung transisi/tepi; pada area tepi filter beralih ke estimator yang lebih mempertahankan tepi.

Filter I tidak dijalankan dalam program ini. Implementasi parsial tanpa definisi selector, edge statistic, dan kalibrasi ambang yang tervalidasi dapat menghasilkan algoritma yang berbeda dari Restrepo-Bovik. Selain itu, paper 2004 menyatakan Filter I sensitif terhadap penyimpangan dari asumsi noise simetris unimodal dan tidak memasukkannya dalam perbandingan akhir terhadap Taguchi, Jaeckel, dan proposed filter. Karena itu, executable project membatasi perbandingan adaptif pada Filter II, Filter III, dan proposed filter, dilengkapi baseline klasik.

## 8. Proposed Symmetry-Based Adaptive Filter

Metode ini adalah filter adaptif utama yang diusulkan pada Bagian IV paper. Untuk `n=2N+1`, didefinisikan rata-rata pusat:

\[
 A_i=\frac{1}{2i+1}\sum_{j=N-i}^{N+i}x_{(j)},\quad i=0,1,\ldots,N.
\]

`A_0` adalah median. `A_N` adalah mean semua sampel. Rata-rata `A_i` berkorespondensi dengan alpha:

\[
 \alpha_i=\frac{N-i}{n}.
\]

Analisis asimtotik paper menghubungkan turunan fungsi trimmed mean dengan kuantil distribusi. Untuk distribusi simetris terhadap median, kondisi turunannya bernilai nol. Untuk sampel terbatas, paper menggunakan beda hingga:

\[
 D_i=\left|\frac{A_i-A_{i+1}}{1/n}\right|
     =n|A_i-A_{i+1}|.
\]

Kandidat alpha diterima jika:

\[
 D_i\leq T.
\]

Pencarian berawal dari alpha terbesar (estimasi yang mendekati median), kemudian bergerak ke alpha yang lebih kecil. Jika suatu kandidat diterima, rata-rata **kandidat itu sendiri** disimpan. Ketika kondisi pertama kali gagal, pencarian berhenti dan kandidat terakhir yang diterima menjadi output. Kandidat alpha minimal adalah `1/n`; mean dengan alpha nol dipakai pada beda hingga terakhir, tetapi tidak menjadi kandidat output. Jika tidak ada kandidat yang lolos, program menggunakan median sebagai fallback konservatif.

Threshold `T` mengatur toleransi terhadap perubahan rata-rata pusat. Paper menggunakan `T=0.5` pada eksperimennya. Kriteria ini merupakan pendekatan lokal berbasis distribusi sampel, bukan bukti bahwa seluruh noise pada citra simetris.

## 9. Model gangguan (noise)

### 8.1 Gaussian Additive Noise

\[
 g=f+n,\qquad n\sim\mathcal N(0,\sigma^2),\qquad \operatorname{Var}(n)=\sigma^2.
\]

Noise ditambahkan secara independen pada setiap kanal. Nilai kemudian di-*clip* ke `[0,1]`. Clipping menghasilkan saturasi di batas dan mengubah bentuk distribusi yang semula Gaussian.

### 8.2 Salt-and-Pepper Noise

Misalkan `p` adalah total fraksi piksel yang diganti. Dengan probabilitas `p/2`, piksel diganti menjadi 0; dengan probabilitas `p/2`, piksel diganti menjadi 1; dan dengan probabilitas `1-p`, piksel dipertahankan. Untuk error aditif `e=g-f`:

\[
 \mathbb E[e\mid f]=p(1/2-f),
\]

\[
 \operatorname{Var}(e\mid f)=\frac p2\left(f^2+(1-f)^2\right)-p^2(1/2-f)^2.
\]

Program memakai satu mask spasial untuk satu piksel RGB, sehingga semua kanal pada lokasi yang sama menjadi hitam atau putih.

### 8.3 Speckle Noise

\[
 g=f+fn=f(1+n),\qquad n\sim\mathcal N(0,\sigma^2).
\]

Varians noise bersyarat adalah:

\[
 \operatorname{Var}(fn\mid f)=f^2\sigma^2.
\]

Karena bergantung pada intensitas `f`, noise ini bersifat multiplikatif dan heteroskedastik.

### 8.4 Poisson Noise

Dengan parameter skala/peak `P`:

\[
 g=\frac{\operatorname{Poisson}(fP)}{P},\qquad
 \mathbb E[g\mid f]=f,\qquad \operatorname{Var}(g\mid f)=\frac fP.
\]

Nilai P yang lebih rendah menghasilkan noise shot yang lebih kuat secara relatif.

### 8.5 Uniform Additive Noise

\[
 g=f+u,\qquad u\sim\mathcal U(-a,a),
\]

\[
 \mathbb E[u]=0,\qquad \operatorname{Var}(u)=\frac{a^2}{3}.
\]

Distribusinya berbatas dan memiliki ekor lebih pendek daripada Gaussian.

### 8.6 Mixed Gaussian dan Salt-and-Pepper

Program menambahkan Gaussian noise terlebih dahulu, kemudian mengganti fraksi `p` piksel menjadi 0 atau 1. Dengan demikian, sebagian piksel memiliki komponen Gaussian dan sebagian lainnya menjadi impuls ekstrem. Model ini dapat membentuk distribusi multimodal dan menyimpang dari asumsi Gaussian simetris.

Untuk error campuran `e`, dengan probabilitas `1-p` error berasal dari Gaussian ber-mean nol dan varians `sigma^2`, sedangkan dengan probabilitas `p/2` error bernilai `-f` atau `1-f`, maka:

\[
\mu_e=p(1/2-f),\qquad
\mathbb E[e^2]=(1-p)\sigma^2+\frac p2\left(f^2+(1-f)^2\right),
\]

\[
\operatorname{Var}(e\mid f)=\mathbb E[e^2]-\mu_e^2.
\]

Peta varians analitis yang disimpan oleh program adalah varians kondisional sebelum clipping. Clipping dapat mengubah varians aktual di sekitar batas intensitas.

## 10. Metrik evaluasi

### Mean Squared Error

\[
 \mathrm{MSE}=\frac{1}{N_p}\sum_{x,y,c}(f-g_r)^2.
\]

Semakin kecil MSE, semakin kecil error kuadrat rata-rata.

### Mean Absolute Error

\[
 \mathrm{MAE}=\frac{1}{N_p}\sum_{x,y,c}|f-g_r|.
\]

Semakin kecil MAE, semakin kecil error absolut rata-rata.

### Signal-to-Noise Ratio (mengikuti paper, Persamaan 16)

Paper mendefinisikan SNR berdasarkan energi sinyal referensi dan energi error:

\[
 \mathrm{SNR}=10\log_{10}\left(\frac{\sum_{x,y}f(x,y)^2}{\sum_{x,y}(g_r(x,y)-f(x,y))^2}\right)\;\mathrm{dB}.
\]

Pada implementasi citra RGB, penjumlahan energi diperluas atas posisi piksel dan ketiga kanal R, G, B. SNR mengikuti definisi paper dan bukan PSNR. SNR semakin tinggi menunjukkan energi error relatif terhadap energi sinyal semakin kecil.

### Peak Signal-to-Noise Ratio

Untuk rentang data satu:

\[
 \mathrm{PSNR}=10\log_{10}\left(\frac{1}{\mathrm{MSE}}\right)\;\mathrm{dB}.
\]

PSNR semakin tinggi umumnya semakin baik. Untuk citra identik, PSNR bernilai tak hingga.

### Structural Similarity Index

SSIM membandingkan luminansi, kontras, dan struktur secara lokal. Program memakai implementasi RGB dari `scikit-image` dengan `data_range=1`. SSIM yang semakin tinggi umumnya menunjukkan kesamaan struktur yang lebih baik.

### Runtime

Runtime adalah waktu dinding (*wall-clock time*) untuk pemanggilan filter. Nilainya dipengaruhi perangkat keras, versi pustaka, ukuran citra, ukuran jendela, dan ukuran batch. Perbandingan runtime harus menyebutkan lingkungan pengujian.

## 11. Protokol eksperimen

1. Gunakan citra RGB bersih sebagai *ground truth*.
2. Bangkitkan satu citra noisy untuk setiap kondisi dan random seed.
3. Terapkan semua filter pada realisasi noisy yang sama.
4. Ulangi dengan seed berbeda untuk mengukur variasi akibat realisasi noise.
5. Variasikan kekuatan noise dan ukuran jendela secara sistematis.
6. Laporkan metrik per pengulangan, kemudian rata-rata dan standar deviasi.
7. Analisis kualitas dan runtime bersama-sama.
8. Laporkan secara eksplisit mode estimasi varians Taguchi (`estimated` atau `oracle`).

## Referensi utama

R. Öten and R. J. P. de Figueiredo, “Adaptive Alpha-Trimmed Mean Filters Under Deviations From Assumed Noise Model,” *IEEE Transactions on Image Processing*, vol. 13, no. 5, pp. 627–639, May 2004, doi: 10.1109/TIP.2003.821115.

A. Restrepo and A. C. Bovik, “Adaptive Trimmed Mean Filters for Image Restoration,” *IEEE Transactions on Acoustics, Speech, and Signal Processing*, vol. 36, no. 8, pp. 1326–1337, Aug. 1988, doi: 10.1109/29.1660.
