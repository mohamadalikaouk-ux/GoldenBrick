"""Project ledger: the single source of truth the agent writes into via tools."""
from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from pathlib import Path

from . import calculators as calc
from .concept import benchmark_warnings

PRICES_PATH = Path(__file__).with_name("prices.json")


def load_prices(path: Path = PRICES_PATH) -> dict:
    data = json.loads(path.read_text(encoding="utf-8"))
    return {k: v for k, v in data.items() if not k.startswith("_")}


def labour_allowance_pct(path: Path = PRICES_PATH) -> float:
    return float(json.loads(path.read_text(encoding="utf-8")).get("_labour_allowance_pct", 0))


def price_meta(path: Path = PRICES_PATH) -> dict:
    """Currency and provenance of the price list: never assume a price is verified."""
    data = json.loads(path.read_text(encoding="utf-8"))
    return {"currency": data.get("_currency", "USD"), "status": data.get("_price_status", "placeholder"),
            "source": data.get("_price_source"), "verified_on": data.get("_price_verified_on")}


@dataclass
class Element:
    id: str
    kind: str          # concrete | masonry | finish | custom
    label: str
    inputs: dict
    materials: dict    # material key -> gross qty (incl. waste)


@dataclass
class Project:
    name: str = "Untitled project"
    location: str = ""
    concrete_supply: str = "ready_mix"
    elements: list[Element] = field(default_factory=list)
    assumptions: list[str] = field(default_factory=list)
    questions: list[dict] = field(default_factory=list)   # human-in-the-loop log
    custom_items: list[dict] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)     # out-of-range values flagged while entering
    gross_floor_area_m2: float | None = None
    concept: dict | None = None                           # set when a concept estimate was generated
    room: dict | None = None                              # set when a single-room estimate was generated
    budget_usd: float | None = None                       # client's budget (materials + labour)
    quality: str = "standard"                             # economy | standard | premium
    rejected: str | None = None                           # reason, if the brief was not a construction job
    _seq: int = 0

    # ------------------------------------------------------------ mutation
    def _next_id(self, prefix: str) -> str:
        self._seq += 1
        return f"{prefix}{self._seq}"

    def add_element(self, kind: str, label: str, inputs: dict, materials: dict, notes: list[str]) -> Element:
        el = Element(self._next_id(kind[0].upper()), kind, label, inputs, materials)
        self.elements.append(el)
        for n in notes:
            if n not in self.assumptions:
                self.assumptions.append(n)
        return el

    def remove(self, element_id: str) -> bool:
        before = len(self.elements) + len(self.custom_items)
        self.elements = [e for e in self.elements if e.id != element_id]
        self.custom_items = [c for c in self.custom_items if c["id"] != element_id]
        return len(self.elements) + len(self.custom_items) < before

    # ------------------------------------------------------------ outputs
    def sanity_warnings(self) -> list[str]:
        """Element-level warnings plus whole-building benchmark checks."""
        return list(self.warnings) + benchmark_warnings(self.material_totals(), self.gross_floor_area_m2 or 0)

    def material_totals(self) -> dict[str, float]:
        totals: dict[str, float] = {}
        for el in self.elements:
            for k, v in el.materials.items():
                totals[k] = totals.get(k, 0.0) + v
        return totals

    def boq(self, prices: dict | None = None) -> dict:
        prices = load_prices() if prices is None else prices
        lines = []
        mult = calc.QUALITY_MULTIPLIER.get(self.quality, 1.0)
        meta = price_meta()
        for key, qty in sorted(self.material_totals().items(), key=lambda kv: (calc.MATERIALS[kv[0]][2], kv[0])):
            name, unit, cat = calc.MATERIALS[key]
            order_qty = math.ceil(qty) if key in calc.DISCRETE else round(qty, 2)
            price = prices.get(key)
            if price is not None and cat in calc.QUALITY_TIERED_CATEGORIES and self.quality != "standard":
                price = round(price * mult, 2)
                name = f"{name} ({self.quality} grade)"
            lines.append({
                "key": key, "category": cat, "material": name, "unit": unit,
                "quantity": round(qty, 3), "order_qty": order_qty,
                "unit_price_usd": price,
                "total_usd": round(order_qty * price, 2) if price is not None else None,
                "price_status": meta["status"] if price is not None else "missing",
            })
        for c in self.custom_items:
            lines.append({
                "key": c["id"], "category": "Other (engineer-specified)", "material": c["material"],
                "unit": c["unit"], "quantity": c["quantity"], "order_qty": c["quantity"],
                "unit_price_usd": c.get("unit_price_usd"),
                "total_usd": round(c["quantity"] * c["unit_price_usd"], 2) if c.get("unit_price_usd") else None,
            })
        total = round(sum(l["total_usd"] or 0 for l in lines), 2)
        pct = labour_allowance_pct()
        labour = round(total * pct, 2)
        grand = round(total + labour, 2)
        budget = None
        if self.budget_usd:
            diff = round(self.budget_usd - grand, 2)
            budget = {"budget_usd": self.budget_usd, "status": "within budget" if diff >= 0 else "over budget",
                      "difference_usd": diff, "used_pct": round(grand / self.budget_usd * 100, 1)}
        return {
            "project": self.name, "location": self.location, "concrete_supply": self.concrete_supply,
            "lines": lines, "total_usd": total,
            "labour_allowance_pct": pct, "labour_allowance_usd": labour, "grand_total_usd": grand,
            "budget": budget, "quality": self.quality,
            "currency": meta["currency"], "price_status": meta["status"],
            "price_source": meta["source"], "price_verified_on": meta["verified_on"],
            "elements": [{"id": e.id, "kind": e.kind, "label": e.label, "inputs": e.inputs} for e in self.elements],
            "assumptions": list(self.assumptions),
            "questions": list(self.questions),
            "warnings": self.sanity_warnings(),
            "gross_floor_area_m2": self.gross_floor_area_m2,
            "estimate_type": "concept" if self.concept else "room" if self.room else "takeoff",
            "rejected": self.rejected,
        }

    def summary_text(self) -> str:
        """Compact view the agent uses to self-check its take-off."""
        rows = [f"Project: {self.name} | supply: {self.concrete_supply}"]
        rows.append("Elements:")
        for e in self.elements:
            rows.append(f"  {e.id} [{e.kind}] {e.label}: {json.dumps(e.inputs, sort_keys=True)}")
        for c in self.custom_items:
            rows.append(f"  {c['id']} [custom] {c['material']}: {c['quantity']} {c['unit']}")
        rows.append("Material totals (incl. waste):")
        for k, v in sorted(self.material_totals().items()):
            rows.append(f"  {calc.MATERIALS[k][0]}: {v:.2f} {calc.MATERIALS[k][1]}")
        rows.append(f"Assumptions recorded: {len(self.assumptions)}")
        b = self.boq()
        rows.append(f"Cost ({self.quality} quality): materials ${b['total_usd']:,.0f} + labour allowance "
                    f"${b['labour_allowance_usd']:,.0f} = ${b['grand_total_usd']:,.0f}")
        if b["budget"]:
            bb = b["budget"]
            rows.append(f"BUDGET: ${bb['budget_usd']:,.0f} -> {bb['status']} "
                        f"({'+' if bb['difference_usd'] >= 0 else ''}{bb['difference_usd']:,.0f} USD, {bb['used_pct']}% used)")
        warnings = self.sanity_warnings()
        rows.append("SANITY WARNINGS:" if warnings else "Sanity checks: all within normal ranges.")
        rows += [f"  ! {w}" for w in warnings]
        return "\n".join(rows)
