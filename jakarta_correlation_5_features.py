from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import runpy

import pandas as pd
from scipy.stats import pearsonr, spearmanr

project = Path(__file__).resolve().parent
# Jalankan skrip analisis utama sekali, sembunyikan print-nya, lalu pakai variabel hasilnya.
with redirect_stdout(StringIO()):
    analysis = runpy.run_path(str(project / "jakarta_correlation.py"))

read_jakarta = analysis["jakarta"]
keys = analysis["index"]
grid = analysis["grid"]

# Gabungkan tiga fitur dari CSV ke grid lewat kunci spasial (validate: satu baris per grid).
for filename, column in [
    ("NDVI_km.csv", "NDVI"),
    ("Pop_km.csv", "Landscan_pop"),
    ("ESA_km_other.csv", "ESACrop"),
]:
    source = read_jakarta(filename, keys + [column])
    grid = grid.merge(source, on=keys, how="left", validate="one_to_one")

grid["crop_pct"] = 100 * grid["ESACrop"] / grid["Area"]  # Luas tanaman jadi persentase dari luas grid.
target = "LST_day_summer"  # Variabel yang dijelaskan: suhu permukaan siang hari.
features = {  # Kolom prediktor -> label untuk tabel dan grafik.
    "built_pct": "Persentase area terbangun",
    "NDVI": "NDVI",
    "Landscan_pop": "Jumlah penduduk per grid",
    "crop_pct": "Persentase lahan tanaman budidaya",
    "tree_pct": "Persentase tutupan pohon",
}
# Buang grid berkosong supaya semua fitur memakai sampel yang sama.
sample = grid[[*features, target]].dropna()
rows = []
# Korelasi tiap fitur vs suhu: Pearson (linier) dan Spearman (berbasis peringkat, lebih tahan outlier).
for column, label in features.items():
    pearson = pearsonr(sample[column], sample[target])
    spearman = spearmanr(sample[column], sample[target])
    rows.append({
        "Fitur": label,
        "N": len(sample),
        "Pearson r": pearson.statistic,
        "Spearman rho": spearman.statistic,
        "p Pearson (nominal)": pearson.pvalue,
    })

# Urutkan dari hubungan terkuat (nilai r absolut terbesar), lalu cetak tabel ringkas.
results = pd.DataFrame(rows).sort_values("Pearson r", key=lambda values: values.abs(),
                                         ascending=False)
print(results.to_string(index=False, float_format=lambda value: f"{value:.6g}"))
import matplotlib.pyplot as plt

labels = ["Area terbangun", "NDVI", "Penduduk per grid",
          "Lahan budidaya", "Tutupan pohon"]
fig, axes = plt.subplots(2, 3, figsize=(14, 8), layout="constrained")
fig.suptitle(f"Korelasi dengan suhu permukaan siang hari di Jakarta | {len(sample):,} grid")
# Lima panel pertama: scatter tiap fitur terhadap suhu.
for ax, column, label, row in zip(axes.flat, features, labels, rows):
    ax.scatter(sample[column], sample[target], s=9, alpha=0.35, color="#236c78",
               edgecolors="none")
    ax.set(title=f"{label} | Pearson r = {row['Pearson r']:+.3f}",
           xlabel=label + (" (%)" if column.endswith("_pct") else ""),
           ylabel="Suhu permukaan (°C)")
    ax.grid(alpha=0.18)
# Panel terakhir: bandingkan koefisien Pearson dan Spearman berdampingan.
ax = axes.flat[-1]
positions = range(len(labels))
ax.barh([i - .17 for i in positions], [row["Pearson r"] for row in rows],
        height=.32, label="Pearson", color="#236c78")
ax.barh([i + .17 for i in positions], [row["Spearman rho"] for row in rows],
        height=.32, label="Spearman", color="#c07042")
ax.set(yticks=list(positions), yticklabels=labels, xlim=(-1, 1), title="Perbandingan koefisien")
ax.invert_yaxis()
ax.axvline(0, color="#555555", linewidth=.8)
ax.legend(loc="lower right")
output = project / "jakarta_correlation_5_features.png"
fig.savefig(output, dpi=200)
plt.close(fig)
print(f"Grafik disimpan di {output}")
