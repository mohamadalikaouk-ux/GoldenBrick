# Civil Engineering — Roadmap & Knowledge Base

> A complete, structured guide to the courses, concepts, tools, and references needed to become a great civil engineer.
> Use this as a study roadmap, curriculum outline, or self-learners' compass.

---

## 1. Core Foundations (the "math & science" layer)

Every civil engineer must be fluent in these before specializing.

| Subject | What to learn | Why it matters |
|---|---|---|
| **Calculus I–III** | Limits, derivatives, integrals, multivariable calculus, series | Modeling change, heat/flow, structural load variation |
| **Differential Equations** | ODEs (first/second order, systems), PDEs intro (Laplace, diffusion) | Heat transfer, vibrations, fluid dynamics |
| **Linear Algebra** | Vectors, matrices, eigenvalues, vector spaces | Statically determinate/indeterminate systems, structural analysis |
| **Statistics & Probability** | Descriptive stats, distributions, regression, hypothesis testing, uncertainty | Material properties vary; design codes use probabilistic methods |
| **Physics** | Mechanics (statics/dynamics), thermodynamics, waves, electricity | Fundamental behavior of forces, materials, fluids |
| **Chemistry** | Stoichiometry, solutions, corrosion, materials | Concrete/steel behavior, environmental processes |
| **Geology / Geotechnical** | Rock/mineral ID, earth structure, soils, plate tectonics | Ground is the foundation for every structure |

---

## 2. The Seven Core Disciplines

### A. Structural Engineering
**Focus:** Load paths, forces, material behavior, structural analysis & design.
**Courses:** Statics, Dynamics, Mechanics of Materials, Structural Analysis, Concrete Design, Steel Design, Earthquake Engineering, Timoshenko beam theory.
**Key concepts:** Free-body diagrams, equilibrium, shear/moment diagrams, deflection, buckling, stress-strain, fatigue, moment redistribution.
**Reference books:**  
- *Structural Analysis* — Hibbeler / Meriam & Kraige  
- *Design of Steel Structures* — Salmon & Johnson  
- *Reinforced Concrete* — McCormac  
- *Advanced Mechanics of Materials* — Boresi & Sidebottom  

**Software:** STAAD.Pro, SAP2000, ETABS, MIDAS, Robot Structural Analysis, ANSYS.

---

### B. Geotechnical Engineering
**Focus:** Soil/rock behavior, foundations, earth retention, slopes.
**Courses:** Introductory Geotechnology, Soil Mechanics, Foundation Engineering, Earth Retaining Structures, Geotechnical Investigation.
**Key concepts:** Atterberg limits, effective stress, consolidation (Terzaghi), bearing capacity, slope stability, earth pressure (Rankine/Coulomb), permeability, seepage.
**Reference books:**  
- *Principles of Geotechnical Engineering* — Das  
- *Soil Mechanics* — Terzaghi & Peck / Budhu  
- *Foundation Analysis* — Bowles  

**Software:** PLAXIS 2D/3D, GeoStudio, ABAQUS (geotech modules).

---

### C. Transportation Engineering
**Focus:** Roads, highways, airports, traffic, railroads.
**Courses:** Highway Engineering, Traffic Engineering, Geomatics/Surveying, Highway Materials, Pavement Engineering.
**Key concepts:** Traffic flow theory, stopping sight distance, horizontal/vertical alignment, pavement design (AACME/ARS, mechanistic), Intersection design, signal timing, highway capacity.
**Reference books:**  
- *Traffic Engineering* — Roess, Prassas, McClafferty  
- *Pavement Analysis and Design* — Huang  
- *Highway Engineering* — Yellow표지 / Garber & Hoel  

**Software:** Synchro, Vistro, Microcosm, AIMSUN, HDM, HEC-RAS (river/hydraulics).

---

### D. Environmental Engineering
**Focus:** Water, air, waste, pollution control, sustainability.
**Courses:** Introduction to Environmental Engineering, Water Quality, Wastewater Treatment, Air Pollution Control, Solid Waste Management, Environmental Law & Policy.
**Key concepts:** Mass/energy balance, Fick's law (diffusion), reaction kinetics, LCA (life cycle assessment), EPA/CEQA regs, sustainability, carbon footprint.
**Reference books:**  
- *Environmental Engineering* — Davis & Cornwell  
- *Water Resources Engineering* — Chaterjee/Stoecker  
- *Air Pollution Control* — Wark & Warner  

**Software:** EPA SWMM, EPANET (water distribution), AERSCREEN/Screening; GIS/QGIS for spatial analysis.

---

### E. Water Resources / Hydrologic Engineering
**Focus:** Rainfall-runoff, rivers, floods, dams, irrigation, hydrology.
**Courses:** Hydrology, Hydraulics, Fluid Mechanics, Open Channel Flow, Groundwater, Irrigation & Drainage.
**Key concepts:** Continuity/energy/momentum in open channels, Manning equation, Hardy Cross (loop flows), unit hydrograph, Rational formula, design storms, flood routing, groundwater flow (Dupuit, Laplace).
**Reference books:**  
- *Open Channel Hydraulics* — Chow  
- *Engineering Hydrology* — Lal / Singh  
- *Fundamentals of Fluid Mechanics* — Munson  

**Software:** HEC-RAS, HEC-HMS, MIKE, SWMM, WaterCAD/WaterGEMS, EPANET.

---

### F. Construction Engineering & Management
**Focus:** Planning, scheduling, cost, safety, project delivery.
**Courses:** Construction Methods, Project Management, Construction Estimating, Safety (OSHA), Contracts & Procurement, Logistics.
**Key concepts:** CPM/PERT scheduling, critical path, earned value management, cost indexing, risk analysis, BIM (building information modeling), Lean construction.
**Reference books:**  
- *Construction Planning and Management* — Hadley  
- *Project Management* — PMBOK (PMI)  
- *Construction Management* — Chemring / Wani  

**Software:** Primavera P6, MS-Project, Procore, Autodesk BIM 360, CostX, PlanSwift.

---

### G. Materials Engineering
**Focus:** Concrete, asphalt, steel, wood, composites, geosynthetics.
**Courses:** Materials of Construction, Concrete Technology, Geotechnology (overlap), Polymer/Asphalt Technology.
**Key concepts:** Compressive/tensile strength, creep & shrinkage, workability (slump), mix design (ACI), durability (chloride ingress, sulfate attack), asphalt mixing & rutting, wood fasteners.
**Reference books:**  
- *Properties of Concrete* — Abrams & Neville  
- *Concrete Technology* — M.S. Subranani  
- *Asphalt Technology* — Nicholas & Davis  

---

## 3. Software & Tools (tool belt)

| Category | Tools | What you use them for |
|---|---|---|
| **Drafting / CAD** | AutoCAD, Civil 3D, MicroStation, Revit | 2D/3D design, BIM, documentation |
| **Structural analysis** | STAAD.Pro, SAP2000, ETABS, ROBOT, ANSYS, ABAQUS | Load modeling, member design, SPF |
| **Geotechnical** | PLAXIS, GeoStudio, LS-DYNA (geotech) | Site modeling, stability analysis |
| **Hydraulics / Water** | HEC-RAS, HEC-HMS, EPANET, WaterCAD, MIKE | Open-channel flow, flood routing, water distribution |
| **Transportation** | Synchro, Vistro, Microcosm, AIMSUN, HDM | Traffic ops, signal timing, highway planning |
| **Construction** | Primavera P6, MS-Project, Procore, BIM 360, CostX | Scheduling, cost, field management |
| **Math / data** | MATLAB, Python (NumPy/SciPy/pandas), R, Excel | Solving equations, data analysis, automation |
| **GIS / surveying** | QGIS, ArcGIS, AutoCAD Civil 3D (survey modules) | Spatial data, mapping, land development |
| **Presentation / reporting** | LaTeX, MATLAB, PowerPoint, Excel | Thesis, reports, papers |

**Suggested learning order:** AutoCAD → Civil 3D → Revit → STAAD/SAP2000 → HEC-RAS/EPANET → Primavera P6 → Python.

---

## 4. Practical Skills (how to think, not just calculate)

1. **Blueprint reading** — plan sets, sections, elevations, schedules, dimensions.
2. **Surveying** — total station, levels, GPS/RTK, setting out, contours, stakes.
3. **Site observation & quality control** — concrete slump, compaction, non-destructive testing.
4. **Project management & contracts** — cost control, risk, safety, change orders.
5. **Communication** — report writing, oral presentation, site reporting.
6. **Ethics & safety** — professional codes, OSHA, construction safety.
7. **Sustainability** — LEED, low-carbon concrete, material reuse, environmental impact assessment.
8. **CAD/BIM workflow** — linking designs to construction documents, clash detection.

---

## 5. Professional Licensure (to become a PE)

- **Study for FE (Fundamentals of Engineering) exam** — usually taken in final year or after graduation.
- **Gain engineering experience** — typically 4 years (varies by jurisdiction).
- **Pass PE (Principles and Practice of Engineering) exam** — specialization subject.
- **Register as a Professional Engineer** — state/province board.
- **Join societies:** ASCE (American Society of Civil Engineers), ACS, ICE (UK), CIHT (UK), RICS; join local chapters.

---

## 6. Year-by-Year Roadmap (undergraduate)

| Year | Focus | Courses / skills to target |
|---|---|---|
| **1** | Foundations | Calc I–II, Physics, Chem, intro to engineering, programming basics |
| **2** | Math & mechanics | Calc III, ODE, Linear Algebra, Statics & Dynamics, intro to Geo |
| **3** | Core civil | Mech of Materials, Structural Analysis, Fluid Mechanics, Surveying, Environmental, Materials |
| **4** | Specialize | 2–3 civil electives (structural/geo/transport/env), software labs, design project |
| **5** | Capstone | Design team project, senior design, costing, presentations, FE exam prep |

---

## 7. Projects to Build (practice makes perfect)

- **Tower/bridge model** — 3D design + physical stress testing (CAD + FEA).
- **Residential house design** — full set of construction documents in Revit/AutoCAD + cost estimate.
- **Site layout & earthwork** — Civil 3D grading, quantity take-off, mass haul diagram.
- **Hydrology model** — HEC-RAS flood plain mapping of a local river.
- **Water distribution network** — EPANET model of a small municipal system.
- **Traffic signal timing plan** — Synchro/Vistro microsimulation + capacity analysis.
- **Geotechnical report** — site investigation, borehole logs, bearing capacity report.
- **Sustainability case study** — LCA of a building material or LEED pre-design assessment.

---

## 8. Resource List (books, courses, videos, sites)

### Online courses (free/paid)
- **MIT OpenCourseWare** — courses 1.017, 1.050, 1.010, 1.012 (structural, geo, hydrology)
- **Coursera:** "Introduction to Civil Engineering" (various unis), "Structures" specializations, "GIS" (UC Davis)
- **edX:** "Introduction to Civil and Environmental Engineering"
- **NPTEL** — Indian engineering courses (free audit)
- **Khan Academy** — calculus, physics, stats (foundational)
- **Vertabelo / DataCamp** — data analytics/python for engineers

### Video channels
- **The Efficient Engineer** — FEA & structural analysis intuition
- **The Efficient Engineer (Khan?)** — same channel, great for mechanics & FEA
- **Dr. Civilian / Civil Engg videos** — general civil
- **Autodesk / Trimble / Bentley** — software tutorials
- **ASCE, ICE, CIHT** — conferences, talks, webinars

### Books (prioritized)
- **Structural:** *Structural Analysis* (Hibbeler), *Design of Steel Structures* (Salmon), *Reinforced Concrete* (McCormac)
- **Geotech:** *Principles of Geotechnical Engineering* (Das), *Soil Mechanics* (Budhu)
- **Transport:** *Traffic Engineering* (Roess), *Highway Engineering* (Russian/Pennsylvania editions)
- **Environmental:** *Environmental Engineering* (Davis & Cornwell), *Water Resources* (Chaterjee)
- **Hydraulics:** *Open Channel Hydraulics* (Chow), *Fluid Mechanics* (Munson)
- **Construction:** *Construction Planning & Management* (Hadley), *PMBOK* (PMI)
- **Materials:** *Properties of Concrete* (Neville), *Concrete Technology* (Subranani)

### Websites & databases
- **ASCE.org** — codes, journals, career
- **IEEE Xplore, ScienceDirect, JSTOR** — research papers
- **USACE (usace.army.mil)** — manuals, projects
- **FHWA manuals** — highway design
- **EPA.gov** — environmental regs, SWMM/EPANET
- **GeoStudio/PLAXIS docs** — geotechnical reference
- **Wikipedia / Wikipedia articles** — quick orientation (verify with primary sources)
- **NSF/NDEA** — equipment grants (civil research)

---

## 9. Mini "checklist" to stay on track

- [ ] Calc I–III, Linear Algebra, ODE, Stats
- [ ] Statics, Dynamics, Mech of Materials
- [ ] First software: AutoCAD (basic) + Excel proficiency
- [ ] Staad/SAP2000 (or equivalent) for a small frame
- [ ] A survey exercise completed in the field
- [ ] One hydrological or hydraulic model (HEC-RAS/EPANET)
- [ ] One construction documents set (house/bridge)
- [ ] FE exam attempted
- [ ] ASCE/professional society membership
- [ ] Capstone or team design project delivered

---

> **How to use this file:** Read it as a curriculum map. Pick one block at a time, complete the referenced courses, install the software, and build the projects. Files in this folder (or a `course_materials` subfolder) can hold the actual course notes, exercise sheets, and project outputs.
