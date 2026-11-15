"""Run an eval suite, score it, and append the pass rate to the curve.

    python -m evals.run_evals --suite concept             # the team's 20 real programme cases (LIVE)
    python -m evals.run_evals --suite takeoff             # 20 dimensioned briefs (LIVE)
    python -m evals.run_evals --suite concept --offline   # replay reference answers, no API cost
    python -m evals.run_evals --suite concept --only 06_warehouse --only 13_apartment_complex_5_units

takeoff: PASS when every expected material is within TOLERANCE of the golden quantity
         and no unexpected material appears.
concept: PASS when the case was understood (type, area, region, facade, site), the
         materials its context requires are present, and quantities per m2 are normal.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from datetime import datetime
from pathlib import Path

from goldenbrick.project import Project
from goldenbrick.tools import ToolContext, run_tool

from . import cases as takeoff_cases
from . import concept_cases

TOLERANCE = 0.03
HERE = Path(__file__).parent
CURVE = HERE / "curve.csv"
RESULTS = HERE / "results"


def golden_totals(case) -> dict:
    ctx = ToolContext(Project())
    for name, args in case["golden"]:
        text, err = run_tool(ctx, name, dict(args))
        if err:
            raise RuntimeError(f"golden answer for {case['id']} is invalid: {text}")
    return ctx.project.material_totals()


def grade_takeoff(expected: dict, got: dict) -> list[str]:
    problems = []
    for k, exp in expected.items():
        g = got.get(k, 0.0)
        if abs(g - exp) > TOLERANCE * exp:
            problems.append(f"{k}: expected {exp:.2f}, got {g:.2f}")
    for k, g in got.items():
        if k not in expected and g > 0:
            problems.append(f"{k}: unexpected ({g:.2f})")
    return problems


def offline_concept_project(case) -> Project:
    ctx = ToolContext(Project())
    run_tool(ctx, "set_project_info", {"project_name": case["id"], "location": "Lebanon",
                                       "concrete_supply": "ready_mix", "gross_floor_area_m2": case["area"]})
    text, err = run_tool(ctx, "generate_concept_estimate", dict(case["params"]))
    if err:
        raise RuntimeError(f"{case['id']}: {text}")
    return ctx.project


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--suite", choices=["takeoff", "concept"], default="concept")
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--only", action="append", default=[])
    ap.add_argument("--note", default="", help="What changed since last run (goes on the curve)")
    a = ap.parse_args()

    suite = takeoff_cases.CASES if a.suite == "takeoff" else concept_cases.CASES
    cases = [c for c in suite if not a.only or c["id"] in a.only]
    passed, human_cases, cost = 0, 0, 0.0
    RESULTS.mkdir(exist_ok=True)

    for case in cases:
        t0 = time.time()
        humans, run_cost, turns = 0, 0.0, 0
        if a.offline:
            project = offline_concept_project(case) if a.suite == "concept" else None
        else:
            from goldenbrick.agent import run_agent
            res = run_agent(case["brief"])           # ask -> no answer, approve -> always declined
            project, humans, run_cost, turns = res.project, res.human_interventions, res.cost_usd, res.turns
            (RESULTS / f"{a.suite}_{case['id']}.json").write_text(json.dumps(
                {"boq": project.boq(), "concept": project.concept, "summary": res.summary,
                 "usage": res.usage, "cost_usd": res.cost_usd}, indent=2), encoding="utf-8")

        if a.suite == "takeoff":
            expected = golden_totals(case)
            got = expected if a.offline else project.material_totals()
            problems = grade_takeoff(expected, got)
        else:
            problems = concept_cases.grade_concept(case, project)

        ok = not problems
        passed += ok
        human_cases += humans > 0
        cost += run_cost
        print(f"{'PASS' if ok else 'FAIL'} {case['id']:<36} humans={humans} turns={turns} "
              f"cost=${run_cost:.3f} {time.time()-t0:.0f}s")
        for p in problems:
            print(f"      {p}")

    n = len(cases)
    rate = passed / n if n else 0
    print(f"\n[{a.suite}] Pass rate: {passed}/{n} = {rate:.0%} | cases needing a human: {human_cases}/{n} "
          f"| avg AI cost per estimate: ${cost / n if n else 0:.3f} | total ${cost:.2f}")

    if not a.offline and not a.only:
        new = not CURVE.exists()
        with CURVE.open("a", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            if new:
                w.writerow(["timestamp", "suite", "pass_rate", "passed", "cases", "human_cases", "avg_cost_usd", "note"])
            w.writerow([datetime.now().isoformat(timespec="minutes"), a.suite, f"{rate:.3f}", passed, n,
                        human_cases, f"{cost / n:.4f}", a.note])
        print(f"Appended to {CURVE}")
    return 0 if passed == n else 1


if __name__ == "__main__":
    sys.exit(main())
