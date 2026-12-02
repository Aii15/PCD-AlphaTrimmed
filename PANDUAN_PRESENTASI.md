# Panduan Demonstrasi dan Wawancara Dosen

Dokumen ini merangkum keputusan desain, asumsi, batasan, dan jawaban konseptual yang perlu dikuasai ketika mempresentasikan program.

## A. Penjelasan singkat proyek

Program membandingkan enam metode restorasi citra RGB: Arithmetic Mean, Median, Fixed Alpha-Trimmed Mean, Taguchi Adaptive Filter, Jaeckel Adaptive Filter, dan Proposed Symmetry-Based Adaptive Alpha-Trimmed Mean Filter. Citra bersih diberi salah satu dari enam model gangguan sintetis: Gaussian, Salt-and-Pepper, Speckle, Poisson, Uniform, atau Mixed Gaussian + Salt-and-Pepper. Semua filter menerima citra terdistorsi yang sama pada setiap pengulangan sehingga perbandingan bersifat berpasangan.

Fokus penelitian adalah mengukur kualitas restorasi dan waktu komputasi, bukan mengasumsikan sejak awal bahwa proposed filter selalu terbaik.

## B. Pertanyaan yang mungkin diajukan dosen

### 1. Apa masalah yang diselesaikan penelitian ini?

Derau dapat menurunkan kualitas visual dan informasi citra. Filter linear seperti mean dapat mereduksi variasi acak, tetapi sensitif terhadap pencilan dan dapat mengaburkan tepi. Median lebih tahan terhadap pencilan, tetapi dapat menghilangkan detail. Alpha-Trimmed Mean mencoba menyeimbangkan keduanya dengan membuang sejumlah sampel ekstrem sebelum menghitung rata-rata. Versi adaptif memilih tingkat trimming berdasarkan karakteristik lokal.

### 2. Apa arti alpha pada Alpha-Trimmed Mean?

Alpha adalah fraksi sampel yang dibuang pada **masing-masing ekor** data yang sudah diurutkan. Jika `n=25` dan `alpha=0.20`, maka `floor(0.20*25)=5` nilai terendah serta 5 nilai tertinggi dibuang. Total yang dibuang adalah 10 dari 25 sampel. Jangan menyebut alpha 0.20 sebagai total 20% yang dibuang; totalnya kira-kira 40% karena trimming dilakukan di dua ekor.

### 3. Mengapa alpha harus kurang dari 0.5?

Jika setengah atau lebih sampel dibuang dari setiap ekor, tidak ada cukup sampel pusat untuk dihitung rata-ratanya. Ketika alpha mendekati 0.5, estimator mendekati median.

### 4. Apa perbedaan Fixed ATMF dan Adaptive ATMF?

Fixed ATMF menggunakan alpha yang sama pada semua jendela. Adaptive ATMF memilih alpha berdasarkan statistik lokal. Karena karakteristik area halus, tepi, tekstur, dan area yang terkena impuls berbeda, satu alpha tetap belum tentu sesuai untuk seluruh citra.

### 5. Apa yang dimaksud Order Statistics?

Order Statistics adalah sampel acak yang telah diurutkan berdasarkan nilainya. Filter median dan Alpha-Trimmed Mean menggunakan posisi sampel yang telah diurutkan, bukan sekadar operasi rata-rata biasa.

### 6. Bagaimana Proposed Adaptive Filter menentukan alpha?

Untuk setiap jendela, sampel diurutkan. Program menghitung rata-rata sampel pusat, mulai dari median. Kemudian program menguji perubahan antara rata-rata pusat untuk alpha kandidat saat ini dan rata-rata pusat yang satu tingkat lebih lebar. Besarnya perubahan dinormalisasi dengan langkah `1/n`, sehingga `D=n*|A_i-A_(i+1)|`. Kandidat diterima bila `D<=T`. Pencarian dimulai dari alpha terbesar dan bergerak ke alpha yang lebih kecil. Rata-rata milik kandidat terakhir yang diterima menjadi output. Nilai `T=0.5` mengikuti pengaturan eksperimen paper acuan.

### 7. Mengapa kondisi simetri digunakan?

Paper menurunkan hubungan antara turunan fungsi trimmed-mean asimtotik dan kuantil distribusi. Untuk distribusi yang simetris terhadap median, hubungan tersebut menghasilkan nilai turunan nol. Implementasi sampel terbatas memakai beda hingga untuk menguji perubahan rata-rata trimmed dari satu alpha diskret ke alpha tetangganya. Ini merupakan kriteria lokal yang diturunkan dari analisis asimtotik, bukan bukti bahwa seluruh distribusi noise pasti simetris.

### 8. Apa perbedaan Taguchi dan Proposed Filter?

Taguchi memakai rasio estimasi varians sinyal lokal terhadap varians noise. Proposed filter memakai perubahan nilai trimmed-mean saat bagian pusat distribusi diperlebar, sebagai pengujian kondisi simetri. Taguchi membutuhkan input varians noise; proposed filter tidak membutuhkan varians noise eksplisit.

### 9. Mengapa Taguchi membutuhkan estimasi varians noise?

Aktivitas lokal dihitung dari varians pengamatan setelah dikoreksi dengan varians noise. Jika estimasi varians noise salah, koefisien aktivitas dan alpha yang dipilih juga dapat salah. Karena itu kualitas estimasi noise merupakan sumber sensitivitas Filter II.

### 10. Bagaimana varians noise diestimasi?

Mode default memakai median dari banyak estimasi skala lokal `1.483*MAD`, kemudian dikuadratkan. MAD adalah median dari nilai absolut penyimpangan terhadap median lokal. Faktor 1.483 membuat estimasi skala konsisten untuk noise Gaussian. Pendekatan median antarjendela mengurangi pengaruh sejumlah jendela yang berisi pencilan, tepi, atau tekstur. Namun, tekstur yang dominan dan noise non-Gaussian dapat membuat estimasi ini bias.

### 11. Apa itu Jaeckel Adaptive Filter?

Jaeckel memilih alpha yang meminimalkan estimasi varians asimtotik dari alpha-trimmed mean. Paper mengestimasi varians ini menggunakan Winsorized Variance. Program mengevaluasi alpha diskret dengan `alpha*n` bilangan bulat di interval default 0.15 sampai 0.45, lalu memilih nilai dengan skor minimum.

### 12. Apa itu Winsorization dan apa bedanya dari trimming?

Trimming membuang sampel ekstrem dari perhitungan rata-rata. Winsorization tidak membuang seluruh sampel ekstrem, tetapi mengganti nilainya dengan batas sampel yang dipertahankan. Estimator varians Jaeckel pada paper menggunakan kontribusi sampel pusat dan kontribusi berbobot dari batas bawah serta batas atas yang dipertahankan.

### 13. Mengapa Filter I tidak ada di program?

Paper 2004 menjelaskan Filter I sebagai skema selector dari Restrepo dan Bovik. Publikasi asalnya adalah Restrepo dan Bovik (1988), yang menggunakan statistik impulsivitas `V` dan statistik quasi-range `Q` untuk membedakan karakteristik ekor noise dan mendeteksi tepi, disertai ambang yang dikalibrasi melalui simulasi Monte Carlo. Filter I tidak dimasukkan ke executable comparison dalam proyek ini karena implementasi yang setia membutuhkan keseluruhan definisi kedua statistik, aturan edge-aware, serta kalibrasi ambang untuk ukuran jendela dan kondisi eksperimen yang dipakai. Program tidak membuat versi parsial lalu mengklaimnya sebagai implementasi asli. Jika dosen mensyaratkan Filter I, jadikan artikel Restrepo dan Bovik (1988) sebagai pekerjaan pengembangan terpisah dan validasi ambangnya sebelum perbandingan.

### 14. Mengapa ada Mean dan Median jika fokusnya Adaptive ATMF?

Keduanya berfungsi sebagai baseline klasik. Fixed ATMF juga menjadi baseline untuk menunjukkan apakah adaptasi alpha memberi keuntungan dibandingkan alpha konstan. Taguchi dan Jaeckel merupakan pembanding adaptif, sedangkan Proposed merupakan metode utama.

### 15. Bagaimana model Gaussian dibangkitkan?

Derau Gaussian ditambahkan ke setiap sampel kanal: `g=f+n`, dengan `n` terdistribusi normal bermean nol dan varians `sigma^2`. Setelah penambahan, nilai dijepit ke rentang `[0,1]` untuk mensimulasikan batas representasi intensitas citra.

### 16. Apa perbedaan Salt-and-Pepper dan Gaussian?

Gaussian bersifat aditif dan menyebarkan perubahan intensitas kecil/menengah ke banyak piksel. Salt-and-Pepper bersifat impulsif: sebagian piksel berubah menjadi nilai minimum 0 atau maksimum 1. Karena merupakan pencilan ekstrem, salt-and-pepper sering lebih sesuai ditangani dengan estimator order-statistic.

### 17. Apa itu Speckle?

Speckle adalah gangguan multiplikatif. Besarnya gangguan bergantung pada intensitas piksel, dengan model `g=f+f*n`. Varians kondisionalnya sebanding dengan `f^2`, sehingga tidak konstan di seluruh citra.

### 18. Apa itu Poisson noise?

Poisson noise memodelkan shot noise atau noise pencacahan. Nilai teramati dibangkitkan dari distribusi Poisson dengan parameter yang sebanding dengan intensitas. Setelah dinormalisasi oleh parameter peak `P`, varians kondisionalnya adalah `f/P`.

### 19. Apa itu Uniform noise?

Uniform noise adalah derau aditif dengan nilai acak dalam interval terbatas `[-a,a]`. Variansnya `a^2/3` dan distribusinya mempunyai batas ekor yang tegas.

### 20. Apa itu Mixed Noise?

Dalam program ini, citra diberi Gaussian noise terlebih dahulu, lalu sebagian piksel diganti dengan nilai 0 atau 1. Model ini menggabungkan komponen kontinu Gaussian dan impuls ekstrem Salt-and-Pepper. Urutan pembangkitan noise tersebut harus disebutkan karena model campuran lain dapat didefinisikan secara berbeda.

### 21. Mengapa citra di-clipping ke [0,1]?

Citra masukan dinormalisasi ke [0,1]. Setelah noise ditambahkan, clipping mengembalikan nilai di luar rentang tersebut ke batas minimum atau maksimum. Ini merepresentasikan saturasi pada representasi intensitas terbatas, tetapi juga mengubah distribusi noise, khususnya di dekat nilai 0 dan 1. Paper acuan membahas efek clipping sebagai salah satu penyimpangan dari asumsi Gaussian simetris.

### 22. Mengapa algoritma diterapkan per kanal RGB?

Algoritma paper dirumuskan untuk data skalar. Implementasi ini menerapkannya secara independen pada kanal R, G, dan B, lalu menggabungkan hasilnya. Pendekatan ini sederhana dan dapat direproduksi, tetapi tidak memanfaatkan korelasi antarkanal dan bukan vector-order-statistic filter. Ini harus ditulis sebagai batasan penelitian.

### 23. Apakah Salt-and-Pepper diterapkan secara independen pada R, G, dan B?

Tidak. Program menggunakan satu mask spasial untuk satu piksel RGB, kemudian mengganti seluruh triplet menjadi hitam atau putih. Sebaliknya, Gaussian, Speckle, dan Uniform dibangkitkan secara independen per kanal. Hal ini adalah definisi operasional noise dalam eksperimen.

### 24. Mengapa memakai beberapa ukuran jendela?

Ukuran jendela menentukan banyaknya sampel lokal. Jendela lebih besar memberikan lebih banyak sampel untuk estimasi statistik, tetapi dapat mencampur dua sisi tepi atau tekstur yang berbeda. Oleh sebab itu 3x3, 5x5, dan 7x7 perlu dibandingkan untuk mengukur trade-off antara peredaman noise dan pelestarian detail.

### 25. Mengapa pengujian diulang dengan random seed berbeda?

Satu citra noisy bergantung pada realisasi acak. Pengulangan dengan seed berbeda mengukur variasi performa akibat realisasi noise. Setiap algoritma tetap menerima noisy image yang sama pada setiap repeat, sehingga perbandingan antarfilter bersifat berpasangan.

### 26. Apa arti MSE, MAE, PSNR, dan SSIM?

- MSE: rata-rata kuadrat error piksel; makin rendah makin baik.
- MAE: rata-rata absolut error; makin rendah makin baik.
- PSNR: rasio kualitas rekonstruksi terhadap error kuadrat, dalam dB; makin tinggi makin baik.
- SSIM: kesamaan luminansi, kontras, dan struktur; umumnya makin tinggi makin baik.

Keempatnya mengukur aspek berbeda. Penilaian perlu menggabungkan metrik, waktu proses, dan inspeksi visual.

### 27. Mengapa runtime perlu diukur?

Dua filter bisa menghasilkan kualitas yang mirip, tetapi kompleksitas dan waktu eksekusinya berbeda. Jaeckel mengevaluasi banyak kandidat alpha di setiap jendela; proposed filter memeriksa kandidat secara bertahap dan dapat berhenti ketika syarat gagal. Runtime mengukur trade-off kualitas dan biaya komputasi pada perangkat yang digunakan.

### 28. Apakah PSNR paling tinggi berarti filter terbaik?

Tidak selalu. PSNR terutama mencerminkan error kuadrat. Filter dengan PSNR tinggi dapat tetap mengaburkan tepi atau mengubah tekstur. SSIM, MAE, citra hasil, dan runtime perlu dipertimbangkan bersama.

### 29. Mengapa eksperimen menggunakan citra asli yang bersih?

MSE, MAE, PSNR, dan SSIM full-reference membutuhkan citra referensi yang dianggap bersih. Citra bersih digunakan untuk menghasilkan noise sintetis yang terkontrol dan sebagai pembanding kualitas restorasi. Jika memakai citra dunia nyata tanpa referensi bersih, evaluasi full-reference tersebut tidak dapat dihitung secara sah.

### 30. Apakah hasil program membuktikan Proposed selalu paling unggul?

Tidak. Hasil hanya berlaku pada citra, noise, intensitas, ukuran jendela, parameter, dan implementasi yang diuji. Penelitian harus mengidentifikasi kondisi ketika metode utama unggul, setara, atau kalah. Kesimpulan universal tidak dibenarkan.

## C. Hal yang wajib disebutkan sebagai batasan

1. **Ekstensi RGB per kanal:** bukan formulasi vektor warna asli dari paper.
2. **Filter I tidak diimplementasikan:** tidak ada klaim implementasi lengkap untuk Restrepo-Bovik; metode itu memerlukan statistik impulsivitas dan edge quasi-range serta kalibrasi ambang.
3. **Taguchi sensitif terhadap varians noise:** MAD adalah estimasi dengan asumsi lokal, bukan varians eksak bagi semua noise.
4. **Oracle variance:** menggunakan informasi model noise sintetis; bukan skenario blind restoration.
5. **Clipping:** variance map analitis adalah sebelum clipping; clipping mengubah distribusi dan varians aktual.
6. **Noise sintetis:** model campuran yang dipakai adalah Gaussian diikuti impuls, bukan semua kemungkinan definisi mixed noise.
7. **Runtime:** bergantung pada spesifikasi komputer, ukuran citra, window, batch, dan lingkungan perangkat lunak.

## D. Alur demonstrasi yang disarankan

1. Tunjukkan citra bersih dan jelaskan rentang intensitas `[0,1]`.
2. Jalankan satu model noise dengan parameter yang jelas.
3. Tampilkan citra noisy dan histogram/visualisasi jika diperlukan.
4. Jalankan seluruh filter pada noisy realization yang sama.
5. Tampilkan comparison montage dan alpha maps.
6. Buka `metrics_raw.csv` dan `metrics_summary.csv`.
7. Jelaskan satu kasus ketika Proposed lebih baik dan satu kasus ketika tidak lebih baik.
8. Tutup dengan trade-off kualitas, runtime, asumsi, dan batasan penelitian.

## Pertanyaan tambahan tentang optimasi dan diagram diagnostik

**Mengapa menggunakan Numba?**

Proposed Filter menjalankan pencarian kandidat alpha secara berulang pada
setiap jendela. Pada citra besar, kernel Numba menjalankan pengambilan
tetangga, sorting, dan kriteria beda hingga di dalam loop JIT paralel, tanpa
membentuk matriks seluruh sliding-window. Benchmark lokal menunjukkan jalur
ini lebih cepat untuk Proposed. Taguchi dan Jaeckel tetap menggunakan NumPy
vektorisasi karena pada ukuran uji yang sama lebih efisien di jalur tersebut.
Mean, Median, dan Fixed ATMF juga tetap menggunakan NumPy.

**Apakah hasil algoritma berubah akibat optimasi?**

Tidak dalam pengujian ini. Kernel JIT dibandingkan langsung dengan referensi
NumPy untuk Taguchi, Jaeckel, dan Proposed; citra dan peta alpha cocok dalam
toleransi absolut `1e-6`. Dalam pemakaian GUI normal, hanya Proposed pada citra
besar yang didispatch ke JIT; Taguchi dan Jaeckel memakai referensi NumPy.
Optimasi mengubah cara komputasi, bukan kriteria matematisnya.

**Mengapa SNR pada diagram diagnostik berbeda dengan PSNR pada tabel citra?**

Kurva diagnostik mengikuti Persamaan (16) paper, yaitu rasio energi citra
referensi terhadap energi error. PSNR menggunakan dynamic range dibagi MSE.
Keduanya dilaporkan terpisah karena definisinya berbeda.

**Mengapa beberapa diagram menggunakan citra grayscale sintetis?**

Fig. 2-7 dalam paper menganalisis daerah konstan dan step edge melalui sampel
intensitas skalar. Karena itu, diagnostik tersebut menggunakan pola skalar agar
setup teoritis paper tidak tercampur dengan strategi RGB channel-wise pada
eksperimen utama. Kinerja akhir penelitian tetap diuji pada citra berwarna.

**Apakah angka pada grafik sama dengan angka paper?**

Tidak. Program menjalankan eksperimen baru dengan kondisi yang dirujuk paper,
kemudian menghitung SNR dari citra hasil eksperimen. Kurva paper hanya menjadi
acuan desain pengujian, bukan data yang disalin.
