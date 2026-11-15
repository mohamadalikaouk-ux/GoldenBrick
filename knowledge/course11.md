# Civil Engineering — Software & Tools Toolkit

> Install in this order. Each tool is free/lite where noted; build a small project while learning.

| Priority | Tool | Category | Free/Lite? | Project to build |
|---|---|---|---|---|
| 1 | **AutoCAD** | 2D/3D CAD | Paid (education available) | Architectural plan + site plan |
| 2 | **Civil 3D / MicroStation** | Surveying, grading | Paid (education) | Road grading + earthwork volume |
| 3 | **Revit** | BIM | Paid (education) | Residential house (full doc set) |
| 4 | **STAAD.Pro / SAP2000 / ETABS** | Structural analysis | Educational licenses | Simple building frame + load check |
| 5 | **ANSYS / ABAQUS** | FEA (advanced) | Academic | Bridge model, stress/fatigue |
| 6 | **PLAXIS 2D/3D** | Geotechnical | Free trial / education | Slope stability or foundation settlement |
| 7 | **HEC-RAS / HEC-HMS** | Hydraulics / hydrology | Free | Floodplain mapping, flood route |
| 8 | **EPANET / WaterCAD / WaterGEMS** | Water distribution | Free | Small water network model |
| 9 | **SWMM** | Stormwater / urban drainage | Free | City drainage design |
| 10 | **Synchro / Vistro** | Traffic simulation | Trial / paid | Signal timing & capacity |
| 11 | **Primavera P6 / MS-Project** | Scheduling | Free (P6 academic) | Construction schedule + CPM |
| 12 | **Procore / CostX / PlanSwift** | Field/cost | Trial | Estimate & QC plan |
| 13 | **QGIS / ArcGIS** | GIS / surveying | Free (QGIS) | Site mapping, analysis |
| 14 | **MATLAB / Python** | Math, data, automation | Open source (Python) | Automate analysis output, data visualization |
| 15 | **Excel** | Data / spreadsheets | Free (built in) | Costing, tables, stats, reports |

---

## Python for Civil Engineers (quick start)

Install Anaconda or use MiniConda, then:

```bash
# Core packages for engineering
pip install numpy scipy pandas matplotlib jupyter seaborn
pip install matplotlib-venn  # if needed
# Optional: openpyxl for Excel automation
```

Useful patterns:
- Solve linear equations (structural stiffness) with `numpy.linalg.solve`
- Plot shear/moment diagrams
- Fit settlement depth curves to consolidation data
- Build a simple open-channel flow calculator
- Automate report generation (Excel → PDF)

---

## Where to get free education licenses

- **AutoCAD, Civil 3D, Revit, Inventor** — Autodesk Educational Community (requires student verification)
- **STAAD.Pro, SAP2000, ETABS** — Bactcho / academic licensing (check terms)
- **HEC-RAS, HEC-HMS** — USACE free download
- **EPANET** — EPA free download
- **PLAXIS** — trial / education
- **QGIS** — Full free download
- **Python** — Open source
- **Power BI** — Free desktop version (good for data viz)

---

## Project-driven learning path

1. **Foundations** — Excel + Python + AutoCAD (plan & section)
2. **Structural** — STAAD/SAP2000 (rigid frame) + hand-check with Hibbeler
3. **Geotech** — PLAXIS model + slope stability report
4. **Hydraulics** — HEC-RAS river reach + flood mapping
5. **Transportation** — Synchro signals + capacity report
6. **Environment/Water** — EPANET network + demand analysis
7. **Construction** — Primavera P6 schedule + cost estimate
8. **Capstone** — Full set of construction documents in Revit + cost + schedule

---

## Quick setup checklist

- [ ] AutoCAD / Civil 3D installed
- [ ] STAAD.Pro or SAP2000 installed
- [ ] AutoCAD Civil 3D survey module (or MicroStation)
- [ ] Python + Jupyter installed
- [ ] Excel with Power Query (optional)
- [ ] HEC-RAS installed
- [ ] EPANET installed
- [ ] QGIS installed
- [ ] All tool documentation/local help searchable

---

> **Note:** This file is a toolkit map, not a substitute for instruction. Use education licenses responsibly and check your institution's licensing eligibility.
