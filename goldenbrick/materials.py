"""Structured material database: one traceable record per material.

Truth rules:
  * `properties` come only from this app's own formulas/assumptions (calculators.py) and are
    labelled as team assumptions. No manufacturer datasheet has been ingested yet.
  * `technical_references` are standard NAMES for orientation. They are not applied by the
    calculators and their applicability in Lebanon has not been verified.
  * `supplier` is None until a real supplier quote is recorded. Prices carry currency, status,
    source and verification date; today all prices are placeholders.
"""
from __future__ import annotations

from functools import lru_cache

from . import calculators as calc
from .project import load_prices, price_meta

REF_NOTE = ("Standard names are for orientation only; applicability in Lebanon is not verified. "
            "Confirm local requirements with the Order of Engineers and Architects / the municipality.")

_EN = {
    "concrete": "EN 206 (concrete: specification, performance, production and conformity)",
    "rebar": "EN 10080 (steel for the reinforcement of concrete)",
    "block": "EN 771-3 (aggregate concrete masonry units)",
    "mortar": "EN 998-2 (masonry mortar)",
    "tiles": "EN 14411 (ceramic tiles)",
    "adhesive": "EN 12004 (adhesives for ceramic tiles)",
    "grout": "EN 13888 (grouts for tiles)",
    "dpm": "EN 13967 (flexible sheets for waterproofing - plastic and rubber damp proof sheets)",
    "steel": "EN 10025 (hot rolled products of structural steels)",
    "stone": "EN 1469 (natural stone slabs for cladding)",
    "curtain": "EN 13830 (curtain walling)",
    "window": "EN 14351-1 (windows and external pedestrian doorsets)",
    "door": "EN 14351-2 (internal pedestrian doorsets)",
    "sheet": "EN 14782 (self-supporting metal sheet for roofing, external cladding and internal lining)",
    "hourdi": "EN 15037 (precast concrete beam-and-block floor systems)",
}


def _concrete(grade: str) -> dict:
    c, s, g = calc.CONCRETE_MIXES[grade]
    uses = {"C15": ["blinding under footings", "lean concrete / fill"],
            "C20": ["slabs on ground", "light footings"],
            "C25": ["general structural frames (default in this app)"],
            "C30": ["coastal / aggressive exposure and heavier loads (GoldenBrick Guild concept rule, a team assumption)"]}[grade]
    return dict(applications=uses, refs=[_EN["concrete"], "EN 1992-1-1 (Eurocode 2): design reference, not applied by this app"],
                props={"grade_label": grade, "site_mix_cement_sand_gravel": f"{c}:{s}:{g} (team assumption)",
                       "concrete_waste_allowance": calc.WASTE["concrete"]})


def _block(cm: int) -> dict:
    return dict(applications=["external walls" if cm == 20 else "internal partitions" if cm == 10 else "walls"],
                refs=[_EN["block"], _EN["mortar"]],
                props={"face_cm": "40 x 20", "thickness_cm": cm, "blocks_per_m2": calc.BLOCKS_PER_M2,
                       "waste_allowance": calc.WASTE["blocks"]})


def _hourdi(cm: int) -> dict:
    return dict(applications=["ribbed (hourdi) floor and roof slabs"], refs=[_EN["hourdi"]],
                props={"block_height_cm": cm, "face_cm": "40 x 20", "topping_cm": calc.HOURDI_TOPPING_M * 100,
                       "rib_spacing_m": calc.HOURDI_RIB_SPACING_M, "blocks_per_m2": calc.HOURDI_BLOCKS_PER_M2})


_INFO: dict[str, dict] = {
    **{f"concrete_{g}_m3": _concrete(g) for g in calc.CONCRETE_MIXES},
    "cement_bags": dict(applications=["site-mixed concrete", "mortar, plaster, screed"], refs=[_EN["concrete"], _EN["mortar"]],
                        props={"bag_kg": calc.CEMENT_BAG_KG, "bulk_density_kg_m3": calc.CEMENT_DENSITY}),
    "sand_m3": dict(applications=["mortar, plaster, screed", "site-mixed concrete"], refs=[], props={}),
    "gravel_m3": dict(applications=["site-mixed concrete"], refs=[], props={}),
    "rebar_kg": dict(applications=["reinforced concrete elements"], refs=[_EN["rebar"]],
                     props={"grade": "not fixed by this app - confirm with the structural design / supplier",
                            "default_ratio_kg_per_m3_by_element": dict(calc.DEFAULT_REBAR_KG_PER_M3),
                            "waste_allowance": calc.WASTE["rebar"]}),
    "binding_wire_kg": dict(applications=["tying reinforcement"], refs=[],
                            props={"kg_per_tonne_rebar": calc.BINDING_WIRE_KG_PER_TON_REBAR}),
    "formwork_m2": dict(applications=["moulds for cast-in-place concrete"], refs=[], props={"measured": "contact area"}),
    "block_10_pcs": _block(10), "block_15_pcs": _block(15), "block_20_pcs": _block(20),
    "hourdi_block_17_pcs": _hourdi(17), "hourdi_block_20_pcs": _hourdi(20), "hourdi_block_25_pcs": _hourdi(25),
    "tiles_m2": dict(applications=["floors", "wet-area walls"], refs=[_EN["tiles"]], props={"waste_allowance": calc.WASTE["tiles"]}),
    "tile_adhesive_bags": dict(applications=["fixing tiles"], refs=[_EN["adhesive"]],
                               props={"bag_kg": calc.ADHESIVE_BAG_KG, "kg_per_m2": calc.TILE_ADHESIVE_KG_PER_M2}),
    "grout_kg": dict(applications=["tile joints"], refs=[_EN["grout"]], props={"kg_per_m2": calc.GROUT_KG_PER_M2}),
    "paint_l": dict(applications=["interior and exterior walls, ceilings"], refs=[],
                    props={"coverage_m2_per_litre_per_coat": calc.PAINT_COVERAGE_M2_PER_L}),
    "primer_l": dict(applications=["sealing surfaces before painting"], refs=[],
                     props={"coverage_m2_per_litre": calc.PRIMER_COVERAGE_M2_PER_L}),
    "waterproofing_m2": dict(applications=["wet areas, roofs, substructure"], refs=[],
                             props={"overlap_allowance": calc.WASTE["waterproofing"], "membrane_type": "not specified"}),
    "dpm_m2": dict(applications=["damp-proof layer under ground slabs"], refs=[_EN["dpm"]],
                   props={"overlap_allowance": calc.WASTE["dpm"]}),
    "structural_steel_kg": dict(applications=["steel portal frames, sheds, workshops"], refs=[_EN["steel"]],
                                props={"connections_allowance": calc.STRUCTURAL_STEEL_CONNECTIONS, "sections": "not specified"}),
    "stone_cladding_m2": dict(applications=["facades in local stone"], refs=[_EN["stone"]],
                              props={"mortar_bed_m": calc.STONE_MORTAR_BED_M}),
    "metal_sheeting_m2": dict(applications=["industrial roofs and walls"], refs=[_EN["sheet"]], props={}),
    "curtain_wall_m2": dict(applications=["glazed office facades"], refs=[_EN["curtain"]], props={"made_to_measure": True}),
    "excavation_m3": dict(applications=["foundations, site levelling"], refs=[], props={}),
    "backfill_m3": dict(applications=["around foundations and retaining walls"], refs=[], props={}),
    "door_pcs": dict(applications=["internal and external openings"], refs=[_EN["door"]], props={}),
    "window_m2": dict(applications=["external openings"], refs=[_EN["window"]], props={"glazing": "double glazed (assumption)"}),
}


@lru_cache(maxsize=1)
def records() -> dict[str, dict]:
    prices, meta = load_prices(), price_meta()
    out = {}
    for key, (name, unit, category) in calc.MATERIALS.items():
        info = _INFO.get(key, {"applications": [], "refs": [], "props": {}})
        out[key] = {
            "key": key, "name": name, "category": category, "unit": unit,
            "typical_applications": info["applications"],
            "properties": info["props"], "properties_basis": "team assumptions in calculators.py (no datasheet ingested)",
            "technical_references": info["refs"], "references_note": REF_NOTE,
            "supplier": None,
            "price": {"value": prices.get(key), "currency": meta["currency"], "status": meta["status"] if key in prices else "missing",
                      "source": meta["source"], "verified_on": meta["verified_on"],
                      "quality_tiered": category in calc.QUALITY_TIERED_CATEGORIES},
        }
    return out


def get(key: str) -> dict | None:
    return records().get(key)


def describe(keys) -> list[dict]:
    """Records for the given material keys (unknown keys are skipped, never invented)."""
    return [records()[k] for k in keys if k in records()]


def search(text: str) -> list[dict]:
    t = text.lower()
    return [r for r in records().values() if t in r["name"].lower() or t in r["category"].lower()]
