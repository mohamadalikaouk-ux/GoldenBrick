# Civil Engineering — Math & Equations Refresher

> A quick reference of the key equations and concepts you will actually use, across every civil discipline.
> Treat the "why" column as the conceptual anchor — don't rote-memorize without understanding.

---

## 1. Statics & Mechanics of Materials

### Equilibrium (2D)
- ΣFₓ = 0, ΣFᵧ = 0, ΣM = 0

### Truss analysis
- Method of Joints: solve each joint one at a time (two unknowns per joint).
- Method of Sections: cut three members, use ΣM about a point to remove two unknowns.

### Stress & strain
- σ = P/A (normal stress), τ = V/A (shear stress)
- ε = δ/L (engineering strain)
- Hooke's law: σ = E·ε, τ = G·γ

### Mohr's circle (principal stresses)
- σ₁,₂ = (σₓ + σᵧ)/2 ± √[((σₓ − σᵧ)/2)² + τₓᵧ²]

### Bending (pure moment M)
- M = E·I·(1/ρ)  (bending equation)
- Bending stress: σ = M·y/I
- Section modulus: S = I/c, σ = M/S
- Shear stress: τ = V·Q/(I·t)

### Deflection
- Δ = P·L³/(3·E·I) (cantilever, end load)
- Δ = w·L⁴/(8·E·I) (cantilever, UDL)
- Δ = 5·w·L⁴/(384·E·I) (simply supported, UDL)
- Use Macaulay's method / superposition / moment-area for more complex cases.

### Torsion
- τ = T·r/J
- θ = T·L/(G·J)  (angle of twist)
- J = polar moment of inertia

### Columns / buckling
- Euler: P_cr = π²·E·I/(K·L)²

---

## 2. Fluid Mechanics

### Continuity (incompressible)
- Q = A·V  (flow rate = area × velocity)

### Bernoulli (along a streamline, no losses)
- p/ρg + V²/2g + z = constant

### Manometry
- Δp = γ·h  (head difference × specific weight)

### Energy loss (Darcy–Weisbach)
- h_f = f·(L/D)·(V²/2g)
- f = Darcy friction factor; Re = ρVD/μ (Reynolds number)

### Open channel flow
- Manning: V = (1/n)·R^(2/3)·S^(1/2)
- Where n = Manning's roughness, R = hydraulic radius (A/P), S = slope.

### Specific energy & hydraulic jump
- E = y + V²/(2g)  (specific energy)
- Froude number: Fr = V/√(g·y)
- Hydraulic jump captures energy loss between subcritical and supercritical flow.

---

## 3. Hydrology

### Rational method (storm runoff peak)
- Q = (1/360)·C·i·A
- Where Q = peak discharge (m³/s), C = runoff coefficient, i = rainfall intensity (mm/hr), A = catchment area (ha).
- USA units: Q = (1/96)·C·i·A (Q in ft³/s, C, i in in/hr, A in acres)

### Time of concentration (Kirpich / simpler estimates)
- t_c ≈ L^0.77 / (S^0.385) (Kirpich, ft & min)
- L = longest flow path, S = slope.

### Unit hydrograph
- Q(t) = Σ [P(t−k·Δt) · UH(k·Δt)]  (superposition)

### Hydrograph components
- Rising limb, crest, recession limb (offset by storage/drainage characteristics).

---

## 4. Geotechnical Engineering

### Effective stress
- σ' = σ − u
- Where σ = total stress, u = pore water pressure.

### Consolidation (Terzaghi)
- σ_v' = σ_v0' + Δσ·(1 − n)  (one-dimensional compression)
- Settlement: ΔH = (C_c·H/(1+e₀))·log₁₀(σ₀′ + Δσ / σ₀′)
- c_v = coefficient of consolidation, time factor T_v = c_v·t/z²

### Bearing capacity (Terzaghi general)
- q_ult = c·N_c + γ·D_f·N_q + 0.5·γ·B·N_γ
- With safety factor: FS = q_ult/q_allow ≥ 3

### Slope stability (Fellenius / Bishop)
- Factor of safety: FS = ( resisting forces ) / ( driving forces )
- Creasion: infinite-slope: τ = γ·z·sin θ·cos θ, σ' = γ·z·cos²θ

### Soil classification (Atterberg)
- LL (liquid limit), PL (plastic limit), PI = LL − PL
- USCS: GW, GP, GM, GC, SW, SP, SM, SC, ML, CL, MH, CH, OH

---

## 5. Hydraulics (Open Channel & Pipe)

### Critical flow
- Fr = V/√(g·y)
- Fr < 1 → subcritical; Fr > 1 → supercritical
- Critical depth for rectangular: y_c = (q²/g)^(1/3)

### Hydraulic jump
- y₂/y₁ = 0.5·[√(1 + 8·Fr₁²) − 1]

### Hardy Cross (loop flows)
- Iterate Q on each pipe: ΔQ = −ΣQ²·n·L/D·(V²/2g) / (2·ΣQ·n·L/D·(V²/2g))
- Simplified iterative method for pipe network flows.

### Pump / turbine
- P = ρ·g·Q·H/η  (power; H = head, η = efficiency)

---

## 6. Structural / Steel & Concrete Quick Formulas

### Steel
- AISC: τ = F_y (minimum design stress); allowable stress design vs LRFD
- Net section, bearing, block shear checks.

### Concrete (ACI 318 style)
- f'c = specified compressive strength
- Flexural: M_n = A_s·f_y·(d − a/2), a = β₁·(2·c)
- Shear capacity: φV_c (per code)
- Self-weight: γ = 24 kN/m³ (concrete), 6.5–14 kN/m³ (soil)

---

## 7. Transportation Engineering

### Sight distance
- Stopping: SSD = V·t + V²/(254·(f + G))
- Where V = speed (km/h), t = perception-reaction, f = friction coefficient, G = grade.

### Horizontal curve
- Superelevation: e + f = V²/(g·R)
- Length of curve: L = (Δ/360)·2π·R

### Pavement (with AASHTOWare not memorized)
- Structural number (simplified): SN = a·D₁ + b·D₂ + c·D₃
- This is code-driven — understand the inputs, not the numbers.

---

## 8. Environmental Engineering

### Mass balance
- In − Out + Generation − Consumption = Accumulation

### First-order decay
- C = C₀·e^(−k·t)
- Half-life: t₁/₂ = ln2/k

### Darcy's law (groundwater)
- Q = K·A·(Δh/L)
- Specific discharge: v = Q/A = K·(Δh/L)

### Pumping well (Theis / drawdown)
- s = (Q/(4πT))·W(u)  (Theis)
- Where T = transmissivity, W = well function, u = r²S/(4Tt)

### BOD / DO
- Ultimate BOD: L = L₀·(1 − e^(−k·t))
- DO sag: DO = D_O₂ − (L₀ − L)·(1 − e^(−k_d·t))... use Streeter–Pelz equation.

---

## 9. Construction

### CPM / PERT
- ES, EF, LS, LF; Floats: FF = LS − ES = LF − EF
- Critical path = longest path; total float = 0 on critical path.

### Earnest Value Management (EVM)
- EV = % complete × BAC
- PV = budgeted cost of work scheduled
- AC = actual cost
- SV = EV − PV, CV = EV − AC
- SPI = EV/PV, CPI = EV/AC
- EAC = BAC/CPI (at completion estimate)

### Concrete mix design (ACI)
- Absolute volume method: Σ(v_i / (G_i·γ_w)) = 1
- Where v = volume, G = specific gravity, γ_w = unit weight of water (62.4 lb/ft³ or 9.81 kN/m³)

---

## 10. Quick "cheat sheet" of units & constants

| Quantity | SI | US |
|---|---|---|
| Water unit weight | 9.81 kN/m³ | 62.4 lb/ft³ |
| Concrete unit weight | 24 kN/m³ | ~150 lb/ft³ |
| Steel unit weight | 78.5 kN/m³ | ~490 lb/ft³ |
| Earth unit weight | 18–22 kN/m³ | 90–120 pcf |
| g | 9.81 m/s² | 32.2 ft/s² |
| Water density | 1000 kg/m³ | 1.94 slugs/ft³ |

**Key conversions:**
- 1 psi = 6.895 kPa
- 1 ft ≈ 0.3048 m
- 1 m³ ≈ 35.3 ft³
- 1 L/s ≈ 3.6 m³/hr

---

> **Remember:** Learn the *meaning* of each term, not just the formula. Civil engineering is about modeling real behavior — equations are tools, not ends.
