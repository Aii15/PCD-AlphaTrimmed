# Panduan GUI — Adaptive ATMF Research Lab

## Menjalankan

Buka terminal pada direktori `adaptive_atmf_project`, aktifkan virtual environment bila digunakan, lalu jalankan:

```bash
streamlit run app.py
```

Streamlit akan membuka aplikasi di browser lokal. Bila browser tidak terbuka otomatis, terminal akan menampilkan alamat lokal yang dapat dibuka secara manual.

## Alur pemakaian

1. **Input citra:** unggah satu atau beberapa citra RGB bersih. Citra ini menjadi ground truth.
2. **Model gangguan:** pilih satu dari enam model. Mode `Satu tingkat` memakai satu intensitas; `Eksperimen bertingkat` menguji daftar intensitas yang dimasukkan.
3. **Algoritma:** pilih satu atau lebih metode. Pilihan awal memuat enam metode untuk pembandingan lengkap.
4. **Parameter:** tentukan ukuran jendela ganjil, alpha Fixed ATMF, threshold Proposed, rentang alpha Jaeckel, dan pengaturan Taguchi.
5. **Pengulangan:** setiap pengulangan menghasilkan realisasi noise independen. Seed dasar dicatat agar eksperimen dapat direproduksi.
6. **Jalankan:** aplikasi menjalankan backend eksperimen yang sama dengan `main.py`.
7. **Evaluasi:** telaah PSNR, SSIM, MSE, MAE, runtime, tabel per pengulangan, citra perbandingan dan peta alpha.
8. **Unduh:** simpan CSV mentah, CSV ringkasan, atau arsip ZIP seluruh eksperimen.

## Interpretasi parameter

- **Gaussian/Speckle sigma:** simpangan baku gangguan. Nilai lebih tinggi berarti gangguan lebih kuat.
- **Salt-and-Pepper density:** proporsi total piksel yang diganti hitam atau putih; bukan proporsi untuk masing-masing jenis impulse.
- **Poisson peak:** skala jumlah cacahan maksimum; peak lebih kecil menghasilkan noise relatif lebih kuat.
- **Uniform amplitude:** batas distribusi seragam `U(-a,a)`.
- **Mixed:** Gaussian aditif diterapkan terlebih dahulu, lalu Salt-and-Pepper mengganti sebagian piksel.
- **Window size:** harus ganjil (3, 5, 7, 9). Jendela lebih besar meningkatkan jumlah sampel lokal tetapi dapat mengaburkan detail.
- **Taguchi variance mode:** `estimated` menggunakan estimator robust dari citra noisy; `oracle` menggunakan peta varians teoritis dari generator sintetis. Hasil oracle harus dilaporkan terpisah karena mengasumsikan informasi noise diketahui.

## Output

Folder `outputs/gui_runs/run_YYYYMMDD_HHMMSS/` berisi citra yang diunggah dan hasil eksperimen. Di dalam folder `results/` terdapat `metrics_raw.csv`, `metrics_summary.csv`, manifest, citra hasil, alpha map, serta montage per kondisi.

## Batasan ilmiah

- Citra input harus citra bersih; GUI membangkitkan noise secara sintetis dan memakai citra bersih sebagai referensi metrik.
- Filter skalar diterapkan independen pada kanal R, G, dan B. Ini adalah ekstensi channel-wise, bukan vector-valued filtering.
- Peringkat rerata semua kondisi pada GUI bersifat deskriptif. Kesimpulan penelitian sebaiknya membandingkan algoritma pada kondisi noise, intensitas, citra, dan ukuran jendela yang sepadan.
- Keberhasilan GUI berjalan bukan pengganti validasi matematis, inspeksi hasil, atau pelaporan asumsi pada artikel.

## Pembaruan GUI: citra noisy, percepatan, dan diagram paper

GUI versi terbaru menampilkan tiga citra berdampingan pada kondisi terpilih:

1. citra asli;
2. citra yang telah terkena noise sesuai konfigurasi;
3. hasil filter yang dipilih.

GUI juga menyediakan histogram luminansi dari citra RGB aktual.

### Percepatan

Jika Numba tersedia, Proposed Filter menggunakan kernel Numba JIT paralel
pada citra yang cukup besar. Backend ini bekerja langsung pada window tiap
piksel dan menghindari alokasi matriks besar berisi seluruh sliding windows.
Taguchi dan Jaeckel tetap memakai backend NumPy vektorisasi karena benchmark
lokal menunjukkan implementasi NumPy lebih cepat pada ukuran citra yang diuji.
Mean, Median, dan Fixed ATMF juga tetap memakai NumPy.

Kompilasi awal Numba dapat memerlukan waktu lebih lama. Aplikasi melakukan
warm-up jika Proposed Filter dipilih dan citra melewati ambang ukuran. Waktu
kompilasi bukan waktu filtering dan sebaiknya tidak dicampurkan dengan runtime
steady-state.

### Diagram diagnostik ala paper

Aktifkan opsi **Buat diagram SNR, histogram, dan permukaan 3-D** pada sidebar.
Jumlah pengulangan default adalah 30 untuk mendekati setup rerata pada paper.
Aplikasi menyimpan dan menampilkan diagram analog Fig. 2 sampai Fig. 7 serta
CSV metrik diagnostiknya.

Diagram tersebut memakai eksperimen skalar grayscale sintetis, karena analisis
konstan-region dan step-edge pada paper dirumuskan untuk sampel skalar.
Eksperimen utama aplikasi tetap bekerja pada citra berwarna RGB secara
channel-wise. Diagram bukan hasil digitasi dari paper, melainkan percobaan baru
menggunakan parameter eksperimen yang dijelaskan di paper.

## Diagram dinamis berdasarkan eksperimen yang dijalankan

Diagram tidak dibuat dari simulasi diagnostik terpisah dengan parameter tetap. Setelah eksperimen utama selesai, GUI membaca `metrics_raw.csv` yang dihasilkan dari pilihan noise, parameter, algoritma, citra, ukuran jendela, dan pengulangan yang benar-benar dijalankan.

GUI secara otomatis membuat dan menampilkan **seluruh metrik yang tersedia secara bersamaan**, tanpa dropdown pemilih diagram:

- SNR (dB), mengikuti definisi energi pada Persamaan (16) paper;
- PSNR (dB), metrik peak signal-to-noise yang berbeda dari SNR paper;
- SSIM;
- MSE;
- MAE;
- runtime (detik).

Untuk satu parameter noise yang bervariasi, setiap metrik ditampilkan sebagai grafik terhadap parameter tersebut dengan satu kurva per algoritma dan error bar standar deviasi. Untuk Mixed Noise dengan sigma dan impulse density yang sama-sama bervariasi, setiap metrik ditampilkan sebagai heatmap sigma × density per algoritma. Bila hanya salah satu parameter yang bervariasi, GUI membuat grafik garis. Bila hanya ada satu kondisi, GUI membuat diagram batang perbandingan antaralgoritma. Jika eksperimen memuat beberapa citra atau ukuran jendela, panel grafik dipisahkan agar hasil yang berbeda tidak digabung secara tidak tepat.

Pada bagian citra, pilih folder kondisi yang ingin diperiksa. GUI membuat permukaan 3-D luminansi aktual, histogram intensitas aktual, dan histogram residual aktual dari `original.png`, `noisy.png`, serta file hasil filter pada folder itu. Pemilihan kondisi ini hanya untuk diagram citra; diagram performa metrik tetap ditampilkan seluruhnya.

Permukaan 3-D di-downsample hanya untuk mempercepat render visual, sedangkan filtering dan metrik dihitung dari resolusi citra eksperimen. Data permukaan dan histogram mewakili pengulangan pertama yang tersimpan; kurva/heatmap metrik merangkum seluruh pengulangan dalam `metrics_raw.csv`. Tidak ada noise tambahan yang dibuat saat diagram ditampilkan.

### Interpretasi histogram residual

- `Noisy − Original`: residual gangguan dari realisasi noise yang benar-benar diproses.
- `Restored − Original`: error restorasi setiap filter terhadap referensi bersih.

Legenda histogram residual ditempatkan di baris tersendiri di atas judul dan area plot, sehingga tidak menutupi batang histogram.

Karena GUI meminta citra bersih sebagai referensi dan membangkitkan noise sintetis, semua residual dapat dihitung langsung. Untuk input citra yang sudah rusak dan tidak memiliki referensi bersih, evaluasi full-reference ini tidak dapat dilakukan secara sah.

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

## Penjelasan parameter dalam tampilan lipat

Keterangan untuk model gangguan dan parameter filter disajikan dalam komponen
expander/dropdown agar sidebar tetap ringkas. Buka bagian **Penjelasan: ...**
untuk melihat karakteristik noise atau fungsi parameter. Parameter yang khusus
untuk algoritma tertentu hanya ditampilkan ketika algoritma tersebut dipilih:

- Alpha Fixed ATMF hanya tampil jika Fixed Alpha-Trimmed Mean dipilih.
- Threshold T hanya tampil jika Proposed Adaptive ATMF dipilih.
- Rentang alpha hanya tampil jika Jaeckel dipilih.
- Mode varians dan jumlah sampel MAD hanya tampil jika Taguchi dipilih.

Label sumbu pada diagram dibuat ringkas (misalnya SNR (dB; Pers. 16)), sedangkan
penjelasan lengkap metrik ditampilkan pada judul bagian di GUI. Pemisahan ini
mencegah judul gambar dan label sumbu saling bertumpuk.
