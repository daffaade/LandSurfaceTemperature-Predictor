# Data Cleaning & Preprocessing — Suhu Permukaan Jakarta (`eFUA_ID = 4897`)

Folder ini berisi dataset ringan hasil *cleaning*, penyelarasan spasial, rekayasa fitur, dan **interpolasi spasial IDW** untuk wilayah inti **DKI Jakarta & Jabodetabek** (`eFUA_name == 'Jakarta'`, `eFUA_ID == 4897`, total **5.604 sel grid ~1 km²**).

Ukuran total seluruh CSV berkurang dari **~3,19 GB** (dataset global di `data/`) menjadi hanya **~4,3 MB** dan **100% bebas nilai `NaN`**.

---

## Tahapan Cleaning & Processing (`preprocess_jakarta.py`)

1. **Pemfilteran Wilayah Inti Jakarta:**
   - Memfilter baris yang mengandung `eFUA_name == 'Jakarta'` khusus `eFUA_ID == 4897` (wilayah metropolitan inti DKI Jakarta & Jabodetabek, rentang `Lon 106,37°–107,25°E`, `Lat -6,82°–-6,00°S`) agar terhindar dari duplikasi koordinat perbatasan antar-FUA.
   - Membuang kolom string geometri kosong (`.geo`) dari ekspor Google Earth Engine dan menyeragamkan tipe ID (`eFUA_ID`, `fid`, `OID_`) ke `int`.
2. **Validasi Kunci & Koordinat:**
   - Memverifikasi kesesuaian 1-ke-1 (`system:index`, `eFUA_ID`, `fid`) pada `Area_km`, `LC_km`, `LST_km`, dan `Pop_km`, serta keselarasan posisi baris dengan `EVI_km_global` (5.604 sel unik tanpa koordinat ganda, seluruh `Area > 0`).
3. **Proyeksi Koordinat Meter:**
   - Mengubah koordinat derajat `EPSG:4326` (`Longitude`, `Latitude`) menjadi meter pada **UTM Zone 48S (`EPSG:32748`)** ke kolom `utm_x` dan `utm_y`.
4. **Interpolasi Spasial IDW (*Inverse Distance Weighting*):**
   - Mengisi **220 sel kosong (`3,93%`)** pada `LST_day_summer` (serta 217 sel kosong pada `LST_night_summer`) menggunakan **8 tetangga terdekat (`k = 8`)** yang memiliki observasi valid dalam koordinat meter UTM dengan pangkat jarak `p = 2`:
     $$w_i = \frac{1}{d_i^2}, \qquad \hat{Y} = \frac{\sum_{i=1}^{8} w_i Y_i}{\sum_{i=1}^{8} w_i}$$
   - Sel yang diinterpolasi ditandai pada kolom boolean `lst_imputed` (`True` = hasil interpolasi IDW, `False` = nilai satelit asli) agar tetap transparan saat evaluasi *cross-validation*.
5. **Pembentukan 3 Variabel Prediktor Sesuai Kesepakatan Tim:**
   - **`tree_pct` ($X_1$):** Persentase tutupan pohon $= 100 \times \text{ESATree} / \text{Area}$
   - **`built_pct` ($X_2$):** Persentase area terbangun $= 100 \times \text{ESABuilt} / \text{Area}$
   - **`Landscan_pop` ($X_3$):** Jumlah penduduk per sel grid (disediakan juga `pop_density_km2` sebagai referensi opsional jiwa/km²)
   - **`LST_day_summer` ($Y$):** Target suhu permukaan daratan siang hari musim panas (°C)

---

## Daftar File Output

| Nama File | Baris | Ukuran | Keterangan |
| :--- | :---: | :---: | :--- |
| **`jakarta_lst_ready.csv`** | 5.604 | ~1,7 MB | **Dataset utama siap pakai untuk pemodelan GWR, Decision Tree, dan KNN** (sudah tergabung, berkoordinat UTM, memiliki $X_1, X_2, X_3, Y$, dan bebas `NaN`). |
| `Area_km_jakarta.csv` | 5.604 | ~393 KB | Tabel luas daratan per sel (`Area` dalam m²) khusus Jakarta. |
| `LC_km_jakarta.csv` | 5.604 | ~582 KB | Tabel luas tutupan lahan (`ESATree`, `ESABuilt`, `ESAGrass`) khusus Jakarta. |
| `LST_km_jakarta.csv` | 5.604 | ~660 KB | Tabel suhu permukaan siang & malam Jakarta setelah interpolasi IDW beserta flag `lst_day_imputed` / `lst_night_imputed`. |
| `Pop_km_jakarta.csv` | 5.604 | ~393 KB | Tabel jumlah penduduk (`Landscan_pop`) khusus Jakarta. |
| `EVI_km_global_jakarta.csv` | 5.604 | ~615 KB | Tabel atribut spasial dan titik pusat (`Latitude`, `Longitude`) khusus Jakarta. |
| `preprocess_jakarta.py` | — | — | Skrip Python untuk mereproduksi seluruh proses *cleaning* dan interpolasi dari `../data/`. |

---

## Ringkasan Statistik & Korelasi Awal (`N = 5.604`)

| Variabel | Mean | Std | Min | Median | Max | Pearson $r$ vs $Y$ | Spearman $\rho$ vs $Y$ |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `LST_day_summer` ($Y$, °C) | 35,22 | 4,72 | 17,67 | 34,05 | 44,59 | — | — |
| `tree_pct` ($X_1$, %) | 39,78 | 31,71 | 0,00 | 33,08 | 99,68 | **−0,5622** | **−0,4746** |
| `built_pct` ($X_2$, %) | 31,55 | 31,02 | 0,00 | 19,46 | 99,23 | **+0,8520** | **+0,8508** |
| `Landscan_pop` ($X_3$, jiwa) | 4.609,13 | 7.053,42 | 0,00 | 2.028,83 | 65.567,01 | **+0,6288** | **+0,8285** |
