from pathlib import Path
from itertools import combinations

import numpy as np
import pandas as pd
from scipy.stats import pearsonr, spearmanr
from scipy.spatial import cKDTree
from pyproj import Transformer

root = Path(__file__).resolve().parent
data = root / "Data" / "R"
keys = ["eFUA_ID", "fid"]
index = ["system:index", *keys]

def jakarta(filename, columns):
    chunks = pd.read_csv(data / filename, usecols=columns, chunksize=150_000,
                         dtype={"system:index": str})
    return pd.concat([chunk.loc[chunk.eFUA_ID.eq(4894)] for chunk in chunks],
                     ignore_index=True)

cover = jakarta("LC_km.csv", index + ["ESATree", "ESABuilt"])
temperature = jakarta("LST_km.csv", index + ["LST_day_summer"])
area = jakarta("Area_km.csv", index + ["Area"])
locations = jakarta("EVI_km_global.csv", keys + ["Latitude", "Longitude"])
grid = cover.merge(temperature, on=index, how="left", validate="one_to_one")
grid = grid.merge(area, on=index, how="left", validate="one_to_one")
print("Rows by file:", [len(t) for t in (cover, temperature, area, locations)])
print("FID duplicate rows:", [int(t.duplicated(keys, keep=False).sum()) for t in (grid, locations)])
assert len(grid) == len(cover) == len(temperature) == len(area) == len(locations)
if not grid.duplicated(keys).any() and not locations.duplicated(keys).any():
    grid = grid.merge(locations, on=keys, how="outer", validate="one_to_one")
else:
    assert np.array_equal(grid[keys].to_numpy(), locations[keys].to_numpy(), equal_nan=True), (grid[keys].head(), locations[keys].head())
    grid[["Latitude", "Longitude"]] = locations[["Latitude", "Longitude"]]
assert grid[["Area","ESATree","ESABuilt","Latitude","Longitude"]].notna().all().all()
assert (grid.Area > 0).all() and not grid.duplicated(["Latitude","Longitude"]).any()
print("Missing LST:", grid.LST_day_summer.isna().sum())
grid = grid.dropna(subset=["LST_day_summer"]).copy()
grid["tree_pct"] = 100 * grid.ESATree / grid.Area
grid["built_pct"] = 100 * grid.ESABuilt / grid.Area
variables = ["tree_pct","built_pct","LST_day_summer"]
print(grid[variables].describe().to_string())
print("Both covers zero:", ((grid.tree_pct == 0) & (grid.built_pct == 0)).sum())
transform = Transformer.from_crs(4326, 32748, always_xy=True)
x, y = transform.transform(grid.Longitude.to_numpy(), grid.Latitude.to_numpy())
for shift in (0, 5000):
    grid[f"block_{shift}"] = list(zip((x+shift)//10000, (y+shift)//10000))
pairs = list(combinations(variables, 2))
for a, b in pairs:
    p = pearsonr(grid[a],grid[b])
    s = spearmanr(grid[a],grid[b])
    print(a,b, "Pearson",p.statistic,"nominal p",p.pvalue,"Spearman",s.statistic)
    for shift in (0, 5000):
        grouped = grid.groupby(f"block_{shift}")[[a,b]].mean()
        print("  10km block means",shift,len(grouped),pearsonr(grouped[a],grouped[b]).statistic)

def residual(values, control):
    design = np.column_stack([np.ones(len(grid)), control])
    return values - design @ np.linalg.lstsq(design, values, rcond=None)[0]
for a,b,control in [(variables[0],variables[2],variables[1]),(variables[1],variables[2],variables[0])]:
    print("Partial Pearson",a,b,"controlling",control,
          pearsonr(residual(grid[a],grid[control]),residual(grid[b],grid[control])).statistic)
neighbors = cKDTree(np.column_stack([x,y])).query(np.column_stack([x,y]), k=51)[1][:,1:]
local = [np.corrcoef(grid[["tree_pct","built_pct"]].to_numpy()[idx].T)[0,1] for idx in neighbors]
print("Local |r| >= .80 (50 neighbors, excluding focal cell):",np.sum(np.abs(local)>=.8))


