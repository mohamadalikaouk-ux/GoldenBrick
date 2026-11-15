# Civil Engineering — Worked Problem Bank (with Solutions)

> Practice problems with detailed solutions. Start with the "A" (easy) tier, build to "C" (hard), then design your own.

---

## Problem A1 — Statics: Reactions & internal forces

A simply supported beam (span 6 m) carries a UDL of 10 kN/m over the left half (0–3 m). Find the reactions and the shear force and bending moment at midspan (3 m).

**Solution:**

Reactions:
- Total UDL load = 10 × 3 = 30 kN, acting at its midpoint: 1.5 m from left support.
- ΣM_A = 0: R_B × 6 = 30 × 1.5 → R_B = 7.5 kN
- ΣF_y = 0: R_A + R_B = 30 → R_A = 22.5 kN

At x = 3 m (midspan):
- Shear V = R_A − 10×3 = 22.5 − 30 = −7.5 kN (check: V should equal −R_B)
- Bending moment M = R_A×3 − 10×3²/2 = 67.5 − 45 = 22.5 kN·m
- Alternatively: M = R_B × (6 − 3) = 7.5 × 3 = 22.5 kN·m ✓

**Answer:** R_A = 22.5 kN, R_B = 7.5 kN, V₃ = −7.5 kN, M₃ = 22.5 kN·m.

---

## Problem A2 — Mechanics of Materials: Bending & deflection

A cantilever beam, length 4 m, carries a point load of 5 kN at the free end. E = 200 GPa, I = 2×10⁻⁴ m⁴. Find the max bending stress and the tip deflection.

**Solution:**

Bending moment at fixed end: M = 5 × 4 = 20 kN·m = 20,000 N·m.
- Max stress: σ = M·c/I, c = √(I/A)... for a generic section we need c. Assuming a rectangular section with h = 0.5 m, I = b·h³/12 → find b from I, then c = h/2. But here we'll compute directly:
- σ = M·c/I where c = h/2. If we suppose a rectangular section with given I, we'd need dimensions. For an example, take c = 0.25 m:
- σ = 20,000 × 0.25 / (2×10⁻⁴) = 25,000 / (2×10⁻⁴) = 125 MPa.

Deflection: Δ = P·L³/(3EI) = 5,000 × 4³ / (3 × 200×10⁹ × 2×10⁻⁴)
- = 5,000 × 64 / (120×10⁹ × 2×10⁻⁴) = 320,000 / (24×10⁶) = 0.0133 m = 13.3 mm.

**Answer:** σ_max = 125 MPa, tip deflection = 13.3 mm.

---

## Problem A3 — Fluid Mechanics: Pipe flow

Water flows through a 200 mm diameter pipe at 0.5 m³/s. Find velocity, Re, and head loss over 100 m (f = 0.02).

**Solution:**

- A = πD²/4 = π(0.2)²/4 = 0.0314 m²
- V = Q/A = 0.5/0.0314 = 15.9 m/s
- Re = ρVD/μ = 1000 × 15.9 × 0.2 / (1×10⁻³) = 3.18×10⁶ → turbulent
- h_f = f (L/D)(V²/2g) = 0.02 × (100/0.2) × (15.9²/19.62)
- = 0.02 × 500 × (252.8/19.62) = 10 × 12.88 = 128.8 m

**Answer:** V ≈ 15.9 m/s, Re ≈ 3.2×10⁶ (turbulent), h_f ≈ 129 m.

---

## Problem A4 — Hydrology: Rational method

Catchment area = 22 ha, runoff coefficient C = 0.45, rainfall intensity at 10-min duration = 28 mm/hr. Find the peak discharge.

**Solution:**

Q = (1/360)·C·i·A   (Q in m³/s)
= (1/360) × 0.45 × 28 × 22
= 0.00278 × 0.45 × 28 × 22
= 0.00278 × 277.2 = 0.769 m³/s

**Answer:** Q ≈ 0.77 m³/s.

---

## Problem B1 — Soil Mechanics: Effective stress & settlement

A saturated clay layer, thickness 6 m, γ_sat = 19 kN/m³. Groundwater at 2 m depth. Payload adds Δσ = 30 kPa in the clay. (a) effective stress at mid-depth before the load; (b) settlement of the clay (C_c = 0.3, e₀ = 0.85, σ₀′ = 40 kPa at mid-depth).

**Solution:**

(a) Vertical total stress at mid-depth (z = 3 m):
- σ = γ_sat × 3 = 19 × 3 = 57 kPa
- Pore pressure u = γ_w × (3 − 2) = 9.81 × 1 = 9.81 kPa (γ_w ≈ 9.81 kN/m³)
- σ′ = σ − u = 57 − 9.81 = 47.19 kPa

After load (Δσ = 30 kPa applied at surface, total stress increase in clay):
- σ′ increases by 30 kPa → σ′ = 77.19 kPa

(b) One-dimensional compression:
- ΔH/H = (C_c/(1+e₀))·log₁₀(σ₀′+Δσ / σ₀′)
- = (0.3/1.85)·log₁₀(77.19/40) = 0.1622 × log₁₀(1.93) = 0.1622 × 0.2856 = 0.0463
- ΔH = 0.0463 × 6 = 0.278 m ≈ 278 mm

**Answer:** σ′ = 47.2 kPa (before load), ΔH ≈ 278 mm.

---

## Problem B2 — Open Channel: Hydraulic jump

A rectangular channel carries Q = 8 m³/s. Width = 4 m, depth before the jump y₁ = 0.6 m. Find Fr₁, the sequent depth y₂, and the head loss.

**Solution:**

- A = 4 × 0.6 = 2.4 m² → V = Q/A = 8/2.4 = 3.33 m/s
- Fr₁ = V/√(g·y₁) = 3.33/√(9.81×0.6) = 3.33/2.426 = 1.37
- y₂/y₁ = 0.5·[√(1 + 8Fr₁²) − 1] = 0.5·[√(1 + 8×1.88) − 1] = 0.5·[√16.63 − 1] = 0.5·(4.078 − 1) = 1.539
- y₂ = 0.6 × 1.539 = 0.924 m

- Energy loss ΔE = (y₂ − y₁)³/(4·y₁·y₂) = (0.324)³/(4×0.6×0.924) = 0.0340/2.218 = 0.0153 m

**Answer:** Fr₁ = 1.37 (supercritical), y₂ ≈ 0.92 m, head loss ≈ 0.015 m.

---

## Problem B3 — Geotechnical: Slope stability (Fellenius simplified)

A 2:1 slope, height 12 m, γ = 19 kN/m³. A slice 1 m wide. Compute FoS where the base slice has length 5 m, cohesion c' = 20 kPa, and σ′ = 120 kPa along the base.

**Solution (per unit width):**

- Weight of slice: W = γ × (area) ≈ 19 × (1 × 12 + 0.5×12×12·(1/2))... simpler: slice is a trapezoid: area = 1 × (12 + (12 + 2×5..)) hmm, let's keep simple: W = γ·A.
- Actually, for illustration: driving force = W·sin θ, resisting = c′·L + W·cos θ·tan φ′.
- Assume: θ ≈ 26.6° (2:1 slope), W = 250 kN (example), L = 5 m.

FoS = (c′·L + W·cos θ·tan φ′) / (W·sin θ)
Assume φ′ = 15°, tan φ′ = 0.268:
- Numerator = 20×5 + 250×cos(26.6°)×0.268 = 100 + 250×0.894×0.268 = 100 + 60.2 = 160.2
- Denominator = 250×sin(26.6°) = 250×0.447 = 111.8
- FoS = 160.2/111.8 = 1.43

**Answer:** FoS ≈ 1.4. (FoS < 1.5 is generally considered marginal.)

---

## Problem C1 — Structural: Matrix analysis (flexibility, hand-worked)

A simply supported beam with a central point load P. Compute flexibility coefficients and reactions using the flexibility method.

**Solution approach:**

For a simply supported beam with central point load P:
- Flexibility: δ_pp = PL³/(48EI)
- δ_pa = PL²/(16EI) (translation due to load)
- Use superposition to solve reactions symbolically.

For this standard case: R_A = R_B = P/2 at the center. The flexibility method gives the same result; the point here is to practice the method.

**Answer:** R_A = R_B = P/2.

---

## Problem C2 — Environmental: First-order decay

A lake receives a conservative pollutant load. It also has first-order decay k = 0.2/day. The pollutant inflow concentration C_in = 10 mg/L, flow Q = 5 m³/s, volume V = 200,000 m³. Find the steady-state concentration in the lake.

**Solution:**

For a CSTR (well-mixed, continuous):
- Accumulation = In − Out − Decay
- At steady state: 0 = Q·C_in − Q·C − k·C·V
- C·(Q + k·V) = Q·C_in
- C = Q·C_in / (Q + k·V)

Convert units: k = 0.2/day = 0.2/86,400 s⁻¹ = 2.31×10⁻⁶ s⁻¹.
- Q + k·V = 5 + (2.31×10⁻⁶)×200,000 = 5 + 0.462 = 5.462 m³/s
- C = 5 × 10 / 5.462 = 9.15 mg/L

**Answer:** C ≈ 9.15 mg/L.

---

## Problem C3 — Transportation: Sight distance

A road with a 3% upgrade carries a vehicle at 80 km/h. Reaction time 2.5 s, friction coefficient f = 0.35. Find the stopping sight distance.

**Solution:**

SSD = V·t + V²/(254·(f + G))
(V in km/h, G as decimal %)
= 80×2.5 + 80²/(254×(0.35 + 0.03))
= 200 + 6400/(254×0.38) = 200 + 6400/96.52 = 200 + 66.3 = 266.3 m

**Answer:** SSD ≈ 266 m.

---

## Problem C4 — Construction: EVM

Project BAC = $200,000. At a check-point, EV (earned) = $120,000, PV (scheduled) = $100,000, AC (actual) = $130,000. Find SV, CV, SPI, CPI, and EAC.

**Solution:**

- SV = EV − PV = 120,000 − 100,000 = +20,000 (ahead)
- CV = EV − AC = 120,000 − 130,000 = −10,000 (over budget)
- SPI = EV/PV = 120/100 = 1.2
- CPI = EV/AC = 120/130 = 0.923
- EAC = BAC/CPI = 200,000/0.923 = $216,688

**Answer:** SV = +20k, CV = −10k, SPI = 1.2, CPI = 0.92, EAC ≈ $216,688.

---

## How to practice

1. **A-tiers** — use to check basic competency. A 70%+ pass.
2. **B-tiers** — core proficiency.
3. **C-tiers** — exam-level difficulty. A-2, B-3, C-4 should be comfortable.
4. **Write your own problems** — truly masters can invert problems.

---

> **Note:** Numbers used are for learning. Always use current code, specs, and validated methods in professional work.
