# Pengetahuan proyek estimasi suhu permukaan Jakarta

Diperbarui 29 November 2026. Dokumen ini merangkum konteks percakapan, hasil yang telah dihitung, keputusan sementara, dan rencana eksperimen kelompok. Angka korelasi dicocokkan dengan file hasil lokal saat dokumen ini dibuat.

## Ketentuan tugas dan arah proyek

- Tugas mata kuliah Machine Learning berupa proyek kelompok.
- Model utama GWR dibandingkan dengan model nonspasial Decision Tree dan/atau KNN. Rancangan kelompok menggunakan keduanya.
- Target boleh kontinu atau klasifikasi. Proyek ini memilih regresi dengan target suhu permukaan siang hari dalam °C.
- Pembanding utama berupa MAE dan RMSE pada observasi uji yang sama.
- Pemilihan X harus memiliki dasar artikel substantif yang menghubungkan X dengan Y.
- Kelompok diminta menganalisis variabel lokal dan global. Menurut klarifikasi dalam HANDOVER.md, membangun mixed GWR tidak wajib.
- Topik harga rumah telah ditolak. Proyek awal pendapatan per kapita Chicago beralih ke arah suhu permukaan Jakarta.

## Judul dan status pemilihan variabel

Judul awal yang dibahas dan dimasukkan ke Google Docs adalah **Perbandingan GWR, Decision Tree, dan KNN untuk Estimasi Suhu Permukaan Siang Hari Berdasarkan Tutupan Pohon dan Area Terbangun di Wilayah Perkotaan Fungsional Jakarta**.

Setelah eksplorasi, NDVI dipertimbangkan sebagai pengganti tutupan pohon. Judul calon yang sesuai dengan perubahan itu adalah **Perbandingan GWR, Decision Tree, dan KNN untuk Estimasi Suhu Permukaan Siang Hari Berdasarkan NDVI dan Area Terbangun di Wilayah Perkotaan Fungsional Jakarta**.

Pergantian X₁ belum dibuktikan meningkatkan akurasi model. NDVI sudah ditambahkan ke analisis korelasi. Pemilihan akhir perlu mempertimbangkan hasil evaluasi prediksi dan kestabilan koefisien GWR. Kepadatan penduduk baru dibahas sebagai kemungkinan variabel tambahan.

## Pertanyaan penelitian

1. Seberapa akurat GWR, Decision Tree, dan KNN mengestimasi suhu pada grid yang ditahan dari pelatihan?
2. Apakah hubungan setiap prediktor dengan suhu bervariasi menurut lokasi?
3. Jika kelompok membandingkan alternatif X₁, apakah NDVI bersama area terbangun memberi MAE/RMSE lebih rendah daripada tutupan pohon bersama area terbangun?

Tugas prediksinya bersifat spasial pada data historis yang tersedia. Klaim peramalan suhu masa depan memerlukan rancangan temporal tambahan.

## Dataset dan unit observasi

Sumber arsip adalah penelitian McDonald dan kolega, tersedia di [Dryad](https://doi.org/10.5061/dryad.905qfttz0). Arsip lokal berada di `Dataset/doi_10_5061_dryad_905qfttz0__v20260330` di folder induk proyek.

Satu baris mewakili satu sel grid sekitar 1 km di wilayah perkotaan fungsional Jakarta, dengan `Cntry_ISO = IDN` dan `eFUA_ID = 4894`. Cakupan mengikuti batas wilayah fungsional dataset. Jangan mengasumsikan batasnya sama dengan batas administratif DKI Jakarta tanpa pemeriksaan spasial.

| Pemeriksaan lokal | Hasil |
|---|---:|
| Grid Jakarta awal | 1.433 |
| Grid dengan LST siang kosong | 11 |
| Grid lengkap untuk analisis sekarang | 1.422 |
| NDVI kosong pada grid yang memiliki LST | 0 |
| Rentang LST pada grid lengkap | 22,26–41,59 °C |

Koordinat grid awal telah diperiksa unik. Persentase pohon dan area terbangun pada grid lengkap berada dalam rentang 0–100 dan jumlah keduanya tidak melebihi 100. Lima grid memiliki nilai nol untuk kedua persentase dan tetap masuk analisis korelasi. Komposisi kelas lain pada grid tersebut perlu dilihat saat menentukan kriteria wilayah analisis final.

### File yang dibutuhkan

| File | Kolom utama | Pemakaian |
|---|---|---|
| `LST_km.csv` | `LST_day_summer` | Target suhu permukaan siang, °C |
| `LC_km.csv` | `ESATree`, `ESABuilt` | Luas kelas pohon dan area terbangun |
| `Area_km.csv` | `Area` | Pembagi untuk menghitung persentase luas |
| `EVI_km_global.csv` | `OID_`, `Longitude`, `Latitude` | Koordinat pusat grid dan konteks wilayah |
| `NDVI_km.csv` | `NDVI` | Kandidat X₁ berupa indeks vegetasi |
| `Pop_km.csv` | Populasi per grid menurut dokumentasi sumber | Potensi perhitungan kepadatan penduduk, belum diintegrasikan |

Tabel LC, LST, Area, dan NDVI menggunakan `system:index` untuk ID grid. Tabel koordinat dihubungkan melalui posisi baris ekspor yang sesuai dengan `OID_`, mengikuti pendekatan skrip R penulis. Skrip lokal memeriksa kesesuaian posisi Jakarta, ID grid, `fid`, serta keunikan koordinat. Metode penyelarasan ini perlu divalidasi ulang bila versi atau urutan arsip berubah. Menggabungkan berdasarkan nama Jakarta saja akan menggandakan baris.

Kode GEE yang pernah diperiksa menggunakan ringkasan LST summer tahun 2015–2019 dan WorldCover v100. Tahun tiap produk serta definisi musim perlu dikonfirmasi kembali dari skrip ekstraksi yang tepat sebelum penulisan metode final. Tahun rilis arsip 2026 tidak otomatis menjadi tahun pengamatan semua variabel.

## Definisi variabel

| Variabel | Perhitungan | Arti |
|---|---|---|
| Y | `LST_day_summer` | Suhu permukaan siang dalam °C |
| X₁ awal | `100 × ESATree / Area` | Persentase luas kelas pohon |
| X₁ calon | `NDVI` | Indeks kehijauan vegetasi tanpa satuan |
| X₂ | `100 × ESABuilt / Area` | Persentase luas kelas area terbangun |
| Lokasi | Longitude dan latitude, diproyeksikan bila memakai jarak meter | Pembobot geografis GWR dan blok evaluasi |

Tutupan pohon menghitung proporsi luas kelas pohon. Rumput dan tanaman pertanian dapat memberi sinyal vegetasi pada NDVI walaupun berada di luar kelas pohon. Kelas mangrove dalam data ESA juga terpisah dari `ESATree` yang digunakan saat ini.

NDVI dihitung dari pantulan inframerah dekat dan merah melalui `(NIR − Red) / (NIR + Red)`. Untuk pantulan nonnegatif dan penyebut positif, rentangnya −1 hingga +1. Nilai NDVI 0,4 adalah nilai indeks. Konversi nilai tersebut menjadi persen luas vegetasi memerlukan metode tersendiri.

Istilah area terbangun mengikuti kelas ESA WorldCover. Penggunaan variabel ini sebagai representasi karakter permukaan perkotaan perlu menjelaskan perbedaan definisi dengan luas semua permukaan kedap air. LST menggambarkan temperatur permukaan, sedangkan suhu udara merupakan pengukuran berbeda.

### Kepadatan penduduk

Dokumentasi Dryad menyebut `Pop_km.csv` sebagai populasi per grid. Rumus yang dibahas adalah `populasi / (Area / 1.000.000)` untuk memperoleh orang per km² daratan, jika definisi `Area` dan agregasi populasi sudah dipastikan cocok. Nama kolom, tahun produk, kelengkapan Jakarta, dan keselarasan grid masih perlu diverifikasi langsung. Populasi belum ditambahkan ke skrip korelasi atau workbook.

## Korelasi yang sudah dijalankan

Metodenya **Pearson Product-Moment Correlation** untuk mengukur hubungan linear secara deskriptif. Semua pasangan menggunakan 1.422 grid yang sama.

| Pasangan | Pearson r |
|---|---:|
| Pohon–LST | −0,151460 |
| Area terbangun–LST | +0,687794 |
| NDVI–LST | −0,528801 |
| Pohon–area terbangun | −0,376422 |
| NDVI–area terbangun | −0,688492 |
| Pohon–NDVI | +0,513709 |

NDVI menunjukkan hubungan linear marginal dengan LST yang lebih kuat daripada persentase kelas pohon pada data ini. Korelasi marginal belum mengukur kontribusi setelah prediktor lain diperhitungkan. Kesimpulan keunggulan prediksi memerlukan evaluasi MAE/RMSE. Hubungan antarkedua prediktor NDVI dan area terbangun juga perlu dibaca bersama diagnostik kolinearitas lokal.

Skrip menghasilkan koefisien dan scatter plot. Uji signifikansi dengan p-value belum dijalankan. Ketergantungan spasial antargrid dapat membuat p-value Pearson standar terlalu optimistis. Analisis kausal juga memerlukan rancangan dan kontrol tambahan.

Tiga konsep memiliki pertanyaan tersendiri. Korelasi X–Y mengukur hubungan antarvariabel. Autokorelasi spasial, misalnya dengan Moran’s I, memeriksa kemiripan nilai antar lokasi bertetangga. Uji variasi koefisien GWR memeriksa apakah hubungan X–Y berubah secara geografis.

## Model dan keluaran

| Model | Cara bekerja | Keluaran |
|---|---|---|
| GWR | Regresi lokal berbobot jarak geografis dengan X yang dipilih | Prediksi °C per grid uji, koefisien lokal dan diagnostik |
| Decision Tree Regressor | Membentuk aturan berdasarkan nilai X dan memprediksi rata-rata pada daun | Prediksi °C per grid uji |
| KNN Regressor | Merata-ratakan Y dari tetangga terdekat di ruang fitur X | Prediksi °C per grid uji |

Dalam rancangan perbandingan, DT dan KNN menerima X yang sama dengan GWR. Koordinat digunakan untuk pembobot geografis GWR dan pembagian evaluasi. Tetangga KNN ditentukan oleh kemiripan fitur. Standardisasi KNN dipasang dari data latih.

### MAE, MSE, dan RMSE

- MAE adalah rata-rata nilai absolut selisih prediksi dengan suhu aktual, dalam °C.
- MSE adalah rata-rata kuadrat selisih, dalam °C².
- RMSE adalah akar MSE, dalam °C, dengan kepekaan lebih besar terhadap kesalahan besar dibanding MAE.

Contoh kesalahan absolut 1 °C dan 3 °C menghasilkan MAE 2 °C, MSE 5 °C², dan RMSE sekitar 2,24 °C. Metrik utama proyek adalah MAE dan RMSE. Pemenang perbandingan ditentukan oleh skor uji. Model nonspasial bisa memperoleh skor terbaik dan tetap memenuhi tujuan tugas.

### Lokal dan global

Status lokal/global berkaitan dengan variasi koefisien hubungan X–Y antar lokasi. Proporsi pohon yang berbeda di setiap grid tetap dapat dimodelkan menggunakan satu koefisien global. Variabel menjadi kandidat lokal bila uji variasi spasial koefisien mendukungnya dan estimasinya cukup stabil. Bukti variasi yang belum cukup dapat mendukung pertimbangan koefisien global dalam cakupan studi.

Rencana analisis menggunakan uji Monte Carlo per permukaan koefisien, peta koefisien, dan pemeriksaan kolinearitas lokal. Keduanya bisa sama-sama lokal atau sama-sama belum memperlihatkan variasi yang terdeteksi. MAE/RMSE menilai prediksi, sedangkan uji koefisien menilai heterogenitas hubungan.

## Referensi substantif yang dibahas

### Pohon dan karakter area terbangun

1. **Rogan dkk. (2013)**, *The impact of tree cover loss on land surface temperature: A case study of central Massachusetts using Landsat Thematic Mapper thermal data*. Studi Worcester membahas kehilangan pohon dan permukaan kedap yang terekspos setelah penebangan. Mendukung arah hipotesis hubungan tutupan lahan dengan LST. Ukuran perubahan dalam studi tersebut berbeda dari persentase kelas tutupan lahan pada satu grid Jakarta. [Repositori Clark University](https://commons.clarku.edu/faculty_idce/463/)
2. **Jung, Dyson, dan Alberti (2021)**, *Urban Landscape Heterogeneity Influences the Relationship between Tree Canopy and Land Surface Temperature*. Studi grid 30 m di Seattle dan Baltimore menemukan hubungan pohon–LST berbeda menurut karakter pembangunan dan tutupan kanopi. Memberi motivasi menguji heterogenitas, sementara status lokal/global Jakarta tetap memerlukan uji tersendiri. [DOI](https://doi.org/10.1016/j.ufug.2020.126930)

### NDVI dan LST

3. **Artikel Jurnal Penginderaan Jauh Indonesia (2019)** tentang hubungan tutupan lahan dan suhu di kota-kota Indonesia. Hasil yang dibaca melaporkan Pearson NDVI–LST Jakarta −0,49, Bandung −0,51, dan Surabaya −0,49. PDF mengandung ketidakkonsistenan penyebutan jumlah kota pada judul Inggris dan isi. Verifikasi judul bibliografis dan penulis sebelum dimasukkan ke daftar pustaka final. [PDF penerbit](https://journal.its.ac.id/index.php/jpji/article/download/258/96)
4. **Hasanudin dkk. (2025)**, *Analisis Hubungan Sebaran Ruang Terbuka Hijau dan Kepadatan Bangunan Terhadap Intensitas Suhu Permukaan Tanah di Jakarta Timur Tahun 2022*. Memakai NDVI, NDBI, dan LST. Nilai R² 0,556 yang dibahas merupakan hasil model gabungan. NDBI mengukur indeks spektral, sementara X₂ proyek saat ini berupa persentase ESABuilt. [Halaman jurnal](https://ejournal2.undip.ac.id/index.php/jwl/article/view/20144/0)
5. **Weng, Lu, dan Schubring (2004)**, *Estimation of land surface temperature–vegetation abundance relationship for urban heat island studies*. Studi Indianapolis menemukan hubungan negatif NDVI–LST dan membahas perubahan kekuatan hubungan menurut resolusi. Fraksi vegetasi hasil unmixing dalam artikel tersebut merupakan ukuran berbeda dari persentase kelas pohon proyek. [DOI](https://doi.org/10.1016/j.rse.2003.11.005)

### Metode dan sumber data

- **Brunsdon, Fotheringham, dan Charlton (1996)** untuk landasan GWR dan nonstasioneritas spasial. [DOI](https://doi.org/10.1111/j.1538-4632.1996.tb00936.x)
- **Roberts dkk. (2017)** untuk evaluasi data berstruktur spasial. [DOI](https://doi.org/10.1111/ecog.02881)
- **McDonald dkk. (2026)** untuk konteks asal arsip. Fokus utama penelitian sumber mencakup suhu udara, sedangkan target proyek dipilih dari kolom LST arsip. [Artikel](https://www.nature.com/articles/s41467-026-71825-x) dan [data](https://doi.org/10.5061/dryad.905qfttz0).

Ringkasan referensi di sini berasal dari penelusuran dalam percakapan. Kedalaman akses berbeda antarartikel. Teks lengkap semua artikel belum ditelaah secara menyeluruh, dan referensi tidak ditelusuri ulang saat markdown ini dibuat.

## File proyek dan cara menjalankan

File berikut berada di folder `jakarta-suhu-permukaan`.

| File | Isi |
|---|---|
| `uji_korelasi.py` | Membaca lima CSV mentah, memvalidasi penyelarasan, dan menghitung Pearson |
| `README.md` | Panduan penggunaan skrip |
| `hasil/grid_jakarta.csv` | ID grid, koordinat, persentase pohon, persentase terbangun, suhu, dan NDVI |
| `hasil/matriks_pearson.csv` | Matriks korelasi empat variabel |
| `hasil/scatter_plot.svg` | Lima grafik pasangan variabel |
| `dataset_jakarta.xlsx` | Workbook dengan Ringkasan, Grafik, Data Analisis, Data Mentah, dan Kamus Variabel |

Jalankan dari folder induk `Project` dengan Python 3.10 atau lebih baru.

```powershell
python .\jakarta-suhu-permukaan\uji_korelasi.py
```

Skrip menggunakan pustaka bawaan Python dan memperbarui keluaran CSV/SVG di folder `hasil`. Workbook Excel merupakan hasil ekspor terpisah. Menjalankan skrip Python belum memperbarui file Excel secara otomatis.

Google Doc yang pernah diisi dengan penjelasan versi tutupan pohon berada di [Preparation](https://docs.google.com/document/d/1gIwNxfGpTaKPEMki356-HYRjtIvLbckugqWrvP--t7Y/edit). Isinya belum dikonfirmasi mengikuti pembahasan NDVI terbaru.

## Flow implementasi berikutnya

1. Pastikan periode pengamatan, satuan, batas wilayah, dan kriteria grid final dari dokumentasi serta skrip sumber.
2. Tentukan susunan X. Jika membandingkan NDVI dengan pohon, tetapkan alternatif dan prosedur pemilihannya sebelum memakai hasil uji akhir.
3. Eksplorasi distribusi, scatter plot, peta, hubungan antar-X, dan kelengkapan data.
4. Bentuk blok geografis uji yang sama untuk semua model. Proyeksikan koordinat bila memakai jarak dalam meter.
5. Pilih bandwidth GWR, parameter DT, dan k KNN menggunakan validasi dalam data latih. Fit seluruh preprocessing dalam data latih.
6. Prediksi pada blok uji yang ditahan dan laporkan MAE/RMSE tiap blok serta ringkasannya. Data uji akhir tidak dipakai untuk memilih fitur atau parameter.
7. Setelah evaluasi prediksi, pasang GWR pada seluruh data analisis untuk eksplorasi koefisien, uji variasi spasial, dan diagnostik kolinearitas lokal.
8. Sajikan tabel hasil tiga model, peta koefisien, serta kesimpulan lokal/global berdasarkan uji.

## Status saat dokumen dibuat

Penggabungan data, korelasi deskriptif, grafik, dan Excel sudah tersedia. Pelatihan serta evaluasi GWR/DT/KNN Jakarta, analisis lokal/global, dan integrasi populasi masih menjadi pekerjaan berikutnya. Hasil model Chicago lama tidak dapat dipakai sebagai hasil untuk proyek Jakarta.


## Variabel yang akan dipakai
variabel yang akan dipakai untuk projek adalah tutupan pohon  dan kepadatan bangunan dan penduduk  karena pada wilayah yang diteliti yaitu jakarta kurang cocok untuk variabel vegetasi karena jakarta area perkotaan