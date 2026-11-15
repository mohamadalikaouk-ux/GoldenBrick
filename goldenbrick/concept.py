"""Concept-stage estimate: building programme -> structural scheme -> tool calls.

Used when the engineer only has an area, a building type and a location (no
drawings yet). The LLM only fills in a handful of enums; THIS CODE designs the
scheme with fixed rules of thumb, so the same case always gives the same
answer. Every rule is listed here so an engineer can audit or change it.
"""
from __future__ import annotations

import math

# structure: rc = reinforced-concrete frame, steel = steel portal frame
# storey: floor-to-floor height (m) | grid: column spacing (m)
# partitions: metres of internal wall per m2 of floor | tiles: tiled floors
# eaves (steel only): wall height | steel_kg_m2 (steel only) | slab_m: ground slab
BUILDING_TYPES = {
    "house":              dict(structure="rc", storey=3.0, grid=5.0, partitions=0.50, slab="hourdi", tiles=True),
    "apartment_unit":     dict(structure="rc", storey=3.0, grid=5.0, partitions=0.50, slab="hourdi", tiles=True),
    "apartment_building": dict(structure="rc", storey=3.0, grid=5.0, partitions=0.45, slab="hourdi", tiles=True),
    "guest_house":        dict(structure="rc", storey=3.0, grid=5.0, partitions=0.50, slab="hourdi", tiles=True),
    "farmhouse":          dict(structure="rc", storey=3.0, grid=5.0, partitions=0.40, slab="hourdi", tiles=True),
    "retail":             dict(structure="rc", storey=3.6, grid=6.0, partitions=0.10, slab="hourdi", tiles=True),
    "office":             dict(structure="rc", storey=3.4, grid=6.0, partitions=0.25, slab="hourdi", tiles=True),
    "clinic":             dict(structure="rc", storey=3.4, grid=6.0, partitions=0.60, slab="hourdi", tiles=True),
    "restaurant":         dict(structure="rc", storey=3.4, grid=6.0, partitions=0.25, slab="hourdi", tiles=True),
    "cafe":               dict(structure="rc", storey=3.4, grid=5.0, partitions=0.20, slab="hourdi", tiles=True),
    "school":             dict(structure="rc", storey=3.6, grid=6.0, partitions=0.40, slab="hourdi", tiles=True),
    "mixed_use":          dict(structure="rc", storey=3.4, grid=6.0, partitions=0.40, slab="hourdi", tiles=True),
    "data_center":        dict(structure="rc", storey=4.5, grid=6.0, partitions=0.20, slab="solid", tiles=True),
    "warehouse":          dict(structure="steel", eaves=8.0, steel_kg_m2=35, slab_m=0.20, pad=(1.8, 0.7), tiles=False),
    "workshop":           dict(structure="steel", eaves=6.0, steel_kg_m2=30, slab_m=0.15, pad=(1.5, 0.6), tiles=False),
    "shed":               dict(structure="steel", eaves=2.4, steel_kg_m2=15, slab_m=0.10, pad=(0.6, 0.4), tiles=False),
}
REGIONS = ("coastal", "beirut_urban", "mountain", "inland_bekaa")
SITES = ("flat", "sloped")
FACADES = ("plaster_paint", "local_stone", "glass_and_stone", "metal_cladding")


def default_floors(building_type: str, area: float) -> int:
    clamp = lambda v, lo, hi: max(lo, min(hi, v))
    rules = {
        "house": 1 if area <= 120 else 2,
        "guest_house": 1 if area <= 200 else 2,
        "retail": 1 if area <= 500 else 2,
        "restaurant": 1 if area <= 600 else 2,
        "apartment_building": clamp(round(area / 240), 2, 8),
        "office": clamp(round(area / 300), 1, 10),
        "clinic": clamp(round(area / 300), 1, 6),
        "school": clamp(round(area / 250), 1, 4),
        "mixed_use": clamp(round(area / 250), 2, 10),
        "data_center": clamp(round(area / 300), 1, 4),
    }
    return rules.get(building_type, 1)


def generate(p: dict) -> tuple[list[tuple[str, dict]], list[str], dict]:
    """Return (tool calls, assumptions, derived scheme)."""
    bt = p["building_type"]
    prof = BUILDING_TYPES[bt]
    area = float(p["gross_floor_area_m2"])
    region, site, facade = p["region"], p["site"], p["facade"]
    coastal = region == "coastal"
    grade = "C30" if coastal else "C25"
    calls: list[tuple[str, dict]] = []
    notes: list[str] = []

    def C(label, t, L, W, D, n, g=grade):
        calls.append(("add_concrete_element", {"label": f"{label} (concept)", "element_type": t, "length_m": round(L, 3),
                                               "width_m": round(W, 3), "depth_m": round(D, 3), "count": int(n),
                                               "grade": g, "rebar_kg_per_m3": None}))

    def M(label, L, H, t, openings, n):
        calls.append(("add_masonry_wall", {"label": f"{label} (concept)", "length_m": round(L, 3), "height_m": H,
                                           "thickness_cm": t, "openings_area_m2": round(openings, 2), "count": int(n)}))

    def F(label, kind, area_m2, thick=None, coats=None):
        if area_m2 > 0:
            calls.append(("add_finish", {"label": f"{label} (concept)", "finish_type": kind, "area_m2": round(area_m2, 2),
                                         "thickness_mm": thick, "coats": coats}))

    # ---- floors
    if prof["structure"] == "steel":
        floors = 1
    else:
        floors = int(p.get("floors") or default_floors(bt, area))
        if p.get("max_height_m"):
            cap = max(1, math.floor(p["max_height_m"] / prof["storey"]))
            if floors > cap:
                notes.append(f"Floors limited to {cap} by the {p['max_height_m']} m height limit.")
            floors = min(floors, cap)
    footprint = area / floors
    aspect = 2.0 if bt == "warehouse" else 1.25
    L = math.sqrt(footprint * aspect)
    W = footprint / L
    perim = 2 * (L + W)
    notes.append(f"Concept scheme: {floors} floor(s), footprint {footprint:.0f} m2 ({L:.1f} x {W:.1f} m), "
                 f"{prof['structure'].upper()} structure, concrete {grade}.")
    if coastal:
        notes.append("Coastal site: concrete raised to C30 and substructure waterproofed against salt air.")

    if prof["structure"] == "rc":
        s, h = prof["grid"], prof["storey"]
        nx, ny = max(1, round(L / s)) + 1, max(1, round(W / s)) + 1   # column lines; bays stay within ~1.5x grid
        ncol = nx * ny
        col = 0.3 if floors <= 2 else 0.4 if floors <= 4 else 0.5
        side, depth = min(1.2 + 0.3 * floors, 3.0), min(0.5 + 0.1 * floors, 1.0)
        beam_len = ny * L + nx * W
        notes.append(f"Column grid {s:.0f} m -> {ncol} columns {col*100:.0f}x{col*100:.0f} cm; "
                     f"footings {side:.1f}x{side:.1f}x{depth:.1f} m; storey height {h} m.")
        C("Isolated footings", "footing", side, side, depth, ncol)
        C("Columns", "column", col, col, h, ncol * floors)
        C("Ground tie beams 30x50", "beam", beam_len, 0.30, 0.50, 1)
        C("Ground slab", "ground_slab", L, W, 0.15, 1)
        F("DPM under ground slab", "dpm", footprint)
        if prof["slab"] == "hourdi":
            d = 0.32 if s >= 6 else 0.27
            C(f"Hourdi slabs {int(d*100)} cm", "hourdi_slab", L, W, d, floors)
        else:
            d = 0.25
            C("Solid slabs 25 cm (heavy equipment loads)", "slab", L, W, d, floors)
        # beams are cast with the slab: count only the drop below it (no double counting)
        C("Floor beams 30x60 (drop below slab)", "beam", beam_len, 0.30, 0.60 - d, floors)

        ext_area = perim * h * floors
        open_frac = 0.5 if facade == "glass_and_stone" else 0.4 if bt == "retail" else 0.2
        openings = ext_area * open_frac
        M("External walls 20 cm", perim, h, 20, openings, floors)
        part_len = footprint * prof["partitions"]
        part_gross = part_len * h * floors
        M("Internal partitions 10 cm", part_len, h, 10, part_gross * 0.15, floors)

        ext_net = ext_area - openings
        internal = 2 * part_gross * 0.85 + ext_net
        F("Internal plaster", "plaster", internal, 20)
        F("Internal paint", "paint", internal, None, 2)
        if facade == "plaster_paint":
            F("External plaster", "plaster", ext_net, 25)
            F("External paint", "paint", ext_net, None, 2)
        elif facade == "local_stone":
            F("Stone facade", "stone_cladding", ext_net)
        elif facade == "glass_and_stone":
            F("Glazed facade", "curtain_wall", openings)
            F("Stone facade", "stone_cladding", ext_net)
        else:
            F("Metal facade cladding", "metal_sheeting", ext_net)
        F("Floor screed", "screed", area, 50)
        if prof["tiles"]:
            F("Floor tiles", "tiles", area)
        F("Roof screed to falls", "screed", footprint, 50)
        F("Roof waterproofing", "waterproofing", footprint)
        windows = 0 if facade == "glass_and_stone" else openings     # glazed facades are in the curtain wall
        calls.append(("add_openings", {"label": "Doors and windows (concept)", "doors": max(1, round(area / 20)),
                                       "window_area_m2": round(windows, 1)}))
        dig = 1.0
    else:   # steel portal frame
        side, depth = prof["pad"]
        npads = 4 if bt == "shed" else max(4, math.ceil(perim / 6))
        steel = footprint * prof["steel_kg_m2"]
        slab_grade = "C30" if bt in ("warehouse", "workshop") else grade
        notes.append(f"Steel frame at {prof['steel_kg_m2']} kg/m2 -> {steel:,.0f} kg; {npads} pad footings; "
                     f"eaves height {prof['eaves']} m; {prof['slab_m']*100:.0f} cm {slab_grade} floor slab.")
        calls.append(("add_structural_steel", {"label": "Steel portal frame (concept)", "weight_kg": round(steel, 1)}))
        C("Pad footings", "footing", side, side, depth, npads)
        C("Floor slab", "ground_slab", L, W, prof["slab_m"], 1, slab_grade)
        F("DPM under floor slab", "dpm", footprint)
        F("Roof sheeting", "metal_sheeting", footprint * 1.05)
        if bt == "shed":
            F("Wall sheeting", "metal_sheeting", perim * prof["eaves"])
        else:
            M("Dado block wall 2 m", perim, 2.0, 20, 0, 1)
            if facade == "local_stone":
                F("Stone facade to dado wall", "stone_cladding", perim * 2.0)
            F("Wall sheeting above dado", "metal_sheeting", perim * (prof["eaves"] - 2.0))
        calls.append(("add_openings", {"label": "Doors (concept)", "doors": 1 if bt == "shed" else 2,
                                       "window_area_m2": 0.0}))
        dig = 0.5

    # ---- earthworks, site and region
    if region in ("mountain", "inland_bekaa"):
        dig += 0.2
        notes.append("Inland / mountain site: foundations taken 20 cm deeper for frost.")
    excavation = footprint * dig
    if site == "sloped":
        excavation += footprint * 1.5
        C("Retaining wall 30 cm, 3 m high", "wall", L + W, 0.30, 3.0, 1, "C30")
        C("Retaining wall footing", "strip_footing", L + W, 2.0, 0.5, 1)
        notes.append(f"Sloped site: {L + W:.1f} m of 3 m retaining wall and extra 1.5 m average cut.")
    if coastal:
        F("Substructure waterproofing (salt air)", "waterproofing", perim * 1.5)
    calls.append(("add_earthworks", {"label": "Excavation and backfill (concept)",
                                     "excavation_m3": round(excavation, 1), "backfill_m3": round(excavation * 0.3, 1)}))

    scheme = {**p, "floors_used": floors, "footprint_m2": round(footprint, 1), "structure": prof["structure"], "grade": grade,
              "length_m": round(L, 2), "width_m": round(W, 2),
              "storey_m": prof.get("storey") or prof.get("eaves"),
              "open_frac": (0.5 if facade == "glass_and_stone" else 0.4 if bt == "retail" else 0.2)}
    return calls, notes, scheme


# ---------------------------------------------------------------- single room
ROOM_TYPES = ("bedroom", "living_room", "kitchen", "bathroom", "office_room", "shop")
ROOM_SCOPES = ("finishing_only", "with_new_walls")


def generate_room(p: dict) -> tuple[list[tuple[str, dict]], list[str], dict]:
    """Finishing estimate for one room from its area (and optionally its sides and height)."""
    rt, area = p["room_type"], float(p["area_m2"])
    L, W = p.get("length_m"), p.get("width_m")
    if L and W:
        area = L * W
    elif L or W:
        side = L or W
        L, W = side, area / side
    else:
        L = math.sqrt(area * 1.25)
        W = area / L
    H = p.get("height_m") or 2.9
    perim = 2 * (L + W)
    door = 0.9 * 2.1
    window = {"bathroom": 0.36, "kitchen": 1.44, "shop": min(L, W) * H * 0.6}.get(rt, max(1.44, round(0.12 * area, 2)))
    wall_net = perim * H - door - window
    calls: list[tuple[str, dict]] = []

    def F(label, kind, a, thick=None, coats=None):
        if a > 0:
            calls.append(("add_finish", {"label": f"{label} (room)", "finish_type": kind, "area_m2": round(a, 2),
                                         "thickness_mm": thick, "coats": coats}))

    if p.get("scope") == "with_new_walls":
        calls.append(("add_masonry_wall", {"label": "Room walls 10 cm (room)", "length_m": round(perim, 2), "height_m": H,
                                           "thickness_cm": 10, "openings_area_m2": round(door + window, 2), "count": 1}))
    F("Floor screed", "screed", area, 50)
    F("Floor tiles", "tiles", area)
    F("Wall plaster", "plaster", wall_net, 20)
    F("Ceiling plaster", "plaster", area, 15)
    painted = wall_net
    if rt == "bathroom":
        F("Waterproofing floor + 30 cm upstand", "waterproofing", area + perim * 0.3)
        F("Wall tiles, full height", "tiles", wall_net)
        painted = 0
    elif rt == "kitchen":
        splash = perim * 0.5 * 0.6
        F("Kitchen backsplash tiles", "tiles", splash)
        painted = wall_net - splash
    F("Wall paint", "paint", painted, None, 2)
    F("Ceiling paint", "paint", area, None, 2)
    calls.append(("add_openings", {"label": "Door and window (room)", "doors": 1, "window_area_m2": round(window, 2)}))
    notes = [f"Room taken as {L:.1f} x {W:.1f} m, {H} m high ({area:.1f} m2); 1 door 0.9x2.1 m, "
             f"{window:.2f} m2 of window; walls and ceiling plastered."]
    scheme = {"room_type": rt, "area_m2": round(area, 2), "length_m": round(L, 2), "width_m": round(W, 2),
              "height_m": H, "scope": p.get("scope", "finishing_only"), "window_m2": window}
    return calls, notes, scheme


# Normal ranges per m2 of gross floor area. Outside them, the estimate is flagged.
BENCHMARKS = {
    "rc":    {"concrete_m3_per_m2": (0.30, 1.00), "rebar_kg_per_m2": (25, 110)},
    "steel": {"concrete_m3_per_m2": (0.08, 0.50), "steel_kg_per_m2": (10, 60)},
}


def benchmark_warnings(totals: dict, gross_floor_area_m2: float) -> list[str]:
    if not gross_floor_area_m2 or gross_floor_area_m2 <= 0:
        return []
    concrete = sum(v for k, v in totals.items() if k.startswith("concrete_"))
    if concrete == 0 and not totals.get("structural_steel_kg"):
        return []   # finishing-only job or site-mixed concrete: no structure to benchmark
    structure = "steel" if totals.get("structural_steel_kg") else "rc"
    b = BENCHMARKS[structure]
    out = []
    ratios = {"concrete_m3_per_m2": concrete / gross_floor_area_m2}
    if structure == "rc":
        ratios["rebar_kg_per_m2"] = totals.get("rebar_kg", 0) / gross_floor_area_m2
    else:
        ratios["steel_kg_per_m2"] = totals.get("structural_steel_kg", 0) / gross_floor_area_m2
    for k, v in ratios.items():
        lo, hi = b[k]
        if not lo <= v <= hi:
            out.append(f"{k.replace('_', ' ')} = {v:.2f} for {gross_floor_area_m2:.0f} m2 is outside the normal "
                       f"{lo}-{hi} range for a {structure.upper()} building - check the area or the elements")
    return out
