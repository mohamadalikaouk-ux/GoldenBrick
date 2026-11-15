# Surveying & Geomatics — Course Map & Skills

> Surveying (also called geomatics / land surveying) is the discipline of measuring and representing the Earth's surface: positions, angles, elevations, distances, and 3D space. Civil engineers use it for setting out, site planning, mapping, and digital twins.
> Complementary to the 3D mapping file (`CAE_LivingBuildings_Tools.md`).

---

## 1. What a Surveyor / Geomaticist Does (for the civil engineer)

- **Measure** distances, angles, elevations, and coordinates of points
- **Create** maps, plans, and 3D site models
- **Set out** construction lines: foundations, boundaries, gradients, levels
- **Monitor** deformation / settlement / movement over time
- **Produce** data for GIS, BIM, digital twins, and 3D maps
- **Reconcile** as-built with design (as-built ≠ design)

---

## 2. Core Knowledge

| Topic | Key concepts |
|---|---|
| **Units** | Metric (mm, m, m², m³, radians, degrees); US customary (ft, chain, acre) |
| **Angles** | Degrees, minutes, seconds; radians; bearings (N↔S, E↔W), azimuths (0–360°) |
| **Coordinates** | Latitude/longitude (°); UTM (easting/northing); State Plane; local grid |
| **Datums & ellipsoids** | WGS84 (GPS), NAD83 (North America), local datums; geoid (mean sea level) |
| **Projections** | Mercator, UTM, State Plane, Albers; scale factor, distortion |
| **Error & uncertainty** | Random vs systematic error; precision vs accuracy; least-squares; PDOP/GDOP |
| **Tolerances** | Setting-out tolerance (e.g., ±10 mm on foundations), grade tolerance, slope |
| **Stakeout** | Turning a design into field stakes using total station / GPS |

---

## 3. Instruments & Equipment

| Instrument | What it measures | Use |
|---|---|---|
| **Total station** | Angles + distance (EDM) | Setting out, traverse, control points |
| **Theodolite** | Angles only | Trilateration, astronomy |
| **Automatic level / digital level** | Height differences | Leveling, topographical surveys |
| **GNSS / GPS / RTK** | Coordinates via satellites | Control networks, boundary, large-area mapping |
| **LiDAR scanner** | 3D points (laser) | High-accuracy terrain & structure scanning |
| **360° camera / photogrammetry** | Photo-based 3D | Quick site capture, dimensioning |
| **Rod/level staff** | Elevations | Differential leveling |
| **Keelen/iron peg / stake** | Marking | Marking points, stakes, corner marks |
| **Drone / UAV** | Imagery + photogrammetry | Mapping, site surveying |

---

## 4. Field Methods

### Differential leveling (elevations)
- **Stair leveling** / **profile leveling**: measure a series of points along a line
- **Fly leveling**: check the closed level run (common sighting) — a check on errors
- **Formula**: ΔHeight = Back sight − Foresight (with instrument height method: HI = elevation of BM + BS)

### Traverse (horizontal control)
- Measure angles and distances between a sequence of points
- **Closed traverse**: returns to start; allows error control
- **Open traverse**: longer runs, uses control stations; no inherent close

### Control networks
- Establish surveyed reference points (points of known coordinates) to tie survey to GIS

### Setting out
- Transfer design coordinates to the ground
- Use center lines, offsets, coordinates (from CAD/BIM), and string lines + stakes
- Typical tolerances: ±10 mm (edges), ±5 mm (buried runs)

### Topographic survey
- Map of natural + built features, contours, elevations, watercourses, vegetation

### Construction survey
- Layout of site, foundations, streets, grades, utilities, vertical and horizontal alignment

### Deformation monitoring
- Repeated surveys to detect settlement, slope movement, structural creep

---

## 5. Reading & Setting Out from Plans

- **Sheet/plan set** — elevations, sections, dimensions, scales
- **North rose** — orientation
- **Scale** — e.g., 1:100, 1:500
- **Grid lines / coordinates** — site grid (Easting/Northing)
- **Key plans** — site plan, foundation plan, floor plans, sections
- **Symbols & abbreviations** — code for utilities, drains, foundations
- **Chainage / station** — distance along a reference line

**Setting out workflow:**
1. Establish control points (field survey)
2. Mark site boundary & grid
3. Stake out foundations (corners, center lines)
4. Set out vertical levels / grade (benchmark, levels, gradients)
5. Check against design (as-built vs set-out)

---

## 6. Software & Data Tools

| Tool | Use |
|---|---|
| **AutoCAD Civil 3D / MicroStation** | Setting out, grading, CAD data |
| **QGIS / ArcGIS Pro** | Map display, plots, GIS data |
| **Total station / GNSS software** | downloading field data, post-processing |
| **Leica Terra, Trimble Business Center, NovAtel** | GNSS RTK post-processing |
| **Point cloud** | LiDAR/photogrammetry: Agisoft Metashape, Reality Capture, TerraSolid, Leica Cyclone |

---

## 7. Quick-Reference: Surveying Formulas

| Method | Formula |
|---|---|
| **Leveling** | ΔH = BS − FS (rise/fall); elevation of new point = previous elevation + ΔH |
| **Traverse closure** | Closure error = √(ΣN² + ΣE²); precision = closure / perimeter |
| **Area (polygon)** | A = ½|Σ(xᵢyᵢ₊₁ − xᵢ₊₁yᵢ)| ( surveyor's formula / shoelace ) |
| **Distance** | d = √(Δx² + Δy² + Δz²) |
| **Slope** | slope = (Δz / Δhorizontal) × 100 (%) |
| **Slope distance correction** | horizontal = slope × cos(colladown); slope = √(horizontal² + Δz²) |
| **LMN (inclination)** | LMN = arccos(Δz / slope distance) |

---

## 8. Project: Build a Survey Data Pipeline (beginner → advanced)

| Level | Task |
|---|---|
| **Beginner** | Make a scaled site plan in AutoCAD/QGIS from a sketch; mark grid and boundary |
| **Intermediate** | Set out a simple foundation from a CAD drawing using coordinates + total station simulation |
| **Intermediate+** | Run a closed traverse; compute closure error & precision; adjust coordinates |
| **Advanced** | Collect RTK GNSS + total station; combine; create a georeferenced 3D site model; output in QGIS/ArcGIS |

### Deliverable for your portfolio
- A small **georeferenced 3D site map** (points + contour + boundary + setting-out stakes)
- Exportable to QGIS/ArcGIS or a web map

---

## 9. How to Learn Surveying (path)

1. **Read** an intro to surveying + GIS textbook (2–3 chapters)
2. **Practice** leveling in the field (or with a survey simulator / OpenStreetMap data)
3. **Learn** coordinate systems + datums (WGS84, UTM, State Plane)
4. **Use** a total station / GNSS app (e.g., survey-grade field software, or drone photogrammetry)
5. **Combine** survey data into a 3D map using QGIS/ArcGIS + your 3D modeling

> **Note:** You don't need to be a licensed surveyor, but strong surveying skills make you independently valuable on site — and directly relevant for construction, mapping, and digital twins.

---

## 10. Key Terms Quick Glossary

- **BM (Benchmark)** — fixed reference elevation
- **Control point** — point with known coordinates, base for surveys
- **Datum** — reference surface for coordinates/elevations
- **Grid** — coordinate reference for the site
- **NAD83 / WGS84** — datums used in GPS
- **RTK** — Real-Time Kinematic (GNSS precision)
- **Stakeout / setting-out** — transferring design to ground
- **Topographic survey** — terrain + features map
- **Traverse** — series of surveyed points for control

---

> **How to use:** Take a basic surveying course (online/uni), then practice the field methods. Pair the skills with QGIS/ArcGIS + your 3D mapping work — survey data + 3D modeling = a complete site-mapping engineer.
