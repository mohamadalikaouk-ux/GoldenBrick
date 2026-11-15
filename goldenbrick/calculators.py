"""Deterministic quantity take-off formulas.

The LLM never does arithmetic. It extracts elements (dimensions, counts, grades)
and these pure functions turn them into material quantities. Every constant is
named here so an engineer can audit and change it.

Convention for concrete elements: length_m and width_m are PLAN dimensions,
depth_m is always the VERTICAL dimension (footing depth, slab thickness,
beam depth, column height, wall height).
"""
from __future__ import annotations

# ---------------------------------------------------------------- constants
CEMENT_DENSITY = 1440.0        # kg/m3, loose
CEMENT_BAG_KG = 50.0
ADHESIVE_BAG_KG = 25.0
DRY_FACTOR_CONCRETE = 1.54     # dry volume / wet volume
DRY_FACTOR_MORTAR = 1.33       # masonry mortar, plaster, screed

# nominal mixes, cement : sand : gravel
CONCRETE_MIXES = {
    "C15": (1, 3, 6),
    "C20": (1, 2, 4),
    "C25": (1, 1.5, 3),
    "C30": (1, 1, 2),
}
MORTAR_MIX = (1, 4)            # cement : sand for mortar, plaster, screed

WASTE = {
    "concrete": 0.05,
    "rebar": 0.05,
    "blocks": 0.05,
    "mortar": 0.10,
    "tiles": 0.10,
    "paint": 0.05,
    "waterproofing": 0.15,     # overlaps
    "dpm": 0.10,               # overlaps
}

# typical reinforcement ratios (kg steel per m3 concrete) used when the
# engineer gives no design value - always surfaced as an assumption
DEFAULT_REBAR_KG_PER_M3 = {
    "footing": 90,
    "strip_footing": 70,
    "column": 180,
    "beam": 150,
    "slab": 100,
    "hourdi_slab": 100,        # per m3 of rib + topping concrete
    "ground_slab": 40,
    "wall": 100,
    "blinding": 0,
}

# Hourdi (ribbed) slab, the Lebanese standard: 40x20 cm hollow hourdi blocks,
# 10 cm ribs at 50 cm centres, 7 cm concrete topping.
# total slab depth (m) -> hourdi block height (cm)
HOURDI_DEPTHS = {0.24: 17, 0.27: 20, 0.32: 25}
HOURDI_TOPPING_M = 0.07
HOURDI_RIB_WIDTH_M = 0.10
HOURDI_RIB_SPACING_M = 0.50
HOURDI_BLOCKS_PER_M2 = 1 / (HOURDI_RIB_SPACING_M * 0.20)   # 10 blocks per m2

STRUCTURAL_STEEL_CONNECTIONS = 0.05   # bolts, plates, welds
STONE_MORTAR_BED_M = 0.03             # stone cladding set on 3 cm mortar

# Normal ranges for one element. Outside them the value is accepted but flagged,
# because it is usually a typo or false data (e.g. a 2 m thick slab).
PLAUSIBLE = {   # element_type: {dimension: (min, max)} in metres
    "footing":       {"length_m": (0.6, 6), "width_m": (0.6, 6), "depth_m": (0.3, 2.0)},
    "strip_footing": {"width_m": (0.3, 4), "depth_m": (0.25, 1.5)},
    "column":        {"length_m": (0.2, 1.5), "width_m": (0.2, 1.5), "depth_m": (2.0, 10)},
    "beam":          {"width_m": (0.15, 1.0), "depth_m": (0.15, 2.0), "length_m": (1, 400)},   # depth may be drop below slab
    "slab":          {"depth_m": (0.10, 0.45)},
    "hourdi_slab":   {"depth_m": (0.24, 0.32)},
    "ground_slab":   {"depth_m": (0.08, 0.40)},
    "wall":          {"width_m": (0.15, 1.0), "depth_m": (0.5, 12)},
    "blinding":      {"depth_m": (0.05, 0.20)},
}
BINDING_WIRE_KG_PER_TON_REBAR = 10.0

BLOCKS_PER_M2 = 12.5           # 40 x 20 cm face incl. joints
MORTAR_JOINT_M_PER_M2 = 7.5    # 5 m bed + 2.5 m head joints per m2 of wall
MORTAR_JOINT_THICKNESS_M = 0.01

TILE_ADHESIVE_KG_PER_M2 = 5.0
GROUT_KG_PER_M2 = 0.5
PAINT_COVERAGE_M2_PER_L = 10.0  # per coat
PRIMER_COVERAGE_M2_PER_L = 12.0

CONCRETE_ELEMENT_TYPES = list(DEFAULT_REBAR_KG_PER_M3)
BLOCK_THICKNESSES_CM = (10, 15, 20)
FINISH_TYPES = ("plaster", "screed", "tiles", "paint", "waterproofing", "dpm",
                "stone_cladding", "metal_sheeting", "curtain_wall")

# ---------------------------------------------------------------- catalog
# key -> (display name, unit, category). Keys are stable: prices and evals use them.
MATERIALS = {
    "concrete_C15_m3": ("Ready-mix concrete C15", "m3", "Concrete"),
    "concrete_C20_m3": ("Ready-mix concrete C20", "m3", "Concrete"),
    "concrete_C25_m3": ("Ready-mix concrete C25", "m3", "Concrete"),
    "concrete_C30_m3": ("Ready-mix concrete C30", "m3", "Concrete"),
    "cement_bags": ("Portland cement (50 kg bags)", "bag", "Binders & aggregates"),
    "sand_m3": ("Sand", "m3", "Binders & aggregates"),
    "gravel_m3": ("Gravel / aggregate", "m3", "Binders & aggregates"),
    "rebar_kg": ("Reinforcement steel", "kg", "Steel"),
    "binding_wire_kg": ("Binding wire", "kg", "Steel"),
    "formwork_m2": ("Formwork (contact area)", "m2", "Formwork"),
    "block_10_pcs": ("Hollow concrete block 10 cm", "pcs", "Masonry"),
    "block_15_pcs": ("Hollow concrete block 15 cm", "pcs", "Masonry"),
    "block_20_pcs": ("Hollow concrete block 20 cm", "pcs", "Masonry"),
    "tiles_m2": ("Floor / wall tiles", "m2", "Finishes"),
    "tile_adhesive_bags": ("Tile adhesive (25 kg bags)", "bag", "Finishes"),
    "grout_kg": ("Tile grout", "kg", "Finishes"),
    "paint_l": ("Paint", "L", "Finishes"),
    "primer_l": ("Primer", "L", "Finishes"),
    "waterproofing_m2": ("Waterproofing membrane", "m2", "Waterproofing"),
    "dpm_m2": ("Polyethylene sheet (DPM)", "m2", "Waterproofing"),
    "hourdi_block_17_pcs": ("Hourdi slab block 17 cm", "pcs", "Masonry"),
    "hourdi_block_20_pcs": ("Hourdi slab block 20 cm", "pcs", "Masonry"),
    "hourdi_block_25_pcs": ("Hourdi slab block 25 cm", "pcs", "Masonry"),
    "structural_steel_kg": ("Structural steel (sections, incl. connections)", "kg", "Steel"),
    "stone_cladding_m2": ("Local stone cladding", "m2", "Facade"),
    "metal_sheeting_m2": ("Metal roof / wall sheeting", "m2", "Facade"),
    "curtain_wall_m2": ("Glass curtain wall / glazing", "m2", "Facade"),
    "excavation_m3": ("Excavation", "m3", "Earthworks"),
    "backfill_m3": ("Backfill (compacted)", "m3", "Earthworks"),
    "door_pcs": ("Door (supply, with frame)", "pcs", "Openings"),
    "window_m2": ("Aluminium window, double glazed", "m2", "Openings"),
}

# discrete items get rounded UP when ordering
DISCRETE = {"cement_bags", "tile_adhesive_bags", "block_10_pcs", "block_15_pcs", "block_20_pcs",
            "hourdi_block_17_pcs", "hourdi_block_20_pcs", "hourdi_block_25_pcs", "door_pcs"}

# Categories whose price depends on the client's chosen quality level.
QUALITY_TIERED_CATEGORIES = {"Finishes", "Facade", "Openings"}
QUALITY_MULTIPLIER = {"economy": 0.7, "standard": 1.0, "premium": 1.6}


class TakeoffError(ValueError):
    """Bad input the agent should correct (returned to it as a tool error)."""


def _positive(**vals: float) -> None:
    for k, v in vals.items():
        if v is None or v <= 0:
            raise TakeoffError(f"{k} must be > 0 (got {v})")


def _add(out: dict, key: str, qty: float) -> None:
    if qty:
        out[key] = out.get(key, 0.0) + qty


def _mortar_materials(wet_m3: float, out: dict) -> None:
    """Cement + sand for a wet volume of 1:4 mortar, incl. waste."""
    dry = wet_m3 * DRY_FACTOR_MORTAR * (1 + WASTE["mortar"])
    c, s = MORTAR_MIX
    parts = c + s
    _add(out, "cement_bags", dry * c / parts * CEMENT_DENSITY / CEMENT_BAG_KG)
    _add(out, "sand_m3", dry * s / parts)


# ---------------------------------------------------------------- concrete
def _hourdi_block_cm(depth_m: float) -> int:
    for d, cm in HOURDI_DEPTHS.items():
        if abs(depth_m - d) < 0.005:
            return cm
    raise TakeoffError(f"hourdi_slab depth_m must be one of {list(HOURDI_DEPTHS)} (block + 7 cm topping)")


def concrete_volume(element_type: str, length_m: float, width_m: float, depth_m: float, count: int) -> float:
    if element_type == "hourdi_slab":
        block_h = _hourdi_block_cm(depth_m) / 100
        per_m2 = HOURDI_TOPPING_M + HOURDI_RIB_WIDTH_M * block_h / HOURDI_RIB_SPACING_M
        return length_m * width_m * per_m2 * count
    return length_m * width_m * depth_m * count


def plausibility_warnings(element_type: str, length_m: float, width_m: float, depth_m: float) -> list[str]:
    dims = {"length_m": length_m, "width_m": width_m, "depth_m": depth_m}
    out = []
    for dim, (lo, hi) in PLAUSIBLE.get(element_type, {}).items():
        v = dims[dim]
        if not lo <= v <= hi:
            out.append(f"{element_type} {dim}={v} is outside the normal range {lo}-{hi} m")
    return out


def formwork_area(element_type: str, L: float, W: float, D: float, count: int) -> float:
    if element_type in ("footing", "column"):
        per = 2 * (L + W) * D                  # four sides
    elif element_type == "strip_footing":
        per = 2 * L * D                        # two long sides
    elif element_type == "beam":
        per = (W + 2 * D) * L                  # soffit + two sides
    elif element_type in ("slab", "hourdi_slab"):
        per = L * W + 2 * (L + W) * D          # soffit + edges
    elif element_type == "ground_slab":
        per = 2 * (L + W) * D                  # edges only, cast on ground
    elif element_type == "wall":
        per = 2 * L * D                        # both faces
    elif element_type == "blinding":
        per = 0.0
    else:
        raise TakeoffError(f"unknown element_type {element_type}")
    return per * count


def concrete_element(
    element_type: str,
    length_m: float,
    width_m: float,
    depth_m: float,
    count: int,
    grade: str,
    supply: str = "ready_mix",
    rebar_kg_per_m3: float | None = None,
) -> tuple[dict, list[str]]:
    """Return (materials incl. waste, auto-assumptions)."""
    if element_type not in DEFAULT_REBAR_KG_PER_M3:
        raise TakeoffError(f"element_type must be one of {CONCRETE_ELEMENT_TYPES}")
    if grade not in CONCRETE_MIXES:
        raise TakeoffError(f"grade must be one of {list(CONCRETE_MIXES)}")
    if not isinstance(count, int) or count < 1:
        raise TakeoffError("count must be an integer >= 1")
    _positive(length_m=length_m, width_m=width_m, depth_m=depth_m)
    if depth_m > 30 or length_m > 500 or width_m > 500:
        raise TakeoffError("dimension looks wrong - all dimensions must be in metres")

    notes: list[str] = []
    out: dict[str, float] = {}
    net = concrete_volume(element_type, length_m, width_m, depth_m, count)
    gross = net * (1 + WASTE["concrete"])

    if supply == "ready_mix":
        _add(out, f"concrete_{grade}_m3", gross)
    elif supply == "site_mix":
        c, s, g = CONCRETE_MIXES[grade]
        parts = c + s + g
        dry = gross * DRY_FACTOR_CONCRETE
        _add(out, "cement_bags", dry * c / parts * CEMENT_DENSITY / CEMENT_BAG_KG)
        _add(out, "sand_m3", dry * s / parts)
        _add(out, "gravel_m3", dry * g / parts)
    else:
        raise TakeoffError("supply must be 'ready_mix' or 'site_mix'")

    if rebar_kg_per_m3 is None:
        rebar_kg_per_m3 = DEFAULT_REBAR_KG_PER_M3[element_type]
        if rebar_kg_per_m3:
            notes.append(
                f"Rebar for {element_type} taken at typical {rebar_kg_per_m3} kg/m3 - replace with design value."
            )
    if rebar_kg_per_m3 < 0 or rebar_kg_per_m3 > 400:
        raise TakeoffError("rebar_kg_per_m3 must be between 0 and 400")
    rebar = net * rebar_kg_per_m3 * (1 + WASTE["rebar"])
    _add(out, "rebar_kg", rebar)
    _add(out, "binding_wire_kg", rebar / 1000 * BINDING_WIRE_KG_PER_TON_REBAR)
    _add(out, "formwork_m2", formwork_area(element_type, length_m, width_m, depth_m, count))
    if element_type == "hourdi_slab":
        cm = _hourdi_block_cm(depth_m)
        _add(out, f"hourdi_block_{cm}_pcs", length_m * width_m * count * HOURDI_BLOCKS_PER_M2 * (1 + WASTE["blocks"]))
    return out, notes


# ---------------------------------------------------------------- steel & earthworks
def structural_steel(weight_kg: float) -> dict:
    _positive(weight_kg=weight_kg)
    if weight_kg > 5_000_000:
        raise TakeoffError("weight_kg looks wrong - give the steel weight in kg")
    return {"structural_steel_kg": weight_kg * (1 + STRUCTURAL_STEEL_CONNECTIONS)}


def openings(doors: int, window_area_m2: float) -> dict:
    if not isinstance(doors, int) or doors < 0 or doors > 5000:
        raise TakeoffError("doors must be an integer between 0 and 5000")
    if window_area_m2 < 0 or window_area_m2 > 100_000:
        raise TakeoffError("window_area_m2 must be between 0 and 100,000")
    if doors == 0 and window_area_m2 == 0:
        raise TakeoffError("give at least one door or some window area")
    out: dict[str, float] = {}
    _add(out, "door_pcs", float(doors))
    _add(out, "window_m2", window_area_m2)
    return out


def earthworks(excavation_m3: float, backfill_m3: float) -> dict:
    _positive(excavation_m3=excavation_m3)
    if backfill_m3 < 0 or backfill_m3 > excavation_m3 * 1.5:
        raise TakeoffError("backfill_m3 must be between 0 and 1.5 x excavation")
    out: dict[str, float] = {}
    _add(out, "excavation_m3", excavation_m3)
    _add(out, "backfill_m3", backfill_m3)
    return out


# ---------------------------------------------------------------- masonry
def masonry_wall(length_m: float, height_m: float, thickness_cm: int, openings_area_m2: float = 0.0, count: int = 1) -> dict:
    if thickness_cm not in BLOCK_THICKNESSES_CM:
        raise TakeoffError(f"thickness_cm must be one of {BLOCK_THICKNESSES_CM}")
    _positive(length_m=length_m, height_m=height_m)
    if openings_area_m2 < 0:
        raise TakeoffError("openings_area_m2 cannot be negative")
    net = length_m * height_m * count - openings_area_m2
    if net <= 0:
        raise TakeoffError("openings exceed wall area")
    out: dict[str, float] = {}
    _add(out, f"block_{thickness_cm}_pcs", net * BLOCKS_PER_M2 * (1 + WASTE["blocks"]))
    wet = net * MORTAR_JOINT_M_PER_M2 * MORTAR_JOINT_THICKNESS_M * (thickness_cm / 100)
    _mortar_materials(wet, out)
    return out


# ---------------------------------------------------------------- finishes
def finish(finish_type: str, area_m2: float, thickness_mm: float | None = None, coats: int | None = None) -> tuple[dict, list[str]]:
    if finish_type not in FINISH_TYPES:
        raise TakeoffError(f"finish_type must be one of {FINISH_TYPES}")
    _positive(area_m2=area_m2)
    out: dict[str, float] = {}
    notes: list[str] = []
    if finish_type in ("plaster", "screed"):
        default = 20 if finish_type == "plaster" else 50
        if thickness_mm is None:
            thickness_mm = default
            notes.append(f"{finish_type.capitalize()} thickness taken as {default} mm.")
        _positive(thickness_mm=thickness_mm)
        _mortar_materials(area_m2 * thickness_mm / 1000, out)
    elif finish_type == "tiles":
        _add(out, "tiles_m2", area_m2 * (1 + WASTE["tiles"]))
        _add(out, "tile_adhesive_bags", area_m2 * TILE_ADHESIVE_KG_PER_M2 / ADHESIVE_BAG_KG)
        _add(out, "grout_kg", area_m2 * GROUT_KG_PER_M2)
    elif finish_type == "paint":
        if coats is None:
            coats = 2
            notes.append("Paint taken as 2 finish coats.")
        if coats < 1:
            raise TakeoffError("coats must be >= 1")
        _add(out, "paint_l", area_m2 * coats / PAINT_COVERAGE_M2_PER_L * (1 + WASTE["paint"]))
        _add(out, "primer_l", area_m2 / PRIMER_COVERAGE_M2_PER_L * (1 + WASTE["paint"]))
    elif finish_type == "waterproofing":
        _add(out, "waterproofing_m2", area_m2 * (1 + WASTE["waterproofing"]))
    elif finish_type == "dpm":
        _add(out, "dpm_m2", area_m2 * (1 + WASTE["dpm"]))
    elif finish_type == "stone_cladding":
        _add(out, "stone_cladding_m2", area_m2 * (1 + WASTE["tiles"]))
        _mortar_materials(area_m2 * STONE_MORTAR_BED_M, out)
    elif finish_type == "metal_sheeting":
        _add(out, "metal_sheeting_m2", area_m2 * (1 + WASTE["tiles"]))
    elif finish_type == "curtain_wall":
        _add(out, "curtain_wall_m2", area_m2)      # made to measure: no waste
    return out, notes
