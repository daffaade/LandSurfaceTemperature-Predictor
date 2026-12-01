# Data Cleaning & Preprocessing — Suhu Permukaan Daratan Jakarta (`eFUA_ID = 4897`)

Folder ini berisi dataset ringan hasil *cleaning*, penyelarasan spasial, dan rekayasa fitur untuk wilayah inti **DKI Jakarta & Jabodetabek** (`eFUA_name == 'Jakarta'`, `eFUA_ID == 4897`).

Dari `5.604` sel awal pada batas poligon FUA, sebanyak **220 sel yang merupakan wilayah permukaan perairan (*water surface*)** dihapus karena ter-*masking* kosong pada citra suhu daratan (`LST_day_summer`), sehingga menghasilkan **5.384 sel permukaan daratan murni** yang **100% memiliki nilai observasi satelit asli (`0 NaN`) tanpa interpolasi spasial maupun imputasi *mean***.

Ukuran total seluruh CSV berkurang dari **~3,19 GB** (dataset global di `data/`) menjadi hanya **~4,0 MB**.

---

## Tahapan Cleaning & Processing (`preprocess_jakarta.py`)

1. **Pemfilteran Wilayah Inti Jakarta:**
   - Memfilter baris yang mengandung `eFUA_name == 'Jakarta'` khusus `eFUA_ID == 4897` (wilayah metropolitan inti DKI Jakarta & Jabodetabek, rentang `Lon 106,37°–107,25°E`, `Lat -6,82°–-6,01°S`) agar terhindar dari duplikasi koordinat perbatasan antar-FUA.
   - Membuang kolom string geometri kosong (`.geo`) dari ekspor Google Earth Engine dan menyeragamkan tipe ID (`eFUA_ID`, `fid`, `OID_`) ke `int`.
2. **Penghapusan 220 Sel Permukaan Perairan (*Water Surface*):**
   - Sebanyak `220` sel yang bernilai kosong pada `LST_day_summer` merupakan piksel perairan terbuka/tambak laut yang di-*masking* oleh Google Earth Engine saat mengekstrak *Land Surface Temperature*.
   - Seluruh `220` sel perairan tersebut dihapus secara sinkron di kelima tabel CSV, menyisakan **`5.384` sel daratan murni** yang seluruh kolomnya terisi penuh dari pengamatan asli (tanpa imputasi *mean* maupun interpolasi, bebas *spatial data leakage*, dan `0` sel yang ketiga prediktornya nol).
3. **Crosscheck Kunci & Koordinat:**
   - Memverifikasi kesesuaian 1-ke-1 (`system:index`, `eFUA_ID`, `fid`) pada kelima tabel (`Area_km`, `LC_km`, `LST_km`, `Pop_km`, dan `EVI_km_global`), memastikan `0` nilai `NaN`, `0` koordinat ganda, dan seluruh `Area > 0`.
4. **Proyeksi Koordinat Meter:**
   - Mengubah koordinat derajat `EPSG:4326` (`Longitude`, `Latitude`) menjadi meter pada **UTM Zone 48S (`EPSG:32748`)** ke kolom `utm_x` dan `utm_y`.
5. **Pembentukan 3 Variabel Prediktor Sesuai Kesepakatan Tim:**
   - **`tree_pct` ($X_1$):** Persentase tutupan pohon $= 100 \times \text{ESATree} / \text{Area}$
   - **`built_pct` ($X_2$):** Persentase area terbangun $= 100 \times \text{ESABuilt} / \text{Area}$
   - **`Landscan_pop` ($X_3$):** Jumlah penduduk per sel grid (disediakan juga `pop_density_km2` sebagai referensi opsional jiwa/km²)
   - **`LST_day_summer` ($Y$):** Target suhu permukaan daratan siang hari musim panas (°C, 100% observasi asli)

---

## Daftar File Output

| Nama File | Baris | Nilai `NaN` | Ukuran | Keterangan |
| :--- | :---: | :---: | :---: | :--- |
| **`jakarta_lst_ready.csv`** | 5.384 | 0 | ~1.650 KB | **Dataset utama siap pemodelan GWR, Decision Tree, dan KNN** (sudah tergabung, berkoordinat UTM, memiliki $X_1, X_2, X_3, Y$ asli). |
| `Area_km_jakarta.csv` | 5.384 | 0 | ~377 KB | Tabel luas daratan per sel (`Area` dalam m²) khusus sel daratan Jakarta. |
| `LC_km_jakarta.csv` | 5.384 | 0 | ~564 KB | Tabel luas tutupan lahan (`ESATree`, `ESABuilt`, `ESAGrass`) khusus sel daratan Jakarta. |
| `LST_km_jakarta.csv` | 5.384 | 0 | ~477 KB | Tabel suhu permukaan daratan siang & malam asli (`LST_day_summer`, `LST_night_summer`). |
| `Pop_km_jakarta.csv` | 5.384 | 0 | ~379 KB | Tabel jumlah penduduk (`Landscan_pop`) khusus sel daratan Jakarta. |
| `EVI_km_global_jakarta.csv` | 5.384 | 0 | ~591 KB | Tabel atribut spasial dan titik pusat (`Latitude`, `Longitude`) khusus sel daratan Jakarta. |
| `preprocess_jakarta.py` | — | — | — | Skrip Python otomatis untuk mereproduksi seluruh proses *cleaning* dan *crosscheck* dari `../data/`. |

---

## Ringkasan Statistik & Korelasi (`N = 5.384` Sel Daratan Murni)

| Variabel | Mean | Std | Min | Median | Max | Pearson $r$ vs $Y$ | Spearman $\rho$ vs $Y$ |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `LST_day_summer` ($Y$, °C) | 35,31 | 4,77 | 17,67 | 34,21 | 44,59 | — | — |
| `tree_pct` ($X_1$, %) | 41,33 | 31,32 | 0,00 | 35,27 | 99,68 | **−0,6055** | **−0,5400** |
| `built_pct` ($X_2$, %) | 32,72 | 31,06 | 0,00 | 21,46 | 99,23 | **+0,8586** | **+0,8709** |
| `Landscan_pop` ($X_3$, jiwa) | 4.783,06 | 7.138,88 | 0,00 | 2.178,59 | 65.567,01 | **+0,6282** | **+0,8495** |
