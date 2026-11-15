"""Project spec: the structured hand-off between ARCHON and the rest of the organization.

ARCHON (Claude) only EXTRACTS raw values with their stated units. This module converts units,
validates ranges and decides what is missing, in plain code, so the same input always gives the
same spec. Conversion factors are exact definitions (1 ft = 0.3048 m).
"""
from __future__ import annotations

from .. import concept

LENGTH_TO_M = {"m": 1.0, "cm": 0.01, "mm": 0.001, "ft": 0.3048}
AREA_TO_M2 = {"m2": 1.0, "ft2": 0.3048 ** 2}
CONCEPT_AREA = (10.0, 200_000.0)       # same bounds the tools enforce
ROOM_AREA = (1.0, 2_000.0)
ROOM_HEIGHT = (2.0, 8.0)
MAX_FLOORS = 60
USD_ALIASES = {"", "USD", "US$", "$", "DOLLAR", "DOLLARS", "US DOLLAR", "US DOLLARS"}

_enum = lambda values: {"type": "string", "enum": list(values)}
_num = {"type": ["number", "null"]}

ARCHON_SCHEMA = {
    "type": "object",
    "properties": {
        "mode": _enum(["concept", "room", "detailed", "unknown"]),
        "project_name": {"type": "string"},
        "location": {"type": "string"},
        "building_type": _enum([*concept.BUILDING_TYPES, "unknown"]),
        "room_type": _enum([*concept.ROOM_TYPES, "unknown"]),
        "room_scope": _enum(concept.ROOM_SCOPES),
        "area": _num,
        "area_unit": _enum(["m2", "ft2", "unspecified", "other"]),
        "floors": {"type": ["integer", "null"]},
        "max_height_m": _num,
        "region": _enum([*concept.REGIONS, "unknown"]),
        "site": _enum([*concept.SITES, "unknown"]),
        "facade": _enum([*concept.FACADES, "unknown"]),
        "quality": _enum(["economy", "standard", "premium", "unspecified"]),
        "length": _num, "width": _num, "height": _num,
        "dimension_unit": _enum(["m", "cm", "mm", "ft", "unspecified", "other"]),
        "budget_amount": _num,
        "budget_currency": {"type": "string"},
        "has_detailed_dimensions": {"type": "boolean"},
        "detailed_data": {"type": "string"},
        "document_summary": {"type": "string"},
        "assumptions": {"type": "array", "items": {"type": "string"}},
        "missing_information": {"type": "array", "items": {"type": "string"}},
        "suspicious_instructions_found": {"type": "boolean"},
    },
    "required": ["mode", "project_name", "location", "building_type", "room_type", "room_scope", "area", "area_unit",
                 "floors", "max_height_m", "region", "site", "facade", "quality", "length", "width", "height",
                 "dimension_unit", "budget_amount", "budget_currency", "has_detailed_dimensions", "detailed_data",
                 "document_summary", "assumptions", "missing_information", "suspicious_instructions_found"],
    "additionalProperties": False,
}


def _issue(severity: str, code: str, message: str) -> dict:
    return {"severity": severity, "code": code, "message": message}


def _convert(value, unit: str, table: dict, default: str, what: str, issues: list, assumptions: list):
    """Convert a raw value to SI. Returns None when there is no value or the unit is unsupported."""
    if value is None:
        return None
    if unit == "other":
        issues.append(_issue("error", "unsupported_unit", f"{what}: the unit is not supported (use m, cm, mm, ft / m2, ft2)"))
        return None
    if unit == "unspecified":
        assumptions.append(f"{what}: no unit stated, taken as {default} (metric).")
        return float(value)
    return float(value) * table[unit]


def normalize(raw: dict, has_files: bool = False) -> tuple[dict, list[dict]]:
    """Raw ARCHON extraction -> (SI spec with defaults, issues). `spec['missing']` blocks the estimate."""
    issues: list[dict] = []
    assumptions = list(raw.get("assumptions") or [])
    # ARCHON's questions are ADVISORY (they could improve accuracy). Only the deterministic rules below can
    # block an estimate, so a chatty model can never stop a run that has everything it needs.
    questions: list[str] = [q for q in (raw.get("missing_information") or []) if q]
    missing: list[str] = []

    mode = raw.get("mode", "unknown")
    if mode == "unknown":
        if raw.get("has_detailed_dimensions"):
            mode = "detailed"
        elif raw.get("room_type", "unknown") != "unknown":
            mode = "room"
        elif raw.get("building_type", "unknown") != "unknown":
            mode = "concept"

    area = _convert(raw.get("area"), raw.get("area_unit", "unspecified"), AREA_TO_M2, "m2", "Area", issues, assumptions)
    dim_unit = raw.get("dimension_unit", "unspecified")
    length = _convert(raw.get("length"), dim_unit, LENGTH_TO_M, "metres", "Length", issues, assumptions)
    width = _convert(raw.get("width"), dim_unit, LENGTH_TO_M, "metres", "Width", issues, assumptions)
    height = _convert(raw.get("height"), dim_unit, LENGTH_TO_M, "metres", "Height", issues, assumptions)

    def invalid(msg: str, code: str = "invalid_value"):
        issues.append(_issue("error", code, msg))
        missing.append(msg)

    for label, v in (("Area", area), ("Length", length), ("Width", width), ("Height", height)):
        if v is not None and v <= 0:
            invalid(f"{label} must be greater than zero (got {v:g}).")
    floors = raw.get("floors")
    if floors is not None and not 1 <= floors <= MAX_FLOORS:
        invalid(f"Number of floors must be between 1 and {MAX_FLOORS} (got {floors}).")
    mh = raw.get("max_height_m")
    if mh is not None and mh <= 0:
        invalid(f"Height limit must be greater than zero (got {mh:g}).")

    if mode == "concept":
        if raw.get("building_type", "unknown") == "unknown":
            missing.append("What type of building is it (house, apartment building, office, warehouse...)?")
        if area is None:
            missing.append("What is the total floor area (m2)?")
        elif area > 0 and not CONCEPT_AREA[0] <= area <= CONCEPT_AREA[1]:
            invalid(f"A building area of {area:g} m2 is outside the supported range {CONCEPT_AREA[0]:g}-{CONCEPT_AREA[1]:,.0f} m2.")
    elif mode == "room":
        if raw.get("room_type", "unknown") == "unknown":
            missing.append("Which room is it (bedroom, kitchen, bathroom...)?")
        if area is None and not (length and width):
            missing.append("What is the room's area (m2) or its length and width?")
        elif area is not None and area > 0 and not ROOM_AREA[0] <= area <= ROOM_AREA[1]:
            invalid(f"A room area of {area:g} m2 is outside the supported range {ROOM_AREA[0]:g}-{ROOM_AREA[1]:,.0f} m2.")
        if height is not None and height > 0 and not ROOM_HEIGHT[0] <= height <= ROOM_HEIGHT[1]:
            invalid(f"A room height of {height:g} m is outside the supported range {ROOM_HEIGHT[0]:g}-{ROOM_HEIGHT[1]:g} m.")
    elif mode == "detailed":
        if not (raw.get("detailed_data") or "").strip() and not has_files:
            missing.append("Please give the element dimensions (sizes, counts, thicknesses) or attach the drawings.")
    else:
        missing.append("What would you like estimated: a room, a whole building, or a project with dimensions?")

    # budget: only USD is supported - there is no verified exchange-rate source, so none is invented
    budget_usd = None
    amount, cur = raw.get("budget_amount"), (raw.get("budget_currency") or "").strip()
    if amount is not None:
        if amount <= 0:
            invalid(f"The budget must be greater than zero (got {amount:g}).")
        elif cur.upper() in USD_ALIASES:
            budget_usd = float(amount)
            if cur == "":
                assumptions.append("Budget currency not stated, taken as USD.")
        else:
            issues.append(_issue("warning", "unsupported_currency",
                                 f"Budget given in {cur}. Prices are in USD and no verified exchange rate is available, "
                                 "so the budget comparison was skipped. Give the budget in USD to compare."))

    region = raw.get("region", "unknown")
    if mode == "concept" and region == "unknown":
        region = "beirut_urban"
        assumptions.append("Location/region not clear: Beirut-area (non-coastal) rules assumed. This changes concrete grade "
                           "and waterproofing, so please confirm the location.")
    site = raw.get("site", "unknown")
    facade = raw.get("facade", "unknown")
    quality = raw.get("quality", "unspecified")

    spec = {
        "mode": mode, "project_name": raw.get("project_name") or "Untitled project", "location": raw.get("location", ""),
        "building_type": raw.get("building_type", "unknown"), "room_type": raw.get("room_type", "unknown"),
        "room_scope": raw.get("room_scope", "finishing_only"),
        "area_m2": area, "floors": floors, "max_height_m": mh, "region": region,
        "site": "flat" if site == "unknown" else site,
        "facade": "plaster_paint" if facade == "unknown" else facade,
        "quality": "standard" if quality == "unspecified" else quality,
        "length_m": length, "width_m": width, "height_m": height,
        "budget_usd": budget_usd, "budget_stated": None if amount is None else {"amount": amount, "currency": cur or "USD"},
        "has_detailed_dimensions": bool(raw.get("has_detailed_dimensions")),
        "detailed_data": raw.get("detailed_data", ""), "document_summary": raw.get("document_summary", ""),
        "assumptions": assumptions, "suspicious_instructions_found": bool(raw.get("suspicious_instructions_found")),
        "missing": list(dict.fromkeys(missing)),            # blocking: decided by code
        "questions": questions,                             # advisory: asked by the model
    }
    if spec["suspicious_instructions_found"]:
        issues.append(_issue("warning", "suspicious_instructions",
                             "A document or the brief contained text trying to instruct the AI; it was ignored."))
    return spec, issues


def concept_args(spec: dict) -> dict:
    return {"building_type": spec["building_type"], "gross_floor_area_m2": spec["area_m2"], "floors": spec["floors"],
            "max_height_m": spec["max_height_m"], "region": spec["region"], "site": spec["site"], "facade": spec["facade"]}


def room_args(spec: dict) -> dict:
    return {"room_type": spec["room_type"], "area_m2": spec["area_m2"] or (spec["length_m"] * spec["width_m"]),
            "length_m": spec["length_m"], "width_m": spec["width_m"], "height_m": spec["height_m"],
            "scope": spec["room_scope"]}
