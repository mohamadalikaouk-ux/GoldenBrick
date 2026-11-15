"""VERITAS: deterministic quality checks on what the other agents produced.

Nothing here calls a model. Quantities are re-computed from each element's stored inputs with the
calculators, costs are re-computed from the price list, and every issue carries a `target` agent and a
`fixable` flag so ATLAS knows whom to ask for a revision (and when only the user can help).
"""
from __future__ import annotations

import math

from .. import calculators as calc
from ..project import Project, labour_allowance_pct, load_prices, price_meta
from .state import OrgRun

TOL = 1e-9


def _issue(severity: str, code: str, message: str, target: str | None, fixable: bool) -> dict:
    return {"severity": severity, "code": code, "message": message, "target": target, "fixable": fixable}


def _close(a: float, b: float) -> bool:
    return math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-9)


def recompute_element(project: Project, el) -> dict | None:
    """Re-run the formula for one ledger element from its stored inputs."""
    i, k = el.inputs, el.kind
    if k == "concrete":
        return calc.concrete_element(i["element_type"], i["length_m"], i["width_m"], i["depth_m"], i["count"],
                                     i["grade"], project.concrete_supply, i.get("rebar_kg_per_m3"))[0]
    if k == "masonry":
        return calc.masonry_wall(i["length_m"], i["height_m"], i["thickness_cm"], i["openings_area_m2"], i["count"])
    if k == "finish":
        return calc.finish(i["finish_type"], i["area_m2"], i.get("thickness_mm"), i.get("coats"))[0]
    if k == "steel":
        return calc.structural_steel(i["weight_kg"])
    if k == "earthworks":
        return calc.earthworks(i["excavation_m3"], i["backfill_m3"])
    if k == "openings":
        return calc.openings(i["doors"], i["window_area_m2"])
    return None


def check_quantities(project: Project) -> tuple[list[dict], dict]:
    issues, bad = [], []
    for el in project.elements:
        try:
            expected = recompute_element(project, el)
        except calc.TakeoffError as e:
            bad.append(f"{el.id}: inputs no longer valid ({e})")
            continue
        if expected is None:
            continue
        keys = set(expected) | set(el.materials)
        if any(not _close(expected.get(k, 0.0), el.materials.get(k, 0.0)) for k in keys):
            bad.append(f"{el.id} {el.label}")
    for b in bad:
        issues.append(_issue("error", "quantity_mismatch",
                             f"Stored quantities differ from an independent re-computation: {b}.", "QUANT", True))
    n = len(project.elements)
    return issues, {"id": "quantities_recomputed", "passed": not bad,
                    "detail": f"{n} element(s) re-computed from stored inputs with the calculators" if not bad else "; ".join(bad)}


def _independent_total(project: Project) -> float:
    """Total materials cost computed straight from totals x price list (does not call Project.boq)."""
    prices = load_prices()
    mult = calc.QUALITY_MULTIPLIER.get(project.quality, 1.0)
    total = 0.0
    for key, qty in project.material_totals().items():
        price = prices.get(key)
        if price is None:
            continue
        if calc.MATERIALS[key][2] in calc.QUALITY_TIERED_CATEGORIES and project.quality != "standard":
            price = round(price * mult, 2)
        order = math.ceil(qty) if key in calc.DISCRETE else round(qty, 2)
        total += round(order * price, 2)
    custom = sum(round(c["quantity"] * c["unit_price_usd"], 2) for c in project.custom_items if c.get("unit_price_usd"))
    return round(total + custom, 2)


def check_costs(project: Project) -> tuple[list[dict], list[dict]]:
    issues, checks = [], []
    boq = project.boq()
    # 1. every line: quantity x price, unit matches the catalogue
    bad_lines = [l["key"] for l in boq["lines"] if l["unit_price_usd"] is not None
                 and abs(l["total_usd"] - round(l["order_qty"] * l["unit_price_usd"], 2)) > 0.011]
    bad_units = [l["key"] for l in boq["lines"] if l["key"] in calc.MATERIALS and l["unit"] != calc.MATERIALS[l["key"]][1]]
    # 2. grand total re-computed independently
    indep, shown = _independent_total(project), boq["total_usd"]
    labour_ok = abs(boq["grand_total_usd"] - round(shown * (1 + labour_allowance_pct()), 2)) <= 0.011
    total_ok = abs(indep - shown) <= 0.02
    ok = not bad_lines and not bad_units and total_ok and labour_ok
    if not ok:
        issues.append(_issue("error", "cost_mismatch",
                             f"Cost re-computation disagrees (lines: {bad_lines}, units: {bad_units}, "
                             f"independent total {indep} vs shown {shown}).", "COSTA", False))
    checks.append({"id": "costs_recomputed", "passed": ok,
                   "detail": f"{len(boq['lines'])} lines; independent total ${indep:,.2f} vs shown ${shown:,.2f}"})
    # 3. currency
    cur_ok = boq["currency"] == "USD"
    if not cur_ok:
        issues.append(_issue("error", "currency_mismatch", f"Price list currency is {boq['currency']}, expected USD.", "COSTA", False))
    checks.append({"id": "currency_consistent", "passed": cur_ok, "detail": f"all prices in {boq['currency']}"})
    # 4. missing prices / provenance
    missing = [l["material"] for l in boq["lines"] if l["unit_price_usd"] is None]
    if missing:
        issues.append(_issue("warning", "missing_price", f"No price for: {', '.join(missing)}. They are excluded from the total.", "COSTA", False))
    checks.append({"id": "prices_available", "passed": not missing, "detail": f"{len(missing)} line(s) without a price"})
    if boq["price_status"] != "verified":
        issues.append(_issue("warning", "placeholder_prices",
                             "All prices are placeholders (no supplier source or verification date). "
                             "Costs are indicative only.", None, False))
    checks.append({"id": "price_provenance", "passed": boq["price_status"] == "verified",
                   "detail": f"price status: {boq['price_status']}, source: {boq['price_source'] or 'none'}"})
    return issues, checks


def check_spec_vs_project(spec: dict, project: Project) -> tuple[list[dict], dict | None]:
    area, got = spec.get("area_m2"), project.gross_floor_area_m2
    if spec.get("mode") == "room" or not area or not got:
        return [], None
    ok = abs(got - area) <= 0.01 * area
    issues = [] if ok else [_issue("error", "area_mismatch",
                                   f"The spec says {area:g} m2 but the bill of quantities was built for {got:g} m2.", "QUANT", True)]
    return issues, {"id": "area_consistent", "passed": ok, "detail": f"spec {area:g} m2 vs estimate {got:g} m2"}


def check_ranges(project: Project) -> tuple[list[dict], list[dict]]:
    issues, checks = [], []
    elem = list(project.warnings)
    for w in elem:
        issues.append(_issue("error", "implausible_value", f"{w}. Re-read the source: typo or false data?", "QUANT", True))
    checks.append({"id": "element_ranges", "passed": not elem,
                   "detail": "all element dimensions within normal ranges" if not elem else f"{len(elem)} out-of-range value(s)"})
    bench = [w for w in project.sanity_warnings() if w not in elem]
    for w in bench:
        issues.append(_issue("warning", "benchmark_out_of_range", w, "QUANT", True))
    if project.gross_floor_area_m2:
        checks.append({"id": "per_m2_benchmarks", "passed": not bench,
                       "detail": "concrete and steel per m2 within normal ranges" if not bench else "; ".join(bench)})
    return issues, checks


def check_sources(run: OrgRun) -> tuple[list[dict], list[dict]]:
    """Every recommendation/consideration must cite a record or note the agent was actually given."""
    issues, checks = [], []
    for agent, key, field in (("MATERIA", "recommendations", "sources"), ("STRUCTA", "considerations", "source")):
        out = run.outputs.get(agent)
        if not out or key not in out:
            continue
        allowed = set(out.get("allowed_sources", []))
        unverified = 0
        for item in out[key]:
            cited = item.get(field)
            cited = cited if isinstance(cited, list) else [cited] if cited else []
            item["verified"] = bool(cited) and all(c in allowed for c in cited)
            unverified += not item["verified"]
        if unverified:
            issues.append(_issue("warning", "unverified_statements",
                                 f"{agent}: {unverified} of {len(out[key])} statement(s) cite no known source and are "
                                 "shown as unverified.", agent, False))
        checks.append({"id": f"{agent.lower()}_sources", "passed": not unverified,
                       "detail": f"{len(out[key]) - unverified}/{len(out[key])} statements traceable to a record or note"})
    return issues, checks


def check_conflicts(run: OrgRun) -> tuple[list[dict], dict | None]:
    mat, spec = run.outputs.get("MATERIA"), run.spec or {}
    if not mat or not mat.get("suggested_quality"):
        return [], None
    sq, asked = mat["suggested_quality"], spec.get("quality")
    over = ((run.outputs.get("COSTA") or {}).get("budget") or {}).get("status") == "over budget"
    conflicts = []
    if sq not in ("keep", asked):
        conflicts.append(f"MATERIA suggests {sq} quality but the client asked for {asked}")
    if over and sq == "premium":
        conflicts.append("MATERIA suggests premium quality while COSTA reports the estimate is over budget")
    issues = [_issue("warning", "conflicting_recommendations", c, "MATERIA", False) for c in conflicts]
    return issues, {"id": "recommendations_consistent", "passed": not conflicts,
                    "detail": "; ".join(conflicts) or "materials advice agrees with the brief and the budget"}


def evaluate(run: OrgRun) -> dict:
    """Run every check that applies to what exists. Errors mean 'revise'; warnings mean 'tell the user'."""
    issues: list[dict] = []
    checks: list[dict] = []
    p = run.project
    if p is not None:
        for fn in (check_quantities,):
            i, c = fn(p)
            issues += i
            checks.append(c)
        i, c = check_costs(p)
        issues += i
        checks += c
        i, c = check_ranges(p)
        issues += i
        checks += c
        if run.spec:
            i, c = check_spec_vs_project(run.spec, p)
            issues += i
            if c:
                checks.append(c)
    i, c = check_sources(run)
    issues += i
    checks += c
    i, c = check_conflicts(run)
    issues += i
    if c:
        checks.append(c)
    if run.spec and run.spec.get("suspicious_instructions_found"):
        issues.append(_issue("warning", "suspicious_instructions", "Instructions hidden in a document were ignored.", None, False))
    errors = [x for x in issues if x["severity"] == "error"]
    return {"passed": not errors, "issues": issues, "checks": checks,
            "counts": {"checks": len(checks), "passed": sum(c["passed"] for c in checks),
                       "errors": len(errors), "warnings": sum(x["severity"] == "warning" for x in issues)}}
