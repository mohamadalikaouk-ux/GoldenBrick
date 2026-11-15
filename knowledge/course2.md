# Living Buildings — 3D Maps Toolkit & Project Guide

> This file contains the **tools, software, data sources, and a project roadmap** to build 3D maps (digital twins, 3D GIS, visualizations) of best living/regenerative buildings.
> Companion file: `CAE_LivingBuildings.md` covers the knowledge.

---

## 1. Tool Categories & Recommended Stack

| Category | Tool(s) | What you use it for | Free/Lite |
|---|---|---|---|
| **3D GIS & mapping** | ArcGIS Pro, ArcGIS Urban, ArcGIS CityEngine | 3D site mapping, urban analysis, digital twins, web publishing | ArcGIS Online free / Student license |
| **3D GIS (free)** | QGIS (3D viewer, 3D terrain) | Open-source 3D mapping, terrain + building visualization | Free, open |
| **Procedural 3D city/building gen** | Esri CityEngine + CGA rules | Generate place-based 3D buildings from real GIS data | Esri academic |
| **3D modeling** | Blender, Rhino + Grasshopper, SketchUp, 3ds Max | Build/buildings, terrain, roofs, solar arrays, living features | Blender free |
| **Digital twin / real-time viz** | Unity, Unreal Engine, Twinmotion | Realistic 3D walkthroughs, interactive 3D maps, realtime data | Unity free (personal) |
| **Photogrammetry / point clouds** | Agisoft Metashape, Pix4D, Reality Capture | Convert drone/survey photos into 3D building + site models | Metashape trial |
| **LiDAR / reality capture** | ArcGIS Reality (ArcGIS ecosystem) | Extract 3D building models from aerial/survey imagery | Esri |
| **Web 3D maps** | CesiumJS, Mapbox GL JS, Three.js | Publish 3D building maps in a browser | Open source |
| **BIM (building data rich)** | Revit, AutoCAD Architecture | Parametric building models with data (good for LBC feature mapping) | Education |

### Suggested learning order
1. **QGIS (3D)** or **ArcGIS Pro** — get comfortable with terrain + buildings + data
2. **Blender** or **Rhino+Grasshopper** — learn to model/build a building from scratch
3. **CityEngine** — learn to generate 3D buildings from real map data
4. **Unity/Unreal or Twinmotion** — add illumination, materials, interactivity
5. **CesiumJS / Mapbox** — publish your 3D map online

---

## 2. Step-by-Step: Build a 3D Living-Building Map

### Step 1 — Choose & research your buildings
- Pick 3–5 exemplar living buildings (use the databases in §4).
- Record: name, location (lat/long), year built, certification (LBC/LEED), key features.

### Step 2 — Gather data
- **GIS polygon/footprint data** (if public) — city open data portals.
- **Terrain / DEM** — SRTM (NASA), OpenTopography, online mapping services.
- **Satellite / aerial imagery** — Google Earth, Bing Maps, Esri World Imagery.
- **LiDAR point clouds** — OpenTopography, agency portals (higher accuracy).

### Step 3 — Build the site (3D terrain + context)
- Import terrain/DEM → create a 3D landscape.
- Add site context: roads, water bodies, vegetation.

### Step 4 — Model the buildings
- **Option A:** Use real footprints → extrude height → add roof/terrain features in Blender or Rhino.
- **Option B:** Use CityEngine CGA rules → generate buildings from footprints with controls (height, roof type, materials).
- **Option C:** Photogrammetry from drone photos of a chosen building (if accessible) → point cloud → mesh.

### Step 5 — Add "living" features as layers
- Solar panels (small panels/rectangles on roof).
- Living green roof (texture/surface).
- Rainwater tanks (geometry).
- Wetland/water feature (terrain edit + label).
- Trees/biodiversity plantings (ground scatter).
- Data labels for LBC petals.

### Step 6 — Visualize & publish
- Add lighting, materials, animation (camera flythrough), the sun path.
- Export as 3D web scene (CesiumJS, Mapbox, or ArcGIS Tile Package) or interactive 3D movie.

---

## 3. Data Sources — Where to Get Living-Building Data

| Source | What it offers | Free? |
|---|---|---|
| **International Living Future Institute (ILFI)** — livingbuilding.org | LBC certification registry, case studies, certificates | Free (registries) |
| **Esri open data / Living Atlas** | Basemaps, terrain, 3D content, building data | Free tier available |
| **City open data portals** | Footprints, parcels, terrain (search "city open data + your city") | Often free |
| **NASA SRTM / OpenTopography** | DEM terrain data | Free |
| **Google Earth / Bing Maps** | Imagery, place search | Free |
| **Aerial/drone imagery** | Photogrammetry source | Varies |

---

## 4. Mini Datasets for Practice

### A — "3D Living Buildings Atlas" (starter table)
| Building | City | Country | Lat | Long | Cert | Year | Solar? | Green roof? | Net water? | Petals |
|---|---|---|---|---|---|---|---|---|---|---|
| Bullitt Center | Seattle | USA | 47.613 | -122.343 | LBC | 2013 | ✅ | ✅ | Composting | Energy, Water, Materials, Beauty |
| Kendeda Building | Atlanta | USA | 33.778 | -84.398 | LBC | 2019 | ✅ | — | — | Energy, Health, Materials |
| OCSL | Rhinebeck | USA | 41.708 | -73.857 | LBC | 2011 | Solar | Wetland | Living machine | Water, Health, Beauty |
| Bosco Verticale | Milan | Italy | 45.488 | 9.181 | — | 2014 | — | Trees | — | Site, Health, Materials, Beauty |
| Edge | Amsterdam | NL | 52.365 | 4.901 | WELL | 2015 | — | — | — | Health, Water, Materials |
| Harvest Home Temple | Byron Bay | Australia | -28.658 | 153.572 | LBC | 2022 | ✅ | ✅ | ✅ | Water, Energy, Materials, Beauty |

> Build this table into your 3D map as an interactive legend (click a point → see details).

---

## 5. Project Ideas (escalating difficulty)

| # | Project | Skills used | Outcome |
|---|---|---|---|
| **Easy** | 3D map of one living building + its site (terrain, footprint, solar, green roof) | GIS + Blender/Shapefile | Interactive 3D scene + short report |
| **Medium** | Atlas: 3 buildings across continents with LBC petal legend | GIS + CityEngine + labels | Multi-site 3D map |
| **Hard** | Digital-twin-style map: 5+ buildings + clickable performance data (energy/water/materials) | ArcGIS Urban + Unity/Unreal + web publish | Browser-based 3D map of living buildings |
| **Advanced** | Fly-through "tour" of a living building + animated sun/energy flow + data dashboard | Unreal + photogrammetry + cinematic | 3D film / portfolio piece |

---

## 6. Quick-Start Installation Checklist

- [ ] QGIS (free) — install + try 3D view
- [ ] Blender (free) — install + basic modeling
- [ ] An account at ILFI — list buildings, certifications
- [ ] NASA SRTM / OpenTopography — download a DEM for one city
- [ ] Esri American Sign: CityEngine (student/academic) or ArcGIS online free
- [ ] (Optional) Drone / photos for photogrammetry of a chosen building
- [ ] Choose 3 buildings → gather lat/long + features (use Table in §4)

---

## 7. Resource List

### Knowledge (living buildings)
- International Living Future Institute — livingbuilding.org (LBC brief, criteria, case studies)
- "The Living Building Challenge 3.1" documentation
- Bullitt Center, OCSL, Kendeda Building documentation
- Related: LEED (USGBC), Passive House (PHIUS), WELL (IWBI), BREEAM

### 3D mapping & tools
- Esri CityEngine docs/tutorials (esri.com)
- ArcGIS 3D GIS docs (esri.com/capabilities/3d-gis)
- QGIS 3D documentation (qgis.org)
- Blender manual (archive.org / blender.org)
- CesiumJS / Mapbox GL JS / Three.js docs (open source)
- Agisoft Metashape / Pix4D docs

### Reading & references
- ILFI Living Building Challenge criteria + case studies
- Architecture for a Small Planet; “Regenerative Design” literature
- Urban ecology / biophilic design reading (singer & salmons)
- Book: *Green Building* (by various) / *The New Carbon Architecture*

---

> **Remember:** A 3D map of living buildings works best when it shows **what makes them living** — energy, water, materials, site ecology — not just geometry. Keep the LBC "Petals" as your legend.
