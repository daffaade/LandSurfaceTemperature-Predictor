# Knowledge Base Laporan Proyek: Estimasi Suhu Permukaan Siang Hari (LST) di Wilayah Perkotaan Jakarta

**Terakhir diperbarui:** 30 November 2026  
**Fokus dokumen:** Rujukan utama (bank fakta, alasan metodologis, rumus, dan statistik terverifikasi) untuk penulisan laporan akhir dan presentasi proyek mata kuliah *Machine Learning*.

---

## 1. Identitas Proyek & Rumusan Masalah

### Usulan Judul Final
> **Perbandingan Geographically Weighted Regression (GWR), Decision Tree, dan K-Nearest Neighbors (KNN) untuk Estimasi Suhu Permukaan Siang Hari Berdasarkan Tutupan Pohon, Area Terbangun, dan Jumlah Penduduk di Wilayah Perkotaan Fungsional Jakarta**

### Latar Belakang Singkat
Fenomena *Urban Heat Island* (UHI) di kawasan metropolitan dipengaruhi oleh perubahan penutup lahan fisik serta intensitas aktivitas manusia. Kanopi pohon berperan menurunkan suhu permukaan melalui naungan dan evapotranspirasi, sedangkan permukaan terbangun (atap, beton, aspal) menyerap serta menyimpan radiasi panas matahari. Di sisi lain, konsentrasi penduduk merepresentasikan intensitas aktivitas perkotaan dan pelepasan panas antropogenik (*anthropogenic heat*). Karena struktur ruang Jakarta–Jabodetabek sangat heterogen dari pesisir utara hingga perbukitan selatan, kekuatan hubungan ketiga faktor tersebut terhadap suhu permukaan berpotensi bervariasi secara spasial.

### Pertanyaan Penelitian
1. **Akurasi Prediksi Model:** Seberapa akurat model spasial **GWR** dibandingkan model nonspasial **Decision Tree Regressor** dan **KNN Regressor** dalam mengestimasi suhu permukaan siang hari (`LST_day_summer`) pada blok geografis uji yang ditahan (*spatial cross-validation*), diukur menggunakan **MAE** dan **RMSE** ($^\circ\text{C}$)?
2. **Heterogenitas Spasial (Lokal vs. Global):** Apakah pengaruh tutupan pohon ($X_1$), area terbangun ($X_2$), dan jumlah penduduk ($X_3$) terhadap suhu permukaan bersifat **lokal** (bervariasi signifikan antarwilayah) atau **global** (konstan di seluruh area studi) berdasarkan uji variasi spasial Monte Carlo dan diagnostik kolinearitas lokal GWR?

---

## 2. Sumber Data & Alasan Pemilihan Wilayah Studi (`eFUA_ID = 4897`)

### Sumber Dataset
Data berasal dari repositori ilmiah global **McDonald dkk. (2026)** (*Nature Communications*, Data Dryad DOI: `10.5061/dryad.905qfttz0`). Unit observasi berupa sel grid berukuran sekitar **$1\text{ km} \times 1\text{ km}$** (luas daratan rata-rata $985.477,7\text{ m}^2 \approx 0,985\text{ km}^2$) yang diekstraksi melalui Google Earth Engine (GEE) menggunakan batas *Functional Urban Area* (GHS-FUA, Joint Research Centre).

### Justifikasi Pemilihan `eFUA_ID = 4897` (Temuan Penting Tahap *Data Audit*)
Saat memfilter kata `"Jakarta"` pada kolom `eFUA_name` di dataset global mentah (`~3,19 GB`), ditemukan **5 `eFUA_ID` berbeda** yang sama-sama berlabel `"Jakarta"` dengan total `10.412` baris:

| `eFUA_ID` | Jumlah Sel | Sel LST Kosong | Rentang Bujur (`Longitude`) | Rentang Lintang (`Latitude`) | Interpretasi Geografis Aktual |
| :--- | :---: | :---: | :---: | :---: | :--- |
| `4894` | 1.433 | 11 | $106,08^\circ\text{–}106,59^\circ\text{BT}$ | $-6,46^\circ\text{ s.d. }-6,02^\circ\text{LS}$ | Koridor barat (Serang–Banten–Tangerang Barat) |
| **`4897`** | **5.604** | **220** | **$106,37^\circ\text{–}107,25^\circ\text{BT}$** | **$-6,82^\circ\text{ s.d. }-6,00^\circ\text{LS}$** | **Inti DKI Jakarta & Metropolitan Jabodetabek (Dipilih)** |
| `4898` | 747 | 0 | $106,68^\circ\text{–}107,06^\circ\text{BT}$ | $-7,03^\circ\text{ s.d. }-6,79^\circ\text{LS}$ | Koridor selatan (Sukabumi) |
| `4899` | 706 | 0 | $106,99^\circ\text{–}107,27^\circ\text{BT}$ | $-7,03^\circ\text{ s.d. }-6,66^\circ\text{LS}$ | Koridor tenggara (Cianjur) |
| `4900` | 1.922 | 4 | $107,17^\circ\text{–}107,68^\circ\text{BT}$ | $-6,70^\circ\text{ s.d. }-6,11^\circ\text{LS}$ | Koridor timur (Karawang–Purwakarta–Subang) |

**Alasan ilmiah memilih khusus `eFUA_ID = 4897` (`5.604` sel):**
1. **Kesesuaian Geografis Wilayah Studi:** Wilayah administratif DKI Jakarta berada pada kisaran $106,68^\circ\text{–}106,97^\circ\text{BT}$ dan $-6,37^\circ\text{ s.d. }-6,10^\circ\text{LS}$, yang sepenuhnya tercakup di dalam `eFUA_ID = 4897` beserta sabuk komuter Jabodetabek di sekitarnya. Sebaliknya, `eFUA_ID = 4894` yang digunakan pada eksplorasi awal berada di sebelah barat (Banten/Serang).
2. **Menghindari Duplikasi Titik Koordinat Perbatasan:** Penggabungan seluruh 5 `eFUA_ID` (`10.412` baris) menghasilkan **139 pasang koordinat `(Latitude, Longitude)` yang duplikat** akibat piksel perbatasan antarpoligon FUA. Koordinat ganda menyebabkan jarak Euclidean $d_{ij} = 0$ antarobservasi yang dapat merusak matriks bobot spasial GWR. Pada `eFUA_ID = 4897`, seluruh **5.604 koordinat bersifat 100% unik**.

---

## 3. Definisi Operasional Variabel & Dasar Substantif

| Peran | Nama Kolom | Rumus / Sumber File | Satuan | Hipotesis Arah | Landasan Substantif & Literatur |
| :--- | :--- | :--- | :---: | :---: | :--- |
| **Target ($Y$)** | `LST_day_summer` | `LST_km.csv` (diimputasi IDW pada sel kosong) | $^\circ\text{C}$ | — | Mengukur kondisi termal permukaan siang hari musim panas saat pemanasan radiasi surya maksimum. |
| **Prediktor $X_1$** | `tree_pct` | $100 \times \dfrac{\text{ESATree}}{\text{Area}}$ (`LC_km.csv`, `Area_km.csv`) | $\%$ | **Negatif ($-$)** | Kanopi pohon mereduksi suhu permukaan melalui pembayangan langsung dan evapotranspirasi (Rogan dkk., 2013; Jung dkk., 2021; McDonald dkk., 2026). |
| **Prediktor $X_2$** | `built_pct` | $100 \times \dfrac{\text{ESABuilt}}{\text{Area}}$ (`LC_km.csv`, `Area_km.csv`) | $\%$ | **Positif ($+$)** | Material kedap air dan bangunan memiliki kapasitas termal tinggi serta menekan laju penguapan, sehingga meningkatkan suhu permukaan (Rogan dkk., 2013; ESA WorldCover). |
| **Prediktor $X_3$** | `Landscan_pop` | `Landscan_pop` (`Pop_km.csv`) | jiwa / grid | **Positif ($+$)** | Merepresentasikan kepadatan penghuni, lalu lintas, pemakaian pendingin ruangan (AC), dan emisi panas antropogenik di lingkungan perkotaan (McDonald dkk., 2026). |
| **Koordinat Spasial** | `utm_x`, `utm_y` | Proyeksi `Longitude`, `Latitude` (`EVI_km_global.csv`) ke `EPSG:32748` | meter (m) | Pembobot & Blok CV | Dipakai untuk menghitung jarak meter pada kernel GWR, interpolasi IDW, dan pembentukan blok validasi silang spasial. |

> **Catatan Pemilihan Fitur (Alasan Tidak Memakai NDVI):**  
> Tim menyepakati penggunaan tiga variabel di atas (tanpa `NDVI`) karena di kawasan perkotaan seperti Jakarta, penggunaan proporsi fisik kelas tutupan pohon (`tree_pct`) dan bangunan (`built_pct`) bersama jumlah penduduk (`Landscan_pop`) memberikan interpretasi kebijakan tata ruang yang jauh lebih langsung dibandingkan indeks spektral kehijauan campuran (`NDVI`) yang turut menangkap semak liar atau lahan pertanian pinggiran.

---

## 4. Metodologi *Data Cleaning* & *Preprocessing*

Seluruh proses diimplementasikan secara otomatis dan dapat direproduksi melalui skrip `data_preprocessing/preprocess_jakarta.py`:

### 4.1. Pemfilteran & Pembersihan Skema (`3,19 GB` $\rightarrow$ `4,2 MB`)
* Membaca 5 file CSV global secara bertahap (*chunked reading* per `200.000` baris) untuk menyaring `eFUA_name == 'Jakarta'` dan `eFUA_ID == 4897`.
* Menghapus kolom teks geometri kosong (`.geo`) bawaan ekspor GEE dan menyeragamkan kolom kunci (`eFUA_ID`, `fid`, `OID_`) ke tipe bilangan bulat (`int`).

### 4.2. Verifikasi Integritas Penyelarasan (*Data Alignment*)
* Tabel `Area_km`, `LC_km`, `LST_km`, dan `Pop_km` digabungkan menggunakan kunci komposit `["system:index", "eFUA_ID", "fid"]` dengan validasi satu-ke-satu (`1:1`).
* Koordinat pusat sel dari `EVI_km_global` dipasangkan setelah memverifikasi kesamaan urutan baris dan kunci `["eFUA_ID", "fid"]`.
* **Hasil pemeriksaan anomali:**
  * Baris hilang pada `Area`, `ESATree`, `ESABuilt`, `Landscan_pop`, `Latitude`, `Longitude`: **0 sel**.
  * Sel dengan `Area <= 0`: **0 sel** (rentang `983.126,20` s.d. `987.253,57` $\text{m}^2$).
  * Sel dengan `tree_pct + built_pct > 100%`: **0 sel**.
  * Terdapat **130 sel** dengan `tree_pct = 0` dan `built_pct = 0` (75 di antaranya juga memiliki `Landscan_pop = 0`, umumnya tambak/perairan pesisir atau ruang terbuka nonpohon) yang tetap dipertahankan sebagai bagian lanskap nyata FUA.

### 4.3. Proyeksi Sistem Koordinat ke Satuan Meter (`EPSG:32748`)
* Koordinat geografis derajat (`WGS84 / EPSG:4326`) diproyeksikan ke **UTM Zone 48S (`EPSG:32748`)** dalam satuan meter:
  * Rentang `utm_x` (*Easting*): `651.067,06 m` s.d. `748.422,19 m` (lebar barat–timur $\approx 97,4\text{ km}$).
  * Rentang `utm_y` (*Northing*): `9.245.273,50 m` s.d. `9.336.202,60 m` (panjang selatan–utara $\approx 90,9\text{ km}$).
* Proyeksi ke satuan meter wajib dilakukan agar jarak ketetanggaan ke segala arah mata angin tidak terdistorsi oleh kelengkungan derajat bujur/lintang.

### 4.4. Penanganan *Missing Value* dengan Interpolasi Spasial IDW
* Ditemukan **220 sel kosong (`3,93%`)** pada target `LST_day_summer` (umumnya akibat tutupan awan persisten di area perbukitan/pesisir pada citra satelit termal). Jarak terdekat dari sel kosong ke sel berobservasi memiliki median `1.975,5 m` (sekitar 2 grid).
* Nilai kosong diisi menggunakan **Inverse Distance Weighting (IDW)** berbasis pohon pencarian spasial `cKDTree` pada koordinat UTM dengan **$k = 8$ tetangga teramati terdekat** dan pangkat jarak **$p = 2$**:
  $$w_i = \frac{1}{d_i^2}, \qquad \hat{Y}(s_0) = \frac{\sum_{i=1}^{8} w_i \, Y(s_i)}{\sum_{i=1}^{8} w_i}$$
* **Justifikasi memilih Interpolasi Spasial IDW dibanding Imputasi *Mean* Global:**
  1. Berdasarkan **Hukum Pertama Geografi Tobler**, suhu permukaan memiliki autokorelasi spasial yang kuat (sel bertetangga memiliki kondisi termal serupa).
  2. Rata-rata `LST_day_summer` seluruh Jakarta cukup tinggi (`35,31 °C` pada data teramati), sementara ke-220 sel kosong mayoritas berada di zona lebih sejuk (hasil interpolasi IDW memiliki rata-rata **`33,12 °C`**, rentang `19,13–38,10 °C`). Pengisian dengan *mean* global akan menyuntikkan "pulau panas semu" yang mendistorsi estimasi koefisien regresi lokal GWR di sekitar titik-titik tersebut.
  3. Disertakan kolom boolean `lst_imputed` (`True` pada 220 sel) agar jejak imputasi tetap transparan dan memungkinkan evaluasi sensitivitas maupun re-interpolasi khusus data latih pada saat *cross-validation*.

---

## 5. Statistik Deskriptif & Analisis Korelasi Terverifikasi (`N = 5.604`)

### 5.1. Statistik Deskriptif Variabel Pemodelan

| Variabel | $N$ | Mean | Std | Min | Q1 (25%) | Median (50%) | Q3 (75%) | Max |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `LST_day_summer` ($Y$, °C) — *Full IDW* | 5.604 | 35,2200 | 4,7196 | 17,6700 | 31,9558 | 34,0473 | 39,5334 | 44,5936 |
| `LST_day_summer` (°C) — *Teramati Asli* | 5.384 | 35,3058 | 4,7707 | 17,6700 | 31,9869 | 34,2099 | 39,7269 | 44,5936 |
| `tree_pct` ($X_1$, %) | 5.604 | 39,7753 | 31,7103 | 0,0000 | 10,8888 | 33,0805 | 67,0441 | 99,6845 |
| `built_pct` ($X_2$, %) | 5.604 | 31,5463 | 31,0212 | 0,0000 | 3,4055 | 19,4550 | 58,9270 | 99,2342 |
| `Landscan_pop` ($X_3$, jiwa) | 5.604 | 4.609,13 | 7.053,42 | 0,0000 | 529,61 | 2.028,83 | 5.872,65 | 65.567,01 |
| `Area` ($\text{m}^2$) | 5.604 | 985.477,72 | 829,38 | 983.126,20 | 984.867,36 | 985.497,42 | 986.115,96 | 987.253,57 |

### 5.2. Matriks Korelasi Global (Pearson $r$ & Spearman $\rho$)

Seluruh pasangan korelasi di bawah ini signifikan secara statistik ($p < 10^{-180}$):

| Pasangan Variabel | Pearson $r$ (`N = 5.604`) | Spearman $\rho$ (`N = 5.604`) | Pearson $r$ (*Tanpa Imputasi*, `N = 5.384`) | Interpretasi Substantif |
| :--- | :---: | :---: | :---: | :--- |
| **`built_pct` ($X_2$) vs. `LST_day_summer` ($Y$)** | **$+0,8520$** | **$+0,8508$** | $+0,8586$ | Hubungan positif sangat kuat: kepadatan area terbangun menjadi pendorong utama kenaikan suhu permukaan. |
| **`Landscan_pop` ($X_3$) vs. `LST_day_summer` ($Y$)** | **$+0,6288$** | **$+0,8285$** | $+0,6282$ | Hubungan positif kuat: sel berpenduduk padat cenderung lebih panas ($\rho > r$ menunjukkan pola monotonik melengkung/jenuh pada kepadatan ekstrem). |
| **`tree_pct` ($X_1$) vs. `LST_day_summer` ($Y$)** | **$-0,5622$** | **$-0,4746$** | $-0,6055$ | Hubungan negatif sedang–kuat: tutupan kanopi pohon secara konsisten berasosiasi dengan penurunan suhu permukaan. |
| `built_pct` ($X_2$) vs. `Landscan_pop` ($X_3$) | $+0,6933$ | $+0,8597$ | — | Area terbangun tinggi beriringan dengan jumlah penduduk tinggi (perlu pengawasan *Local VIF* pada GWR). |
| `tree_pct` ($X_1$) vs. `built_pct` ($X_2$) | $-0,5470$ | $-0,4637$ | — | Substitusi ruang antara tutupan pohon dan area terbangun. |
| `tree_pct` ($X_1$) vs. `Landscan_pop` ($X_3$) | $-0,3762$ | $-0,4282$ | — | Korelasi negatif moderat antara tutupan pohon dan jumlah penduduk. |

> **Catatan Penting untuk Pembahasan Laporan:**  
> Konsistensi koefisien korelasi antara data penuh hasil IDW (`N = 5.604`) dan data observasi murni (`N = 5.384`) membuktikan bahwa interpolasi spasial IDW pada 220 sel kosong **tidak mengubah struktur hubungan antarvariabel**.

### 5.3. Pemeriksaan Awal Kolinearitas Lokal (50 Tetangga Terdekat)
Sebagai pemeriksaan awal sebelum menjalankan GWR, korelasi Pearson lokal antarprediktor dihitung pada jendela 50 tetangga terdekat di sekitar tiap sel:
* `tree_pct` vs. `built_pct` ($X_1\text{–}X_2$): median $r_{\text{lokal}} = -0,6935$; terdapat **1.899 sel (`33,89%`)** dengan $|r_{\text{lokal}}| \ge 0,80$.
* `built_pct` vs. `Landscan_pop` ($X_2\text{–}X_3$): median $r_{\text{lokal}} = +0,5441$; terdapat **581 sel (`10,37%`)** dengan $|r_{\text{lokal}}| \ge 0,80$.
* `tree_pct` vs. `Landscan_pop` ($X_1\text{–}X_3$): median $r_{\text{lokal}} = -0,3240$; terdapat **91 sel (`1,62%`)** dengan $|r_{\text{lokal}}| \ge 0,80$.

**Implikasi bagi GWR:** Karena di kawasan pusat kota ruang lahan bersifat saling menggantikan antara pohon dan bangunan ($|r_{\text{lokal}}| \ge 0,80$ di sekitar sepertiga wilayah), peta koefisien lokal GWR **wajib dibaca berdampingan dengan diagnostik *Local VIF* ($> 10$) dan *Local Condition Number* ($> 30$)**.

---

## 6. Rancangan Pemodelan & Evaluasi yang Akan Dilaporkan

1. **Skema Evaluasi Bebas *Spatial Leakage*:**
   * Membagi 5.604 sel ke dalam **5 blok geografis** menggunakan `KMeans` pada koordinat `(utm_x, utm_y)` dan mengevaluasi ketiga model dengan `GroupKFold(n_splits=5)` (Roberts dkk., 2017).
   * Seluruh *hyperparameter tuning* dan standardisasi fitur dipasang **murni di dalam data latih** tiap putaran.
2. **Spesifikasi Ketiga Model:**
   * **GWR (`mgwr`):** Menggunakan koordinat UTM `(utm_x, utm_y)` dan fitur $[X_1, X_2, X_3]$ dengan kernel *adaptive bisquare*; *bandwidth* optimal dipilih berdasarkan kriteria `AICc` pada data latih.
   * **Decision Tree Regressor:** Menggunakan fitur $[X_1, X_2, X_3]$ tanpa koordinat; *tuning* `max_depth` dan `min_samples_leaf` via *inner* `GroupKFold`.
   * **KNN Regressor:** Menggunakan fitur $[X_1, X_2, X_3]$ tanpa koordinat di dalam `Pipeline(StandardScaler + KNeighborsRegressor)`; standardisasi wajib dipakai karena skala `Landscan_pop` (`0–65.567`) jauh lebih besar daripada persentase `tree_pct` dan `built_pct` (`0–100`).
3. **Metrik Pembanding Utama:**
   * **MAE** (*Mean Absolute Error*, $^\circ\text{C}$): rata-rata besar kesalahan absolut prediksi.
   * **RMSE** (*Root Mean Squared Error*, $^\circ\text{C}$): akar rata-rata kuadrat kesalahan yang memberikan penalti lebih besar pada error ekstrem.
4. **Analisis Variabel Lokal vs. Global:**
   * Mengkalibrasi GWR pada seluruh 5.604 sel untuk memetakan koefisien lokal $\beta_1$ (`tree_pct`), $\beta_2$ (`built_pct`), $\beta_3$ (`Landscan_pop`), dan *Local* $R^2$.
   * Menjalankan **uji variasi spasial Monte Carlo** ($\alpha = 0,05$): jika $p < 0,05$ dan *Local VIF* terkendali, prediktor disimpulkan sebagai **variabel lokal**; jika $p \ge 0,05$, prediktor lebih tepat diperlakukan sebagai **variabel global** (sesuai ketentuan tugas, pembuatan model *mixed GWR* tidak diwajibkan).

---

## 7. Struktur File Dataset Hasil Preprocessing (`data_preprocessing/`)

| File | Jumlah Baris | Nilai `NaN` | Kegunaan dalam Proyek |
| :--- | :---: | :---: | :--- |
| `jakarta_lst_ready.csv` | 5.604 | 0 | **Tabel utama siap pemodelan** (memuat ID, `Latitude`, `Longitude`, `utm_x`, `utm_y`, `Area`, `tree_pct`, `built_pct`, `Landscan_pop`, `pop_density_km2`, `LST_day_summer`, `lst_imputed`, `LST_night_summer`). |
| `Area_km_jakarta.csv` | 5.604 | 0 | Ekstrak bersih luas daratan per grid (`Area`). |
| `LC_km_jakarta.csv` | 5.604 | 0 | Ekstrak bersih luas kelas tutupan lahan (`ESATree`, `ESABuilt`, `ESAGrass`). |
| `LST_km_jakarta.csv` | 5.604 | 0 | Ekstrak bersih suhu permukaan siang & malam (sudah diinterpolasi IDW + penanda `lst_day_imputed`). |
| `Pop_km_jakarta.csv` | 5.604 | 0 | Ekstrak bersih jumlah penduduk per grid (`Landscan_pop`). |
| `EVI_km_global_jakarta.csv` | 5.604 | 0 | Ekstrak bersih koordinat dan atribut poligon grid. |
| `preprocess_jakarta.py` | — | — | Skrip Python pembersihan, validasi kunci, proyeksi UTM, dan interpolasi IDW. |

---

## 8. Keterbatasan Penelitian (*Limitations* untuk Bab Pembahasan)

1. **Perbedaan LST dengan Suhu Udara (*Air Temperature*):** `LST_day_summer` mengukur suhu radiometrik permukaan (atap, jalan, tajuk atas pohon) yang terekam satelit pada siang hari cerah, bukan suhu udara setinggi 2 meter yang dirasakan langsung oleh pejalan kaki.
2. **Desain Observasional Lintas-Ruang (*Cross-Sectional*):** Hubungan yang ditemukan merepresentasikan asosiasi spasial pada periode pengamatan historis dataset, sehingga tidak dapat diklaim langsung sebagai peramalan masa depan tanpa pemodelan deret waktu (*time-series*).
3. **Kolinearitas Spasial Antarprediktor Perkotaan:** Di inti kota padat, kenaikan proporsi bangunan secara alami beriringan dengan berkurangnya pohon dan meningkatnya jumlah penduduk, sehingga interpretasi nilai koefisien tunggal GWR di zona ber-*VIF* tinggi perlu dilakukan secara hati-hati.

---

## 9. Referensi Utama untuk Daftar Pustaka Laporan

1. **Brunsdon, C., Fotheringham, A. S., & Charlton, M. E. (1996).** Geographically weighted regression: A method for exploring spatial nonstationarity. *Geographical Analysis*, 28(4), 281–298. https://doi.org/10.1111/j.1538-4632.1996.tb00936.x
2. **Jung, M. C., Dyson, K., & Alberti, M. (2021).** Urban landscape heterogeneity influences the relationship between tree canopy and land surface temperature. *Urban Forestry & Urban Greening*, 57, 126930. https://doi.org/10.1016/j.ufug.2020.126930
3. **McDonald, R. I., dkk. (2026).** Tree canopy halves urban heat island effect globally but disproportionately benefits higher incomes and suburbs. *Nature Communications*. Dataset Dryad: https://doi.org/10.5061/dryad.905qfttz0
4. **Roberts, D. R., dkk. (2017).** Cross-validation strategies for data with temporal, spatial, hierarchical, or phylogenetic structure. *Ecography*, 40(8), 913–929. https://doi.org/10.1111/ecog.02881
5. **Rogan, J., Ziemer, M., Martin, D., Ratick, S., Cuba, N., & DeLauer, V. (2013).** The impact of tree cover loss on land surface temperature: A case study of central Massachusetts using Landsat Thematic Mapper thermal data. *Applied Geography*, 45, 49–57.
