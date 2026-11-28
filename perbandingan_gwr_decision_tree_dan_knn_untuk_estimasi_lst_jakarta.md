# Perbandingan GWR, Decision Tree, dan KNN untuk Estimasi Suhu Permukaan Siang Hari Berdasarkan Tutupan Pohon dan Area Terbangun di Wilayah Perkotaan Fungsional Jakarta

## Latar Belakang dan Tujuan

Tutupan pohon dan area terbangun berkaitan dengan perbedaan suhu permukaan di dalam kota. Pohon dapat mendinginkan permukaan melalui naungan dan evapotranspirasi. Permukaan terbangun seperti atap dan perkerasan dapat menyerap dan menyimpan panas. Hubungan tersebut dapat berbeda antar bagian kota seiring perubahan komposisi tutupan lahan dan karakter lingkungan (Rogan dkk., 2013 — *Studi heterogenitas lanskap perkotaan*).

**Pertanyaan Penelitian:**
1. Seberapa akurat GWR, Decision Tree, dan KNN mengestimasi suhu permukaan siang hari pada grid Jakarta yang ditahan dari pelatihan?
2. Apakah hubungan kedua prediktor dengan suhu permukaan bervariasi menurut lokasi?

Pertanyaan pertama dijawab dengan MAE dan RMSE. Pertanyaan kedua dijawab dengan uji variasi spasial koefisien GWR untuk menilai kandidat variabel lokal atau global.

---

## Dataset dan Variabel

Data berasal dari arsip McDonald dkk. di folder `Dataset`. Unit analisisnya adalah satu sel grid sekitar $1\text{ km}$ dalam wilayah perkotaan fungsional Jakarta ($\text{eFUA\_ID} = 4894$). Dari $1.433$ sel dengan koordinat unik, $11$ sel memiliki LST siang kosong sehingga tersedia $1.422$ sel lengkap (Dataset Dryad McDonald dkk., 2026).

| Variabel | Definisi dan Sumber | Dasar Pemilihan |
| :--- | :--- | :--- |
| **$Y$ (Suhu permukaan siang hari)** | `LST_day_summer` dari `LST_km.csv`, dengan rentang $22,26\text{--}41,59^\circ\text{C}$. | LST mengukur kondisi termal permukaan yang berkaitan dengan tutupan lahan. Target kontinu ini cocok untuk regresi serta evaluasi MAE/RMSE (Rogan dkk., 2013). |
| **$X_1$ (Tutupan pohon)** | $100 \times \text{ESATree} / \text{Area}$. Luas pohon dari `LC_km.csv` dan luas sel dari `Area_km.csv`. Kelas mangrove terpisah. | Studi Landsat menemukan kenaikan LST setelah kehilangan tutupan pohon. Hubungan pendinginan juga dapat berbeda menurut tingkat pembangunan. Arah hipotesis negatif (Rogan dkk., 2013 — *Studi heterogenitas lanskap*). |
| **$X_2$ (Area terbangun)** | $100 \times \text{ESABuilt} / \text{Area}$, dari `LC_km.csv` dan `Area_km.csv`. Definisi mengikuti kelas *built-up* ESA WorldCover. | Permukaan kedap yang terekspos dan tingkat pembangunan yang lebih tinggi berkaitan dengan LST yang lebih tinggi. Arah hipotesis positif (Rogan dkk., 2013 — *Studi heterogenitas lanskap*; Definisi ESA WorldCover). |
| **Lokasi (Pusat sel grid)** | `Latitude` dan `Longitude` dari `EVI_km_global.csv`. Proyeksikan koordinat ke sistem berbasis meter. | Untuk pembobotan GWR dan pembentukan blok evaluasi. |

Korelasi sederhana LST dengan pohon sekitar $-0,15$ dan dengan area terbangun sekitar $+0,69$. Kontribusi pohon setelah area terbangun diperhitungkan masih perlu diuji. Dalam pemeriksaan $50$ tetangga terdekat, $85$ sel memiliki korelasi lokal antarkedua $X$ dengan nilai absolut minimal $0,80$. Peta koefisien perlu dibaca bersama diagnostik kolinearitas lokal. Hasil ditafsirkan sebagai asosiasi pada data observasional.

---

## Model yang Digunakan

| Model | Cara Kerja dan Dasar Pemilihan |
| :--- | :--- |
| **Geographically Weighted Regression (GWR)** | Memasang regresi lokal dengan bobot lebih besar untuk grid latih yang lebih dekat secara geografis. Koefisien kedua $X$ dapat berubah menurut lokasi. Gunakan kernel *adaptive bisquare* sebagai rancangan awal dan pilih *bandwidth* dari data latih (Brunsdon dkk., 1996). |
| **Decision Tree Regressor** | Membagi data berdasarkan ambang kedua $X$ dan memprediksi rata-rata LST pada daun yang sesuai. Pembanding nonspasial ini dapat menangkap ambang, interaksi, dan pola nonlinier. Pilih kedalaman pohon dan ukuran daun dari data latih. |
| **KNN Regressor** | Memprediksi LST dari rata-rata grid latih yang paling mirip berdasarkan kedua $X$. Tetangga ditentukan oleh jarak di ruang fitur. Pasang standardisasi dan pilih nilai $k$ hanya dari data latih. |

---

## Alur Pengerjaan

$$\text{Persiapan data} \rightarrow \text{Eksplorasi} \rightarrow \text{Bentuk blok spasial} \rightarrow \text{Latih tiga model} \rightarrow \text{Bandingkan MAE/RMSE} \rightarrow \text{Uji koefisien lokal/global}$$

1. **Siapkan tabel analisis.** Ambil $\text{eFUA\_ID} = 4894$. Gabungkan tabel LST, tutupan lahan, dan luas sel melalui `system:index`, lalu kaitkan koordinat menggunakan urutan baris yang sudah diverifikasi untuk arsip ini. Hitung persentase kedua $X$, keluarkan $11$ sel dengan LST siang kosong, dan periksa lima sel dengan kedua $X$ bernilai nol.
2. **Eksplorasi data.** Petakan $Y$, $X_1$, serta $X_2$. Periksa rentang, sebaran, korelasi, dan variasi $X$ di lingkungan lokal. Catat aturan pembersihan agar analisis bisa diulang.
3. **Buat evaluasi spasial.** Tahan blok geografis yang sama untuk setiap model pada tiap putaran. Pilih *bandwidth* GWR, parameter pohon, dan $k$ KNN di dalam data latih. Standardisasi KNN juga dipasang di dalam data latih. Decision Tree dan KNN hanya menerima kedua $X$ sebagai fitur (Roberts dkk., 2017).
4. **Bandingkan kinerja.** Prediksi suhu di blok uji dan laporkan MAE/RMSE dalam $^\circ\text{C}$ per blok serta ringkasan seluruh blok. MAE menunjukkan rata-rata besar kesalahan dan RMSE lebih peka terhadap kesalahan besar. Laporkan apakah keunggulan suatu model konsisten antarblok.
5. **Tentukan kandidat lokal atau global.** Setelah evaluasi prediksi, pasang GWR pada seluruh data untuk analisis koefisien. Buat peta koefisien, uji variasi spasial Monte Carlo, dan cek kolinearitas lokal. Jika variasi terdeteksi dan koefisien stabil, $X$ mendukung perlakuan lokal. Jika bukti variasinya belum cukup, perlakuan global dapat dipertimbangkan dalam lingkup studi. Analisis ini dapat dilaporkan tanpa membangun *mixed* GWR (Dokumentasi `mgwr`).

**Luaran proyek** berupa tabel MAE/RMSE ketiga model, peta koefisien kedua $X$, serta kesimpulan lokal/global berdasarkan hasil uji. Pemenang model dan status masing-masing $X$ ditentukan setelah eksperimen.

---

## Uji Korelasi Data

Berdasarkan eksplorasi hubungan fitur dengan suhu permukaan siang hari di Jakarta ($1.422$ grid), diperoleh hasil uji korelasi sebagai berikut:

| Fitur | $N$ | Pearson $r$ | Spearman $\rho$ | $p$ Pearson (nominal) |
| :--- | :---: | :---: | :---: | :---: |
| Persentase area terbangun | $1.422$ | $0,687794$ | $0,525433$ | $8,66773 \times 10^{-200}$ |
| NDVI | $1.422$ | $-0,528801$ | $-0,393558$ | $2,92501 \times 10^{-103}$ |
| Jumlah penduduk per grid | $1.422$ | $0,413233$ | $0,413366$ | $9,34301 \times 10^{-60}$ |
| Persentase lahan tanaman budidaya | $1.422$ | $-0,410736$ | $-0,403608$ | $5,4616 \times 10^{-59}$ |
| Persentase tutupan pohon | $1.422$ | $-0,15146$ | $-0,0367842$ | $9,4901 \times 10^{-9}$ |

### Ringkasan Temuan Korelasi
* **Area terbangun ($r = +0,69$):** Grid yang lebih banyak terbangun cenderung lebih panas.
* **NDVI ($r = -0,53$):** Grid yang lebih hijau cenderung lebih sejuk.
* **Jumlah penduduk ($r = +0,41$):** Grid dengan lebih banyak penduduk cenderung lebih panas.
* **Lahan tanaman budidaya ($r = -0,41$):** Grid dengan lebih banyak lahan budidaya cenderung lebih sejuk.
* **Tutupan pohon ($r = -0,15$):** Grid dengan lebih banyak pohon cenderung sedikit lebih sejuk, tetapi hubungannya paling lemah.