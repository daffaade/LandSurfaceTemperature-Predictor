# Knowledge Base Laporan Proyek: Estimasi Suhu Permukaan Daratan Siang Hari (LST) di Wilayah Perkotaan Jakarta

**Terakhir diperbarui:** 1 Desember 2026  
**Fokus dokumen:** Rujukan utama (bank fakta, alasan metodologis, rumus, dan statistik terverifikasi) untuk penulisan laporan akhir dan presentasi proyek mata kuliah *Machine Learning*.

---

## 1. Identitas Proyek & Rumusan Masalah

### Usulan Judul Final
> **Perbandingan Geographically Weighted Regression (GWR), Decision Tree, dan K-Nearest Neighbors (KNN) untuk Estimasi Suhu Permukaan Daratan Siang Hari Berdasarkan Tutupan Pohon, Area Terbangun, dan Jumlah Penduduk di Wilayah Perkotaan Fungsional Jakarta**

### Latar Belakang Singkat
Fenomena *Urban Heat Island* (UHI) di kawasan metropolitan dipengaruhi oleh perubahan penutup lahan fisik serta intensitas aktivitas manusia. Kanopi pohon berperan menurunkan suhu permukaan melalui naungan dan evapotranspirasi, sedangkan permukaan terbangun (atap, beton, aspal) menyerap serta menyimpan radiasi panas matahari. Di sisi lain, konsentrasi penduduk merepresentasikan intensitas aktivitas perkotaan dan pelepasan panas antropogenik (*anthropogenic heat*). Karena struktur ruang Jakarta–Jabodetabek sangat heterogen dari pesisir utara hingga perbukitan selatan, kekuatan hubungan ketiga faktor tersebut terhadap suhu permukaan daratan berpotensi bervariasi secara spasial.

### Pertanyaan Penelitian
1. **Akurasi Prediksi Model:** Seberapa akurat model spasial **GWR** dibandingkan model nonspasial **Decision Tree Regressor** dan **KNN Regressor** dalam mengestimasi suhu permukaan daratan siang hari (`LST_day_summer`) pada blok geografis uji yang ditahan (*spatial cross-validation*), diukur menggunakan **MAE** dan **RMSE** ($^\circ\text{C}$)?
2. **Heterogenitas Spasial (Lokal vs. Global):** Apakah pengaruh tutupan pohon ($X_1$), area terbangun ($X_2$), dan jumlah penduduk ($X_3$) terhadap suhu permukaan daratan bersifat **lokal** (bervariasi signifikan antarwilayah) atau **global** (konstan di seluruh area studi) berdasarkan uji variasi spasial Monte Carlo dan diagnostik kolinearitas lokal GWR?

---

## 2. Sumber Data & Alasan Pemilihan Wilayah Studi (`eFUA_ID = 4897`)

### Sumber Dataset
Data berasal dari repositori ilmiah global **McDonald dkk. (2026)** (*Nature Communications*, Data Dryad DOI: `10.5061/dryad.905qfttz0`). Unit observasi berupa sel grid berukuran sekitar **$1\text{ km} \times 1\text{ km}$** (luas rata-rata $985.430,2\text{ m}^2 \approx 0,985\text{ km}^2$) yang diekstraksi melalui Google Earth Engine (GEE) menggunakan batas *Functional Urban Area* (GHS-FUA, Joint Research Centre).

### Justifikasi Pemilihan `eFUA_ID = 4897` (Temuan *Data Audit*)
Saat memfilter kata `"Jakarta"` pada kolom `eFUA_name` di dataset global mentah (`~3,19 GB`), ditemukan **5 `eFUA_ID` berbeda** yang sama-sama berlabel `"Jakarta"` dengan total `10.412` baris:

| `eFUA_ID` | Sel Awal | Sel Perairan (`LST` Kosong) | Sel Daratan Valid | Rentang Bujur (`Longitude`) | Rentang Lintang (`Latitude`) | Interpretasi Geografis Aktual |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| `4894` | 1.433 | 11 | 1.422 | $106,08^\circ\text{–}106,59^\circ\text{BT}$ | $-6,46^\circ\text{ s.d. }-6,02^\circ\text{LS}$ | Koridor barat (Serang–Banten–Tangerang Barat) |
| **`4897`** | **5.604** | **220** | **5.384** | **$106,37^\circ\text{–}107,25^\circ\text{BT}$** | **$-6,82^\circ\text{ s.d. }-6,01^\circ\text{LS}$** | **Inti DKI Jakarta & Metropolitan Jabodetabek (Dipilih)** |
| `4898` | 747 | 0 | 747 | $106,68^\circ\text{–}107,06^\circ\text{BT}$ | $-7,03^\circ\text{ s.d. }-6,79^\circ\text{LS}$ | Koridor selatan (Sukabumi) |
| `4899` | 706 | 0 | 706 | $106,99^\circ\text{–}107,27^\circ\text{BT}$ | $-7,03^\circ\text{ s.d. }-6,66^\circ\text{LS}$ | Koridor tenggara (Cianjur) |
| `4900` | 1.922 | 4 | 1.918 | $107,17^\circ\text{–}107,68^\circ\text{BT}$ | $-6,70^\circ\text{ s.d. }-6,11^\circ\text{LS}$ | Koridor timur (Karawang–Purwakarta–Subang) |

**Alasan ilmiah memilih khusus `eFUA_ID = 4897`:**
1. **Kesesuaian Geografis Wilayah Studi:** Wilayah administratif DKI Jakarta berada pada kisaran $106,68^\circ\text{–}106,97^\circ\text{BT}$ dan $-6,37^\circ\text{ s.d. }-6,10^\circ\text{LS}$, yang sepenuhnya tercakup di dalam `eFUA_ID = 4897` beserta kawasan aglomerasi Jabodetabek.
2. **Menghindari Duplikasi Titik Koordinat Perbatasan:** Penggabungan seluruh 5 `eFUA_ID` menghasilkan **139 pasang koordinat `(Latitude, Longitude)` duplikat** di perbatasan antarpoligon yang menyebabkan jarak Euclidean $d_{ij} = 0$ pada matriks bobot GWR. Pada `eFUA_ID = 4897`, seluruh koordinat bersifat **100% unik**.

---

## 3. Definisi Operasional Variabel & Dasar Substantif

| Peran | Nama Kolom | Rumus / Sumber File | Satuan | Hipotesis Arah | Landasan Substantif & Literatur |
| :--- | :--- | :--- | :---: | :---: | :--- |
| **Target ($Y$)** | `LST_day_summer` | `LST_km.csv` (100% observasi satelit asli) | $^\circ\text{C}$ | — | Mengukur suhu radiometrik permukaan daratan siang hari musim panas saat radiasi surya maksimum. |
| **Prediktor $X_1$** | `tree_pct` | $100 \times \dfrac{\text{ESATree}}{\text{Area}}$ (`LC_km.csv`, `Area_km.csv`) | $\%$ | **Negatif ($-$)** | Kanopi pohon mereduksi suhu permukaan melalui pembayangan langsung dan evapotranspirasi (Rogan dkk., 2013; Jung dkk., 2021; McDonald dkk., 2026). |
| **Prediktor $X_2$** | `built_pct` | $100 \times \dfrac{\text{ESABuilt}}{\text{Area}}$ (`LC_km.csv`, `Area_km.csv`) | $\%$ | **Positif ($+$)** | Material kedap air dan bangunan memiliki kapasitas termal tinggi serta menekan laju penguapan, sehingga meningkatkan suhu permukaan (Rogan dkk., 2013; ESA WorldCover). |
| **Prediktor $X_3$** | `Landscan_pop` | `Landscan_pop` (`Pop_km.csv`) | jiwa / grid | **Positif ($+$)** | Merepresentasikan kepadatan penghuni, aktivitas transportasi, pemakaian AC, dan emisi panas antropogenik di lingkungan perkotaan (McDonald dkk., 2026). |
| **Koordinat Spasial** | `utm_x`, `utm_y` | Proyeksi `Longitude`, `Latitude` (`EVI_km_global.csv`) ke `EPSG:32748` | meter (m) | Pembobot & Blok CV | Dipakai untuk menghitung jarak meter pada kernel GWR dan pembentukan blok validasi silang spasial. |

> **Catatan Pemilihan Fitur (Alasan Tidak Memakai NDVI):**  
> Tim menggunakan kombinasi eksplisit `tree_pct`, `built_pct`, dan `Landscan_pop` (tanpa `NDVI`) karena di kawasan perkotaan padat seperti Jakarta, proporsi fisik tutupan pohon, kepadatan area terbangun, serta jumlah penduduk memberikan pemisahan komponen ruang terbuka hijau, infrastruktur terbangun, dan tekanan antropogenik yang lebih jelas dibandingkan indeks spektral campuran (`NDVI`) yang turut merespons rumput atau lahan pertanian pinggiran.

---

## 4. Metodologi *Data Cleaning* & *Preprocessing*

Seluruh proses pembersihan dan *crosscheck* diimplementasikan melalui skrip `data_preprocessing/preprocess_jakarta.py`:

### 4.1. Pemfilteran & Pembersihan Skema (`3,19 GB` $\rightarrow$ `4,0 MB`)
* Membaca 5 file CSV global secara bertahap (*chunked reading* per `200.000` baris) untuk menyaring `eFUA_name == 'Jakarta'` dan `eFUA_ID == 4897` (`5.604` sel awal).
* Menghapus kolom teks geometri kosong (`.geo`) bawaan ekspor GEE dan menyeragamkan kolom kunci (`eFUA_ID`, `fid`, `OID_`) ke tipe bilangan bulat (`int`).

### 4.2. Penghapusan 220 Sel Permukaan Perairan (*Water Surface*) — Tanpa Imputasi / Interpolasi
* Dari `5.604` sel pada poligon `eFUA_ID = 4897`, terdapat **220 sel (`3,93%`)** yang tidak memiliki nilai `LST_day_summer` karena jatuh pada wilayah **permukaan perairan terbuka/tambak laut** (*water surface*) yang secara sengaja di-*masking* oleh Google Earth Engine saat mengekstrak *Land Surface Temperature* (suhu permukaan *daratan*).
* **Keputusan Metodologis Tim:** Ke-220 sel permukaan perairan tersebut **dihapus dan tidak diikutkan dalam analisis**, menyisakan **5.384 sel permukaan daratan murni (`96,07%`)**.
* **Keuntungan Ilmiah Keputusan Ini:**
  1. **Tanpa Imputasi *Mean* maupun Interpolasi Spasial:** Seluruh `5.384` sel daratan telah memiliki nilai observasi satelit asli yang lengkap (`0 NaN` di seluruh kolom pada kelima tabel CSV, termasuk `LST_night_summer`).
  2. **100% Bebas *Spatial Data Leakage*:** Tidak ada nilai target buatan hasil interpolasi tetangga yang menyeberangi batas blok latih dan blok uji pada saat *Spatial Cross-Validation*, sehingga evaluasi MAE/RMSE menguji 100% pengukuran satelit asli.
  3. **Menjaga Kestabilan Matriks Lokal GWR:** Seluruh `75` sel perairan murni yang ketiga prediktornya nol (`tree_pct = 0`, `built_pct = 0`, `Landscan_pop = 0`) berada di dalam ke-220 sel yang dihapus tersebut. Pada `5.384` sel daratan bersih, **terdapat `0` sel yang ketiga prediktornya bernilai nol**, sehingga menghilangkan masalah matriks singular (`ill-conditioned matrix`) pada estimasi GWR.

### 4.3. Hasil *Crosscheck* Integritas Data (`N = 5.384`)
* Penyelarasan kunci `["system:index", "eFUA_ID", "fid"]` antartabel (`Area_km`, `LC_km`, `LST_km`, `Pop_km`) dan `["OID_", "Latitude", "Longitude"]` (`EVI_km_global`): **100% identik satu-ke-satu (`1:1`)**.
* Jumlah nilai kosong (`NaN`) pada seluruh 6 file CSV di `data_preprocessing/`: **0 nilai kosong**.
* Koordinat `(Latitude, Longitude)` duplikat: **0 sel**.
* Sel dengan `Area <= 0`: **0 sel** (rentang `983.126,20` s.d. `987.246,90` $\text{m}^2$).
* Sel dengan `tree_pct + built_pct > 100%`: **0 sel**.
* Sel dengan ketiga prediktor bernilai nol (`X1 = 0, X2 = 0, X3 = 0`): **0 sel** (hanya terdapat 27 sel daratan terbuka nonpohon/nonbangunan dengan `X1 = 0` & `X2 = 0`, namun seluruhnya memiliki populasi `Landscan_pop > 0`).

### 4.4. Proyeksi Sistem Koordinat ke Satuan Meter (`EPSG:32748`)
* Koordinat geografis derajat (`WGS84 / EPSG:4326`) diproyeksikan ke **UTM Zone 48S (`EPSG:32748`)** dalam satuan meter:
  * Rentang `utm_x` (*Easting*): `651.067,06 m` s.d. `748.422,19 m` (lebar barat–timur $\approx 97,4\text{ km}$).
  * Rentang `utm_y` (*Northing*): `9.245.273,50 m` s.d. `9.335.259,83 m` (panjang selatan–utara $\approx 90,0\text{ km}$).

---

## 5. Statistik Deskriptif & Analisis Korelasi Terverifikasi (`N = 5.384`)

### 5.1. Statistik Deskriptif Variabel Pemodelan

| Variabel | $N$ | Mean | Std | Min | Q1 (25%) | Median (50%) | Q3 (75%) | Max |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `LST_day_summer` ($Y$, °C) | 5.384 | 35,3058 | 4,7707 | 17,6700 | 31,9869 | 34,2099 | 39,7269 | 44,5936 |
| `LST_night_summer` (°C, ref) | 5.384 | 22,0633 | 1,8678 | 14,3358 | 21,2531 | 22,5663 | 23,3575 | 26,3100 |
| `tree_pct` ($X_1$, %) | 5.384 | 41,3270 | 31,3233 | 0,0000 | 12,5384 | 35,2749 | 68,4774 | 99,6845 |
| `built_pct` ($X_2$, %) | 5.384 | 32,7171 | 31,0593 | 0,0000 | 4,3309 | 21,4600 | 60,4845 | 99,2342 |
| `Landscan_pop` ($X_3$, jiwa) | 5.384 | 4.783,06 | 7.138,88 | 0,0000 | 694,30 | 2.178,59 | 6.120,88 | 65.567,01 |
| `Area` ($\text{m}^2$) | 5.384 | 985.430,23 | 806,78 | 983.126,20 | 984.853,08 | 985.460,37 | 986.063,50 | 987.246,90 |

### 5.2. Matriks Korelasi Global (Pearson $r$ & Spearman $\rho$)

Seluruh pasangan korelasi di bawah ini sangat signifikan secara statistik ($p < 10^{-230}$):

| Pasangan Variabel | Pearson $r$ (`N = 5.384`) | Spearman $\rho$ (`N = 5.384`) | Interpretasi Substantif |
| :--- | :---: | :---: | :--- |
| **`built_pct` ($X_2$) vs. `LST_day_summer` ($Y$)** | **$+0,8586$** | **$+0,8709$** | Hubungan positif sangat kuat: kepadatan area terbangun menjadi pendorong utama kenaikan suhu permukaan daratan. |
| **`Landscan_pop` ($X_3$) vs. `LST_day_summer` ($Y$)** | **$+0,6282$** | **$+0,8495$** | Hubungan positif kuat: sel berpenduduk padat cenderung jauh lebih panas ($\rho > r$ menandakan hubungan monotonik nonlinier/jenuh pada kepadatan ekstrem). |
| **`tree_pct` ($X_1$) vs. `LST_day_summer` ($Y$)** | **$-0,6055$** | **$-0,5400$** | Hubungan negatif kuat: peningkatan kanopi pohon secara konsisten menurunkan suhu permukaan daratan. |
| `built_pct` ($X_2$) vs. `Landscan_pop` ($X_3$) | $+0,6881$ | $+0,8533$ | Kepadatan area terbangun beriringan dengan konsentrasi penduduk perkotaan. |
| `tree_pct` ($X_1$) vs. `built_pct` ($X_2$) | $-0,6235$ | $-0,6006$ | Substitusi pemanfaatan lahan daratan antara tutupan kanopi pohon dan bangunan. |
| `tree_pct` ($X_1$) vs. `Landscan_pop` ($X_3$) | $-0,4226$ | $-0,5716$ | Korelasi negatif moderat antara tutupan pohon dan jumlah penduduk. |

### 5.3. Pemeriksaan Awal Kolinearitas Lokal (50 Tetangga Terdekat)
Sebagai pemeriksaan awal sebelum menjalankan GWR, korelasi Pearson lokal antarprediktor dihitung pada jendela 50 tetangga terdekat di sekitar tiap sel daratan:
* `tree_pct` vs. `built_pct` ($X_1\text{–}X_2$): median $r_{\text{lokal}} = -0,7087$; terdapat **1.902 sel (`35,33%`)** dengan $|r_{\text{lokal}}| \ge 0,80$.
* `built_pct` vs. `Landscan_pop` ($X_2\text{–}X_3$): median $r_{\text{lokal}} = +0,5336$; terdapat **509 sel (`9,45%`)** dengan $|r_{\text{lokal}}| \ge 0,80$.
* `tree_pct` vs. `Landscan_pop` ($X_1\text{–}X_3$): median $r_{\text{lokal}} = -0,3441$; terdapat **92 sel (`1,71%`)** dengan $|r_{\text{lokal}}| \ge 0,80$.

**Implikasi bagi GWR:** Karena di kawasan perkotaan padat ruang daratan saling menggantikan antara kanopi pohon dan bangunan ($|r_{\text{lokal}}| \ge 0,80$ di sekitar sepertiga sel), interpretasi peta koefisien lokal GWR **harus dibaca berdampingan dengan diagnostik *Local VIF* ($> 10$) dan *Local Condition Number* ($> 30$)**.

---

## 6. Rancangan Pemodelan & Evaluasi yang Akan Dilaporkan

1. **Skema Evaluasi Bebas *Spatial Leakage*:**
   * Membagi `5.384` sel daratan ke dalam **5 blok geografis** menggunakan `KMeans` pada koordinat `(utm_x, utm_y)` dan mengevaluasi ketiga model dengan `GroupKFold(n_splits=5)` (Roberts dkk., 2017).
   * Seluruh *hyperparameter tuning* dan standardisasi fitur dipasang **murni di dalam data latih** tiap putaran.
2. **Spesifikasi Ketiga Model:**
   * **GWR (`mgwr`):** Menggunakan koordinat UTM `(utm_x, utm_y)` dan fitur $[X_1, X_2, X_3]$ dengan kernel *adaptive bisquare*; *bandwidth* optimal dipilih berdasarkan kriteria `AICc` pada data latih.
   * **Decision Tree Regressor:** Menggunakan fitur $[X_1, X_2, X_3]$ tanpa koordinat; *tuning* `max_depth` dan `min_samples_leaf` via *inner* `GroupKFold`.
   * **KNN Regressor:** Menggunakan fitur $[X_1, X_2, X_3]$ tanpa koordinat di dalam `Pipeline(StandardScaler + KNeighborsRegressor)`; standardisasi wajib dipakai karena skala `Landscan_pop` (`0–65.567`) berbeda jauh dari persentase `tree_pct` dan `built_pct` (`0–100`).
3. **Metrik Pembanding Utama:**
   * **MAE** (*Mean Absolute Error*, $^\circ\text{C}$) dan **RMSE** (*Root Mean Squared Error*, $^\circ\text{C}$) per blok uji serta rata-rata gabungan.
4. **Analisis Variabel Lokal vs. Global:**
   * Mengkalibrasi GWR pada seluruh `5.384` sel daratan untuk memetakan koefisien lokal $\beta_1$ (`tree_pct`), $\beta_2$ (`built_pct`), $\beta_3$ (`Landscan_pop`), dan *Local* $R^2$.
   * Menjalankan **uji variasi spasial Monte Carlo** ($\alpha = 0,05$): jika $p < 0,05$ dan *Local VIF* terkendali, prediktor disimpulkan sebagai **variabel lokal**; jika $p \ge 0,05$, prediktor lebih tepat diperlakukan sebagai **variabel global** (pembuatan *mixed GWR* tidak diwajibkan).

---

## 7. Struktur File Dataset Bersih (`data_preprocessing/`)

| File | Jumlah Baris | Nilai `NaN` | Kegunaan dalam Proyek |
| :--- | :---: | :---: | :--- |
| `jakarta_lst_ready.csv` | 5.384 | 0 | **Tabel utama siap pemodelan** (memuat ID, `Latitude`, `Longitude`, `utm_x`, `utm_y`, `Area`, `tree_pct`, `built_pct`, `Landscan_pop`, `pop_density_km2`, `LST_day_summer`, `LST_night_summer`). |
| `Area_km_jakarta.csv` | 5.384 | 0 | Ekstrak bersih luas daratan per grid (`Area`). |
| `LC_km_jakarta.csv` | 5.384 | 0 | Ekstrak bersih luas kelas tutupan lahan (`ESATree`, `ESABuilt`, `ESAGrass`). |
| `LST_km_jakarta.csv` | 5.384 | 0 | Ekstrak bersih suhu permukaan daratan siang & malam asli dari satelit. |
| `Pop_km_jakarta.csv` | 5.384 | 0 | Ekstrak bersih jumlah penduduk per grid (`Landscan_pop`). |
| `EVI_km_global_jakarta.csv` | 5.384 | 0 | Ekstrak bersih koordinat dan atribut poligon grid daratan. |
| `preprocess_jakarta.py` | — | — | Skrip Python pembersihan sel perairan, *crosscheck* kunci, dan proyeksi UTM. |

---

## 8. Keterbatasan Penelitian (*Limitations* untuk Bab Pembahasan)

1. **Perbedaan LST dengan Suhu Udara (*Air Temperature*):** `LST_day_summer` mengukur suhu radiometrik permukaan daratan (atap, jalan, tajuk atas pohon) yang terekam satelit pada siang hari cerah, bukan suhu udara kanopi setinggi 2 meter.
2. **Desain Observasional Lintas-Ruang (*Cross-Sectional*):** Hubungan yang ditemukan merepresentasikan asosiasi spasial historis, sehingga klaim peramalan masa depan memerlukan rancangan deret waktu (*time-series*) tambahan.
3. **Kolinearitas Spasial Antarprediktor Perkotaan:** Di inti kota padat, kenaikan proporsi bangunan secara alami beriringan dengan berkurangnya pohon dan meningkatnya penduduk, sehingga interpretasi nilai koefisien tunggal GWR di zona ber-*VIF* tinggi perlu dibaca secara hati-hati.

---

## 9. Referensi Utama untuk Daftar Pustaka Laporan

1. **Brunsdon, C., Fotheringham, A. S., & Charlton, M. E. (1996).** Geographically weighted regression: A method for exploring spatial nonstationarity. *Geographical Analysis*, 28(4), 281–298. https://doi.org/10.1111/j.1538-4632.1996.tb00936.x
2. **Jung, M. C., Dyson, K., & Alberti, M. (2021).** Urban landscape heterogeneity influences the relationship between tree canopy and land surface temperature. *Urban Forestry & Urban Greening*, 57, 126930. https://doi.org/10.1016/j.ufug.2020.126930
3. **McDonald, R. I., dkk. (2026).** Tree canopy halves urban heat island effect globally but disproportionately benefits higher incomes and suburbs. *Nature Communications*. Dataset Dryad: https://doi.org/10.5061/dryad.905qfttz0
4. **Roberts, D. R., dkk. (2017).** Cross-validation strategies for data with temporal, spatial, hierarchical, or phylogenetic structure. *Ecography*, 40(8), 913–929. https://doi.org/10.1111/ecog.02881
5. **Rogan, J., Ziemer, M., Martin, D., Ratick, S., Cuba, N., & DeLauer, V. (2013).** The impact of tree cover loss on land surface temperature: A case study of central Massachusetts using Landsat Thematic Mapper thermal data. *Applied Geography*, 45, 49–57.
