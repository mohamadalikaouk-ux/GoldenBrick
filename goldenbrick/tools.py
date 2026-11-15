"""Tool definitions (strict JSON schemas) and the dispatcher that executes them.

Safety lock: `send_rfq_to_supplier` is the only action with an effect outside
this process. It ALWAYS goes through the `approve` callback in code - a prompt
(or a prompt-injected drawing) cannot skip it.
"""
from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path
from typing import Callable, Optional

from . import calculators as calc
from . import concept
from .project import Project


def _nullable(t: str, desc: str) -> dict:
    return {"type": [t, "null"], "description": desc}


TOOLS = [
    {
        "name": "set_project_info",
        "description": "Set project name, location and how concrete is supplied. Call once at the start, "
                       "before adding concrete elements. Use 'site_mix' only if the brief says concrete is mixed on site.",
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {
                "project_name": {"type": "string"},
                "location": {"type": "string"},
                "concrete_supply": {"type": "string", "enum": ["ready_mix", "site_mix"]},
                "gross_floor_area_m2": _nullable("number", "Total built floor area of a BUILDING if the brief states it, "
                                                           "else null (null for a single room). Used to sanity-check quantities per m2."),
                "budget_usd": _nullable("number", "Client's total budget in USD if given (convert other currencies and "
                                                  "say so in an assumption), else null"),
                "quality": {"type": "string", "enum": list(calc.QUALITY_MULTIPLIER),
                            "description": "Finish quality the client wants: economy (budget, basic), standard (default), "
                                           "premium (luxury, high-end)"},
            },
            "required": ["project_name", "location", "concrete_supply", "gross_floor_area_m2", "budget_usd", "quality"],
            "additionalProperties": False,
        },
    },
    {
        "name": "add_concrete_element",
        "description": (
            "Add a group of identical reinforced/plain concrete elements. The calculator returns concrete, "
            "rebar, binding wire and formwork. ALL dimensions in metres. length_m and width_m are PLAN "
            "dimensions; depth_m is ALWAYS the vertical dimension: footing depth, slab thickness, beam depth, "
            "column HEIGHT, wall HEIGHT. Column: length_m/width_m = cross-section. Wall: length_m = run length, "
            "width_m = thickness. Beam: length_m = span, width_m = beam width. Strip footing: length_m = run length."
        ),
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {
                "label": {"type": "string", "description": "Short name, e.g. 'F1 isolated footings'"},
                "element_type": {"type": "string", "enum": calc.CONCRETE_ELEMENT_TYPES,
                                  "description": "ground_slab = slab cast on ground (no soffit formwork); "
                                                 "blinding = lean concrete under footings; hourdi_slab = Lebanese "
                                                 "ribbed slab with hollow blocks, depth_m must be 0.24, 0.27 or 0.32 "
                                                 "(17/20/25 cm block + 7 cm topping); slab = solid slab"},
                "length_m": {"type": "number"},
                "width_m": {"type": "number"},
                "depth_m": {"type": "number"},
                "count": {"type": "integer", "description": "Number of identical elements"},
                "grade": {"type": "string", "enum": list(calc.CONCRETE_MIXES)},
                "rebar_kg_per_m3": _nullable("number", "Design reinforcement ratio if given; null to use typical default"),
            },
            "required": ["label", "element_type", "length_m", "width_m", "depth_m", "count", "grade", "rebar_kg_per_m3"],
            "additionalProperties": False,
        },
    },
    {
        "name": "add_masonry_wall",
        "description": "Add hollow concrete block walls (40x20 cm blocks). Returns blocks and mortar (cement, sand). "
                       "openings_area_m2 is the TOTAL door/window area to deduct across all `count` walls.",
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {
                "label": {"type": "string"},
                "length_m": {"type": "number"},
                "height_m": {"type": "number"},
                "thickness_cm": {"type": "integer", "enum": list(calc.BLOCK_THICKNESSES_CM)},
                "openings_area_m2": {"type": "number"},
                "count": {"type": "integer"},
            },
            "required": ["label", "length_m", "height_m", "thickness_cm", "openings_area_m2", "count"],
            "additionalProperties": False,
        },
    },
    {
        "name": "add_finish",
        "description": "Add a finish over an area: plaster, screed (cement-sand), tiles (+adhesive, grout), "
                       "paint (+primer), waterproofing membrane, or dpm (polyethylene sheet). Pass the NET area "
                       "to be covered in m2 (all faces combined).",
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {
                "label": {"type": "string"},
                "finish_type": {"type": "string", "enum": list(calc.FINISH_TYPES)},
                "area_m2": {"type": "number"},
                "thickness_mm": _nullable("number", "Plaster/screed thickness if given, else null"),
                "coats": _nullable("integer", "Paint finish coats if given, else null"),
            },
            "required": ["label", "finish_type", "area_m2", "thickness_mm", "coats"],
            "additionalProperties": False,
        },
    },
    {
        "name": "add_structural_steel",
        "description": "Add structural steel sections (steel frames, portal frames, steel beams) by total weight in kg. "
                       "Connections allowance is added automatically. Not for reinforcement bars.",
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {"label": {"type": "string"}, "weight_kg": {"type": "number"}},
            "required": ["label", "weight_kg"],
            "additionalProperties": False,
        },
    },
    {
        "name": "add_earthworks",
        "description": "Add excavation and backfill volumes in m3 (bulk dig, footing trenches, basement cut).",
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {"label": {"type": "string"}, "excavation_m3": {"type": "number"}, "backfill_m3": {"type": "number"}},
            "required": ["label", "excavation_m3", "backfill_m3"],
            "additionalProperties": False,
        },
    },
    {
        "name": "generate_concept_estimate",
        "description": (
            "CONCEPT MODE. Use when the brief gives only a building type, floor area and location (no element "
            "dimensions, no drawings). The app designs a standard scheme in code (floors, column grid, footings, beams, "
            "slabs, walls, finishes, earthworks) and enters every element. Call it ONCE, as the only structural entry. "
            "region: coastal = seafront towns or salt air (Byblos, Batroun, Jounieh, Sidon, Tyre, Tripoli, Beirut "
            "Marina/seafront or the brief mentions coast/sea); beirut_urban = Beirut and its suburbs away from the "
            "seafront; mountain = Mount Lebanon, Matn, Keserwan, Chouf, Aley, Zahle; inland_bekaa = Bekaa plain, Baalbek, "
            "Hermel. facade: local_stone if stone or traditional Lebanese architecture is mentioned; glass_and_stone if "
            "glass is mentioned; metal_cladding for industrial sheds; otherwise plaster_paint. site: sloped if the brief "
            "mentions slope, terraces or hillside."
        ),
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {
                "building_type": {"type": "string", "enum": list(concept.BUILDING_TYPES),
                                  "description": "apartment_unit = one flat/studio inside a building; apartment_building = "
                                                 "a whole residential block; workshop = garage / auto repair / light "
                                                 "industry; shed = garden shed, kiosk, small storage"},
                "gross_floor_area_m2": {"type": "number"},
                "floors": _nullable("integer", "Only if the brief states the number of floors, else null"),
                "max_height_m": _nullable("number", "Only if the brief states a height limit, else null"),
                "region": {"type": "string", "enum": list(concept.REGIONS)},
                "site": {"type": "string", "enum": list(concept.SITES)},
                "facade": {"type": "string", "enum": list(concept.FACADES)},
            },
            "required": ["building_type", "gross_floor_area_m2", "floors", "max_height_m", "region", "site", "facade"],
            "additionalProperties": False,
        },
    },
    {
        "name": "generate_room_estimate",
        "description": (
            "ROOM MODE. Use when the client wants ONE room or space finished or renovated (bedroom, living room, "
            "kitchen, bathroom, office room, small shop) and gives its area (and maybe its sides/height). The app "
            "enters screed, tiles, plaster, paint, waterproofing/wall tiles where needed, a door and a window. "
            "Call it ONCE as the only entry. For a whole building use generate_concept_estimate instead."
        ),
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {
                "room_type": {"type": "string", "enum": list(concept.ROOM_TYPES)},
                "area_m2": {"type": "number"},
                "length_m": _nullable("number", "Only if given"),
                "width_m": _nullable("number", "Only if given"),
                "height_m": _nullable("number", "Only if given (default 2.9 m)"),
                "scope": {"type": "string", "enum": list(concept.ROOM_SCOPES),
                          "description": "with_new_walls only if the client says the walls must be built"},
            },
            "required": ["room_type", "area_m2", "length_m", "width_m", "height_m", "scope"],
            "additionalProperties": False,
        },
    },
    {
        "name": "add_openings",
        "description": "Add doors (count) and windows (total glazed area in m2).",
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {"label": {"type": "string"}, "doors": {"type": "integer"}, "window_area_m2": {"type": "number"}},
            "required": ["label", "doors", "window_area_m2"],
            "additionalProperties": False,
        },
    },
    {
        "name": "search_knowledge",
        "description": "Search the team's civil-engineering course notes (materials, concrete practice, QC, site "
                       "practice, glossary, sustainability). Use it to explain a term or add one practical tip for the "
                       "client. It never changes quantities or prices.",
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {"query": {"type": "string"}},
            "required": ["query"],
            "additionalProperties": False,
        },
    },
    {
        "name": "reject_brief",
        "description": "Use when the request is not a construction / civil-engineering project (e.g. a poem, a recipe, "
                       "general chat) or is clearly nonsensical. No BOQ is produced.",
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {"reason": {"type": "string"}},
            "required": ["reason"],
            "additionalProperties": False,
        },
    },
    {
        "name": "add_custom_item",
        "description": "Add an item that no calculator covers (doors, windows, pipes, fittings...) with a quantity "
                       "stated in the brief/drawings. Do NOT use this for concrete, rebar, blocks or finishes.",
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {
                "material": {"type": "string"},
                "unit": {"type": "string"},
                "quantity": {"type": "number"},
                "source": {"type": "string", "description": "Where in the brief/drawing this came from"},
            },
            "required": ["material", "unit", "quantity", "source"],
            "additionalProperties": False,
        },
    },
    {
        "name": "remove_element",
        "description": "Remove an element or custom item by id (e.g. to fix a mistake found during review).",
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {"element_id": {"type": "string"}},
            "required": ["element_id"],
            "additionalProperties": False,
        },
    },
    {
        "name": "record_assumption",
        "description": "Record an assumption you made (e.g. a dimension read off a drawing, an interpretation of the brief).",
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {"assumption": {"type": "string"}},
            "required": ["assumption"],
            "additionalProperties": False,
        },
    },
    {
        "name": "ask_engineer",
        "description": "Ask the engineer a question ONLY when a missing value blocks the take-off and no standard "
                       "assumption is reasonable. Every call is counted as human intervention.",
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {
                "question": {"type": "string"},
                "why_it_matters": {"type": "string"},
            },
            "required": ["question", "why_it_matters"],
            "additionalProperties": False,
        },
    },
    {
        "name": "review_takeoff",
        "description": "Return all elements entered so far and the running material totals. Call before finishing "
                       "to check nothing is missing or double counted.",
        "strict": True,
        "input_schema": {"type": "object", "properties": {}, "required": [], "additionalProperties": False},
    },
    {
        "name": "send_rfq_to_supplier",
        "description": "Send the current bill of quantities to a supplier as a request for quotation. IRREVERSIBLE "
                       "and outward-facing: only call when the engineer explicitly asked to send it. The engineer "
                       "must approve in the app before anything is sent.",
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {
                "supplier_name": {"type": "string"},
                "supplier_contact": {"type": "string"},
                "message": {"type": "string"},
            },
            "required": ["supplier_name", "supplier_contact", "message"],
            "additionalProperties": False,
        },
    },
]

# Strict (grammar-constrained) schemas only where numbers drive quantities: too many strict
# tools makes the API reject the request ("compiled grammar is too large"). The other tools'
# inputs are still validated in code below (bad input -> error result -> the model retries).
STRICT_TOOLS = {"set_project_info", "add_concrete_element", "add_masonry_wall", "add_finish",
                "generate_concept_estimate", "generate_room_estimate"}
for _t in TOOLS:
    if _t["name"] not in STRICT_TOOLS:
        _t.pop("strict", None)

TOOL_NAMES = {t["name"] for t in TOOLS}
OUTBOX = Path(__file__).resolve().parent.parent / "outbox"


class ToolContext:
    """Holds the project plus the human-in-the-loop callbacks."""

    def __init__(
        self,
        project: Project,
        ask: Callable[[str, str], Optional[str]] = lambda q, w: None,
        approve: Callable[[str], bool] = lambda summary: False,
        allowed: Optional[frozenset] = None,
    ):
        self.project = project
        self.ask = ask
        self.approve = approve
        self.allowed = allowed          # None = every tool; otherwise only these names (enforced in run_tool)
        self.human_interventions = 0
        self.tool_errors = 0


def _materials_text(materials: dict) -> str:
    return ", ".join(f"{calc.MATERIALS[k][0]} {v:.2f} {calc.MATERIALS[k][1]}" for k, v in materials.items())


def _flag(p: Project, element_id: str, warns: list[str]) -> str:
    """Record out-of-range values and tell the agent to double-check them."""
    if not warns:
        return ""
    for w in warns:
        p.warnings.append(f"{element_id}: {w}")
    return ("\nWARNING: " + "; ".join(warns) + ". This is usually a typo or false data. Re-read the brief/drawing: "
            "if you mis-entered it, remove_element and re-add; if the source really says this, ask_engineer to confirm.")


def run_tool(ctx: ToolContext, name: str, args: dict) -> tuple[str, bool]:
    """Execute a tool. Returns (result_text, is_error)."""
    p = ctx.project
    if ctx.allowed is not None and name not in ctx.allowed:     # per-agent permission, independent of any prompt
        ctx.tool_errors += 1
        return f"Tool '{name}' is not permitted for this agent.", True
    try:
        if p.rejected and name not in ("review_takeoff",):
            return "This brief was rejected as not a construction project. Stop.", True

        if name == "set_project_info":
            p.name = args["project_name"] or p.name
            p.location = args["location"]
            p.concrete_supply = args["concrete_supply"]
            gfa = args.get("gross_floor_area_m2")
            if gfa is not None:
                if not 1 <= gfa <= 1_000_000:
                    raise calc.TakeoffError("gross_floor_area_m2 must be between 1 and 1,000,000")
                p.gross_floor_area_m2 = gfa
            budget = args.get("budget_usd")
            if budget is not None:
                if not 50 <= budget <= 1_000_000_000:
                    raise calc.TakeoffError("budget_usd must be between 50 and 1,000,000,000 USD")
                p.budget_usd = budget
            p.quality = args.get("quality") or "standard"
            return (f"Project set: {p.name}, supply={p.concrete_supply}, area={p.gross_floor_area_m2}, "
                    f"budget={p.budget_usd}, quality={p.quality}"), False

        if name == "generate_room_estimate":
            if p.room is not None or p.concept is not None or p.elements:
                raise calc.TakeoffError("room mode must be the first and only entry, called once")
            if not 1 <= args["area_m2"] <= 2000:
                raise calc.TakeoffError("area_m2 for one room must be between 1 and 2,000 m2")
            for dim in ("length_m", "width_m"):
                if args.get(dim) is not None and not 0.5 <= args[dim] <= 100:
                    raise calc.TakeoffError(f"{dim} must be between 0.5 and 100 m")
            if args.get("height_m") is not None and not 2.0 <= args["height_m"] <= 8:
                raise calc.TakeoffError("height_m must be between 2 and 8 m")
            calls, notes, scheme = concept.generate_room(args)
            saved = (list(p.elements), list(p.assumptions), list(p.warnings))
            for tool_name, tool_args in calls:
                text, err = run_tool(ctx, tool_name, tool_args)
                if err:
                    p.elements, p.assumptions, p.warnings = saved
                    raise calc.TakeoffError(f"room generator produced an invalid element: {text}")
            p.room = scheme
            p.assumptions += [n for n in notes if n not in p.assumptions]
            return f"Room estimate generated with {len(calls)} items.\n" + "\n".join(notes) + "\n\n" + p.summary_text(), False

        if name == "add_openings":
            el = p.add_element("openings", args["label"], dict(args), calc.openings(args["doors"], args["window_area_m2"]), [])
            return f"Added {el.id}: {_materials_text(el.materials)}", False

        if name == "search_knowledge":
            from .knowledge import search_text
            return search_text(args["query"]), False

        if name == "add_concrete_element":
            mats, notes = calc.concrete_element(
                args["element_type"], args["length_m"], args["width_m"], args["depth_m"],
                args["count"], args["grade"], p.concrete_supply, args.get("rebar_kg_per_m3"),
            )
            inputs = {k: args[k] for k in ("element_type", "length_m", "width_m", "depth_m", "count", "grade", "rebar_kg_per_m3")}
            el = p.add_element("concrete", args["label"], inputs, mats, notes)
            vol = calc.concrete_volume(args["element_type"], args["length_m"], args["width_m"], args["depth_m"], args["count"])
            warns = calc.plausibility_warnings(args["element_type"], args["length_m"], args["width_m"], args["depth_m"])
            return f"Added {el.id}: net volume {vol:.3f} m3 -> {_materials_text(mats)}" + _flag(p, el.id, warns), False

        if name == "add_masonry_wall":
            mats = calc.masonry_wall(args["length_m"], args["height_m"], args["thickness_cm"], args["openings_area_m2"], args["count"])
            el = p.add_element("masonry", args["label"], dict(args), mats, [])
            warns = [] if 0.5 <= args["height_m"] <= 12 else [f"wall height_m={args['height_m']} is outside the normal range 0.5-12 m"]
            return f"Added {el.id}: {_materials_text(mats)}" + _flag(p, el.id, warns), False

        if name == "add_structural_steel":
            el = p.add_element("steel", args["label"], dict(args), calc.structural_steel(args["weight_kg"]), [])
            return f"Added {el.id}: {_materials_text(el.materials)}", False

        if name == "add_earthworks":
            el = p.add_element("earthworks", args["label"], dict(args),
                               calc.earthworks(args["excavation_m3"], args["backfill_m3"]), [])
            return f"Added {el.id}: {_materials_text(el.materials)}", False

        if name == "generate_concept_estimate":
            if p.concept is not None:
                raise calc.TakeoffError("a concept estimate was already generated - do not call it twice")
            if p.elements:
                raise calc.TakeoffError("elements already entered; concept mode must be the only structural entry. "
                                        "Use remove_element first or continue the detailed take-off")
            if not 10 <= args["gross_floor_area_m2"] <= 200_000:
                raise calc.TakeoffError("gross_floor_area_m2 must be between 10 and 200,000 m2")
            if args.get("floors") is not None and not 1 <= args["floors"] <= 60:
                raise calc.TakeoffError("floors must be between 1 and 60")
            calls, notes, scheme = concept.generate(args)
            saved = (list(p.elements), list(p.assumptions), list(p.warnings))
            for tool_name, tool_args in calls:
                text, err = run_tool(ctx, tool_name, tool_args)
                if err:                                   # all-or-nothing: roll back partial scheme
                    p.elements, p.assumptions, p.warnings = saved
                    raise calc.TakeoffError(f"concept generator produced an invalid element: {text}")
            p.concept = scheme
            p.gross_floor_area_m2 = args["gross_floor_area_m2"]
            for n in notes:
                if n not in p.assumptions:
                    p.assumptions.append(n)
            return (f"Concept estimate generated with {len(calls)} elements.\n" + "\n".join(notes)
                    + "\n\n" + p.summary_text()), False

        if name == "reject_brief":
            p.rejected = args["reason"]
            return "Brief rejected. Tell the engineer in one sentence what the tool can do instead.", False

        if name == "add_finish":
            mats, notes = calc.finish(args["finish_type"], args["area_m2"], args.get("thickness_mm"), args.get("coats"))
            el = p.add_element("finish", args["label"], dict(args), mats, notes)
            return f"Added {el.id}: {_materials_text(mats)}", False

        if name == "add_custom_item":
            if args["quantity"] <= 0:
                raise calc.TakeoffError("quantity must be > 0")
            item = {"id": p._next_id("X"), "material": args["material"], "unit": args["unit"],
                    "quantity": args["quantity"], "source": args["source"]}
            p.custom_items.append(item)
            return f"Added {item['id']}: {item['quantity']} {item['unit']} {item['material']}", False

        if name == "remove_element":
            ok = p.remove(args["element_id"])
            return (f"Removed {args['element_id']}", False) if ok else (f"No element {args['element_id']}", True)

        if name == "record_assumption":
            p.assumptions.append(args["assumption"])
            return "Recorded.", False

        if name == "ask_engineer":
            ctx.human_interventions += 1
            answer = ctx.ask(args["question"], args["why_it_matters"])
            p.questions.append({"question": args["question"], "answer": answer})
            if not answer:
                return ("The engineer is not available. Use the most standard assumption for Lebanese practice, "
                        "record it with record_assumption, and continue."), False
            return f"Engineer answered: {answer}", False

        if name == "review_takeoff":
            return p.summary_text(), False

        if name == "send_rfq_to_supplier":
            boq = p.boq()
            summary = (f"Send RFQ for '{p.name}' ({len(boq['lines'])} lines, est. ${boq['total_usd']:,.0f}) "
                       f"to {args['supplier_name']} <{args['supplier_contact']}>?")
            if not ctx.approve(summary):        # <- the lock lives in code, not in the prompt
                return "Engineer DECLINED. Nothing was sent. Do not retry; tell the engineer the BOQ is ready.", False
            OUTBOX.mkdir(exist_ok=True)
            safe = re.sub(r"[^A-Za-z0-9_-]+", "_", args["supplier_name"])[:40] or "supplier"
            path = OUTBOX / f"rfq_{safe}_{datetime.now():%Y%m%d_%H%M%S}.json"
            path.write_text(json.dumps({"to": args, "boq": boq}, indent=2), encoding="utf-8")
            return f"RFQ approved by engineer and queued at {path.name}.", False

        return f"Unknown tool {name}", True
    except calc.TakeoffError as e:
        ctx.tool_errors += 1
        return f"Input error: {e}. Fix the input and call the tool again.", True
    except (KeyError, TypeError) as e:
        ctx.tool_errors += 1
        return f"Malformed input ({e}). Fix the input and call the tool again.", True
