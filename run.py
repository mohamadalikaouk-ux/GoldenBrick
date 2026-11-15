"""GoldenBrick CLI.

    python run.py "brief text"                       # brief on the command line
    python run.py --brief-file brief.txt --file plan.pdf --file section.png
    python run.py "..." --out output/villa           # writes .md, .csv, .html, .json
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import anthropic

from goldenbrick.agent import run_agent
from goldenbrick.input_guard import InputRejected
from goldenbrick.render import render_svg
from goldenbrick.report import to_csv, to_html, to_markdown


def main() -> int:
    ap = argparse.ArgumentParser(description="GoldenBrick - AI material take-off for civil engineers")
    ap.add_argument("brief", nargs="?", default="", help="Project brief text")
    ap.add_argument("--brief-file", type=Path)
    ap.add_argument("--file", type=Path, action="append", default=[], help="Drawing/spec (PDF, PNG, JPG, TXT); repeatable")
    ap.add_argument("--out", type=Path, default=Path("output/boq"), help="Output path prefix")
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args()

    brief = a.brief or (a.brief_file.read_text(encoding="utf-8") if a.brief_file else "")
    if not brief and not a.file:
        ap.error("give a brief, --brief-file, or at least one --file")
    brief = brief or "Take off all materials shown in the attached drawings."

    def ask(question: str, why: str):
        print(f"\n[GoldenBrick asks] {question}\n  (why: {why})")
        ans = input("  your answer (Enter to skip): ").strip()
        return ans or None

    def approve(summary: str) -> bool:
        print(f"\n[APPROVAL NEEDED] {summary}")
        return input("  type YES to send: ").strip() == "YES"

    def on_event(kind: str, text: str):
        if a.quiet:
            return
        prefix = {"tool": "  ->", "result": "    ", "error": "  !!", "text": "\n"}[kind]
        print(f"{prefix} {text[:300]}")

    try:
        res = run_agent(brief, a.file, ask=ask, approve=approve, on_event=on_event)
    except InputRejected as e:
        print(f"\n{e}\nAccepted: JPG, PNG, WEBP images or PDF drawings of building / civil works.")
        return 2
    except anthropic.APIConnectionError:            # includes timeouts, after 5 automatic retries
        print("\nNo connection to Claude (network dropped or timed out). Check the Wi-Fi and run it again.")
        return 4
    except (anthropic.AuthenticationError, TypeError) as e:
        if isinstance(e, TypeError) and "authentication" not in str(e):
            raise
        print("\nNo valid Claude credentials. Paste a key into .env (ANTHROPIC_API_KEY=sk-ant-...) "
              "or run `ant auth login`.")
        return 3
    boq = res.project.boq()
    meta = {"turns": res.turns, "human_interventions": res.human_interventions,
            "cost_usd": res.cost_usd, "usage": res.usage, "stop_reason": res.stop_reason}

    a.out.parent.mkdir(parents=True, exist_ok=True)
    drawing = render_svg(res.project)
    if drawing:
        a.out.with_suffix(".svg").write_text(drawing, encoding="utf-8")
    a.out.with_suffix(".md").write_text(to_markdown(boq), encoding="utf-8")
    a.out.with_suffix(".csv").write_text(to_csv(boq), encoding="utf-8")
    a.out.with_suffix(".html").write_text(to_html(boq, meta, drawing), encoding="utf-8")
    a.out.with_suffix(".json").write_text(json.dumps({"boq": boq, "run": meta}, indent=2), encoding="utf-8")

    print("\n" + to_markdown(boq))
    print(f"\n{res.summary}\n")
    print(f"Run: {res.turns} turns | {res.human_interventions} human questions | AI cost ${res.cost_usd:.3f}")
    print(f"Saved: {a.out.with_suffix('.html')}  (+ .md .csv .json)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
