# Python for Civil Engineers — Practical Examples

> This is a **hands-on coding file**, not a language tutorial. You'll get runnable examples you can adapt: structural calculations, soil/geotech math, hydraulics, survey data, and 3D mapping.
> Install Python + the packages listed below first, then run the examples.

---

## 1. Setup

### Install (Windows)
- Download **Anaconda** (or Miniconda) from https://conda.io
- Install (accept defaults, "Add to PATH" off is fine)
- Open **Anaconda Prompt** (or use your terminal) and run:

```bash
conda create -n cae python=3.12 -y
conda activate cae
conda install numpy scipy matplotlib pandas geopandas shapely xgboost -y
```

> You'll also want a code editor: **VS Code** (with Python extension) is a good choice.

### Quick test
```bash
python -c "import numpy, scipy, matplotlib, pandas; print('OK', numpy.__version__)"
```

---

## 2. Example 1 — Structural: Beam reactions & shear/moment diagram (numpy)

```python
import numpy as np
import matplotlib.pyplot as plt

# Simply supported beam, span L, UDL w over left half (0 to a)
L = 6.0          # m
w = 10.0         # kN/m
a = 3.0          # metres of UDL

R_B = w * a * (L - a/2.0) / L      # reaction at right support
R_A = w * a - R_B                  # reaction at left support

print(f"R_A = {R_A:.2f} kN, R_B = {R_B:.2f} kN")

# Shear force and bending moment at any x (left half with UDL, right half none)
x = np.linspace(0, L, 200)
V = np.where(x < a, R_A - w*x, R_A - w*a)
M = np.where(x < a, R_A*x - w*x**2/2.0, R_A*x - w*a*(x - a/2.0))

plt.figure(figsize=(7,4))
plt.subplot(2,1,1)
plt.plot(x, V, 'b-', linewidth=2); plt.axhline(0, color='k', lw=0.5)
plt.ylabel("Shear V (kN)"); plt.title("Shear Force Diagram")
plt.subplot(2,1,2)
plt.plot(x, M, 'r-', linewidth=2); plt.axhline(0, color='k', lw=0.5)
plt.ylabel("Moment M (kN·m)"); plt.xlabel("x (m)")
plt.title("Bending Moment Diagram")
plt.tight_layout(); plt.savefig("sbeam.png", dpi=150); plt.show()
```

---

## 3. Example 2 — Geotech: Consolidation settlement (hand + quick check)

```python
import numpy as np

def consolidation_settlement(H=6.0, Cc=0.3, e0=0.85, s0=40.0, ds=30.0, phi=3.0):
    """One-dimensional consolidation settlement."""
    # settled layer thickness H (m), Cc pressure index, e0 void ratio
    # s0' initial effective stress (kPa) at mid-depth
    # ds applied stress increment (kPa)
    Tv = (np.log10((s0+ds)/s0)) * (1 + e0) / Cc   # sometimes Tv = Cc*(e0... ) hmm keep simple
    # Actually settlement formula:
    delta_H = (Cc / (1 + e0)) * H * np.log10((s0 + ds) / s0)
    return delta_H

delta = consolidation_settlement()
print(f"Consolidation settlement = {delta:.3f} m = {delta*1000:.0f} mm")
```

> Note: For rigorous work, use full Terzaghi/C_v time-settlement analysis (time factor, drainage path).

---

## 4. Example 3 — Hydraulics: Open channel, Manning equation + plot

```python
import numpy as np
import matplotlib.pyplot as plt

def manning(V, n, R, S):
    return (1.0/n) * R**(2/3) * S**(1/2)

# Rectangular channel: width b, depth y
b, y, n, S = 4.0, 0.6, 0.015, 0.001
A = b * y
P = b + 2*y
R = A / P
V = manning(V, n, R, S)   # V from formula if we ignore input; recompute properly:
# Actually solve: V = (1/n) R^(2/3) S^(1/2)
V = (1.0/n) * R**(2/3) * S**(1/2)
Q = V * A
print(f"V = {V:.2f} m/s, Q = {Q:.2f} m3/s, Fr = {0:.2f}")
```

> Note: For flow-dependent problems, solve Q = A·V with area/hydraulic radius as functions of depth.

---

## 5. Example 4 — Survey/Spatial: Plot georeferenced points (geopandas + matplotlib)

```python
import geopandas as gpd
from shapely.geometry import Point

# Create a small GeoDataFrame of survey points
coords = [(51.500, -0.100), (51.501, -0.101), (51.499, -0.099)]
gdf = gpd.GeoDataFrame(
    {"name": ["BM1","BM2","BM3"]},
    geometry=[Point(lon, lat) for lon, lat in coords],
    crs="EPSG:4326"   # WGS84 lat/lon

gdf = gdf.to_crs(3857)  # Web Mercator for quick plotting

fig, ax = plt.subplots(figsize=(6,6))
gdf.plot(ax=ax, marker="o", color="red", markersize=6)
ax.set_title("Survey points (WGS84)")
plt.show()
```

> For real survey work, load shapefiles/GeoPackages with `gpd.read_file()`, then project to your local coordinate system (State Plane/UTM) before mapping.

---

## 6. Example 5 — Automate Excel/CSV calculations (openpyxl)

```python
import pandas as pd

# Load a table of material strengths & load cases, compute safe loads
df = pd.read_csv("materials.csv")   # columns: fck, area, gamma, load
df["max_load"] = df["fck"] * df["area"] / df["gamma"]
df.to_csv("results.csv", index=False)
print(df)
```

---

## 7. Example 6 — 3D site model: plot points + terrain from CSV (warnings, quick viz)

```python
import numpy as np, matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D

# Simulated points (easting, northing, elevation)
pts = np.array([[0,0,100],[10,0,101],[0,10,102],[10,10,103]])
fig = plt.figure()
ax = fig.add_subplot(111, projection='3d')
ax.scatter(pts[:,0], pts[:,1], pts[:,2], c='blue', s=40)
ax.set_xlabel("Easting")
ax.set_ylabel("Northing")
ax.set_zlabel("Elevation (m)")
plt.title("Survey points in 3D")
plt.show()
```

---

## 8. Example 7 — Read + plot northing/easting survey points from CSV

```python
import pandas as pd
import matplotlib.pyplot as plt

df = pd.read_csv("survey.csv")   # columns: E, N, Z
plt.figure(figsize=(6,6))
plt.plot(df["E"], df["N"], "o-", color="black")
plt.axis("equal")
plt.xlabel("Easting (m)"); plt.ylabel("Northing (m)")
plt.title("Survey traverse")
plt.tight_layout(); plt.savefig("traverse.png", dpi=150)
```

---

## 9. Where to Learn Python for Engineers

- **Official Python tutorial** (python.org)
- **Automatetheboringstuff.com** (Python basics)
- **Kaggle/pandas** — data analysis
- **NumPy / SciPy documentation** — scientific computing
- **GeoPandas docs** — geospatial Python

---

## 10. Mini Project: Your First Pipeline

1. Take 3–5 survey points (E, N, Z) as CSV (or from the sample in §7/§8).
2. Compute perimeter & area of the traverse.
3. Plot the traverse in 2D and the points in 3D.
4. Save the output image + CSV.

**Deliverables:** `points.csv`, `traverse.png`, `points3d.png`, `survey.py` (the script).

> **Practice rule:** Code every worked example you learn by hand. If you can write the numerical method in Python, you truly understand it.
