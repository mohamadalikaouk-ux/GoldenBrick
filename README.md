# GoldenBrick  — AI material take-off for civil engineers

Give it a project brief and/or drawings (PDF, images). It identifies every material the job needs
and returns a priced bill of quantities (BOQ): concrete by grade, rebar, formwork, hourdi slabs,
blocks, cement, sand, gravel, structural steel, stone cladding, glazing, metal sheeting, tiles,
paint, waterproofing, excavation and backfill.

**Two modes, picked automatically:**
* **Detailed take-off**: the brief or drawings give dimensions. Quantities are within 3% of a careful manual take-off.
* **Concept estimate**: only area + building type + location ("120 m² family house, Haret Hreik"). Code designs
  a standard scheme ([goldenbrick/concept.py](goldenbrick/concept.py)): floors, column grid, footings, hourdi slabs,
  walls, facade and earthworks. It applies Lebanese location rules: coastal → C30 concrete + salt-air waterproofing;
  height limits cap floors; sloped sites get retaining walls; Bekaa and mountain sites get deeper foundations.
  Same case → same answer, every time.

**For clients, with simple inputs:** project type, space (m²), budget, location and quality (economy / standard / premium).
* **Room estimate**: bedroom, kitchen, bathroom, living room, office room or small shop. It covers screed, tiles, plaster, paint,
  waterproofing and wall tiles where needed, plus a door and a window.
* **Budget check**: materials + labour allowance (35%, set in `prices.json`) compared with the client's budget. The agent
  suggests savings or upgrades, but it never changes quantities to fit the budget. Quality changes finish prices only.
* **Concept drawing**: an isometric SVG of the finished room or building ([goldenbrick/render.py](goldenbrick/render.py)), drawn
  from the same numbers as the bill of quantities, so the picture always matches the estimate.
* **Knowledge base**: the team's course notes in [knowledge/](knowledge/). The agent searches them for terms and practical tips
  (`search_knowledge`). They never change quantities or prices.

## Run the web app

```powershell
python server.py                 # open http://localhost:8000
python server.py --host 0.0.0.0  # let judges on the same Wi-Fi open it (they spend your API credit)
```

## Index card (Twist 01)

| | |
|---|---|
| **Whose job** | A site / design civil engineer in Lebanon (or the quantity surveyor at a small contracting firm) |
| **What starts the task** | The engineer has a new project brief or drawing set and needs a material list to order and price |
| **Steps** | 1) read brief + drawings → 2) break into elements (footings, columns, beams, slabs, walls, finishes) → 3) compute quantities with waste → 4) convert to orderable units (bags, pcs, m³, kg) → 5) price → 6) list assumptions to confirm → 7) (with approval) send RFQ to supplier |
| **What "done" looks like** | A BOQ (HTML/CSV/MD) where every quantity is within 3% of a careful manual take-off, every assumption is listed, and nothing is sent without the engineer's YES |

## How it works

```
brief + drawings ──► Claude Opus 5.5 (reads, decides elements) ──► tools ──► deterministic calculators ──► BOQ
                                     ▲                                │
                                     └──── review_takeoff ◄───────────┘
```

* **The model never does arithmetic.** It extracts dimensions and counts; [goldenbrick/calculators.py](goldenbrick/calculators.py)
  does all formulas, waste factors and unit conversions. That's why it gives the same answer every time.
* **Strict tool schemas** so tool inputs always match the expected format; bad inputs (e.g. millimetres instead of metres) are rejected and the model corrects itself.
* **The real lock (Twist 04):** `send_rfq_to_supplier` is gated by an approval callback *in code*
  ([goldenbrick/tools.py](goldenbrick/tools.py)). Not by the prompt. Tested in [tests/test_calculators.py](tests/test_calculators.py).
* **Prompt-injection resistant:** drawings/PDFs are treated as data; suspicious embedded instructions are logged, not followed.
* **Counts humans (Twist 03):** every `ask_engineer` call is counted per run and per eval.
* **Cost per run (Twist 07):** token usage → USD for every take-off.
* **False-data checks:** values outside normal engineering ranges (a 2 m slab, 10 cm columns) are flagged back to the
  agent and printed on the BOQ. Concrete m³/m² and steel kg/m² are compared to normal ranges for the building
  type, which also catches a stated area that contradicts the elements. Off-topic briefs are rejected.

## Setup

```powershell
pip install -r requirements.txt
# paste your key into .env:  ANTHROPIC_API_KEY=sk-ant-...   (.env is git-ignored)
```

## Input guard

[goldenbrick/input_guard.py](goldenbrick/input_guard.py) runs before the agent sees anything. Only **JPG, PNG, WEBP images
and PDF drawings** of building / civil works get through:
1. the extension must be on the allowlist **and** match the file's real bytes (a renamed `.exe` is rejected);
2. size and count limits (5 MB per image, 30 MB per PDF, 10 files max);
3. Claude classifies each file. Selfies, memes, invoices and so on are rejected, and so are files that try to give the AI orders.
CAD files (`.dwg`, `.dxf`, ...) get a "export to PDF/PNG" hint.

## Run

```powershell
python run.py "Villa ground floor, all C25: 9 footings 1.5x1.5x0.5 m; 9 columns 30x30 cm, 3 m high; beams 25x50 cm total 48 m; slab 12x12 m, 18 cm."
python run.py --file plans\ground_floor.pdf --out output\villa
```

Outputs `output/boq.html` (printable), `.csv` (Excel), `.md`, `.json`.

## Tests and evals

```powershell
python -m unittest discover -s tests -t . -v               # formulas, concept mode, false data, safety lock (no API)
python -m evals.run_evals --suite concept --offline        # replay reference answers (no API)
python -m evals.run_evals --suite concept --note "..."     # LIVE: the team's 20 real cases (~$1)
python -m evals.run_evals --suite takeoff --note "..."     # LIVE: 20 dimensioned briefs
```

* [evals/concept_cases.py](evals/concept_cases.py): the team's 20 real programme cases. Each case is graded on
  whether it was understood (type, area, region, facade, site), whether the materials its context requires are
  present, and whether quantities per m² are in normal ranges.
* [evals/cases.py](evals/cases.py): 20 dimensioned briefs graded to ±3%.
* `evals/curve.csv`: the pass-rate curve for Twist 05.

## Before the demo — must-dos

1. **Prices:** [goldenbrick/prices.json](goldenbrick/prices.json) has PLACEHOLDER prices. Get real quotes from 2–3 Lebanese suppliers (concrete plant, steel, blocks).
2. **Rebar ratios:** defaults in `calculators.py` are typical values and always flagged as assumptions. Have a structural engineer confirm them.
3. **Voice note (Twist 06):** record a 30 s note from a real engineer saying they'd use it.
4. **Cost comparison (Twist 07):** AI cost per take-off (from the eval output) vs. a QS doing it by hand (hours × hourly rate).

## Judging map (out of 100)

| Criterion | Where it lives |
|---|---|
| Real job, real person (15) | Index card + voice note + real cases |
| Agent does the whole job (15) | Brief/drawings in → priced BOQ + RFQ out, no copy-paste |
| Works every time (25) | Deterministic calculators, strict tools, self-review, 20-case eval + curve |
| Secure & in control (15) | API key in env, injection handling, code-level approval lock |
| Business model (20) | Per-seat subscription for engineers/contractors; cost per run vs. QS hours |
| Pitch (10) | Live demo: drawing → BOQ in under a minute |
