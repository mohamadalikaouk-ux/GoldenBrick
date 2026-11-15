"""Export a BOQ dict to Markdown, CSV and a printable HTML page."""
from __future__ import annotations

import csv
import html
import io
from datetime import date


def _fmt_qty(v) -> str:
    return f"{v:,.2f}".rstrip("0").rstrip(".") if isinstance(v, float) else f"{v:,}"


def _money(v) -> str:
    return "-" if v is None else f"${v:,.2f}"


def to_markdown(boq: dict) -> str:
    out = [f"# Bill of quantities - {boq['project']}", ""]
    if boq.get("rejected"):
        return "\n".join(out + [f"Request rejected: {boq['rejected']}"])
    if boq.get("estimate_type") == "concept":
        out.append("**CONCEPT-STAGE ESTIMATE** (no drawings yet, typically +/-25%). Replace with a detailed take-off later.  ")
    if boq["location"]:
        out.append(f"Location: {boq['location']}  ")
    out.append(f"Concrete supply: {boq['concrete_supply'].replace('_', '-')}")
    out += ["", "| Category | Material | Qty | Unit | Unit price | Total |", "|---|---|---:|---|---:|---:|"]
    for l in boq["lines"]:
        out.append(f"| {l['category']} | {l['material']} | {_fmt_qty(l['order_qty'])} | {l['unit']} | "
                   f"{_money(l['unit_price_usd'])} | {_money(l['total_usd'])} |")
    out += [f"| | **Materials total** | | | | **{_money(boq['total_usd'])}** |"]
    if boq.get("labour_allowance_usd") is not None:
        out += [f"| | Labour & installation allowance ({boq['labour_allowance_pct']:.0%}) | | | | {_money(boq['labour_allowance_usd'])} |",
                f"| | **Estimated total incl. labour** | | | | **{_money(boq['grand_total_usd'])}** |"]
    out.append("")
    if boq.get("budget"):
        b = boq["budget"]
        out += [f"**Budget:** {_money(b['budget_usd'])} - {b['status']} "
                f"({_money(abs(b['difference_usd']))} {'left' if b['difference_usd'] >= 0 else 'over'}, {b['used_pct']}% used)", ""]
    if boq.get("warnings"):
        out += ["## ⚠ Sanity warnings - check before ordering", *[f"- {w}" for w in boq["warnings"]], ""]
    if boq["assumptions"]:
        out += ["## Assumptions to confirm", *[f"- {a}" for a in boq["assumptions"]], ""]
    if boq["questions"]:
        out += ["## Questions asked", *[f"- {q['question']} -> {q['answer'] or 'no answer'}" for q in boq["questions"]], ""]
    out.append("_Prices are indicative; quantities include standard waste allowances._")
    return "\n".join(out)


def to_csv(boq: dict) -> str:
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["category", "material", "quantity_exact", "order_qty", "unit", "unit_price_usd", "total_usd"])
    for l in boq["lines"]:
        w.writerow([l["category"], l["material"], l["quantity"], l["order_qty"], l["unit"], l["unit_price_usd"], l["total_usd"]])
    w.writerow(["", "TOTAL", "", "", "", "", boq["total_usd"]])
    return buf.getvalue()


def to_html(boq: dict, meta: dict | None = None, drawing_svg: str | None = None) -> str:
    e = html.escape
    meta = meta or {}
    drawing = f'<div style="margin:12px 0 18px;border:1px solid #e5e5e5;border-radius:8px;overflow:hidden">{drawing_svg}</div>' if drawing_svg else ""
    budget_html = ""
    if boq.get("budget"):
        b = boq["budget"]
        color = "#1f7a4d" if b["difference_usd"] >= 0 else "#b3202f"
        budget_html = (f'<p style="font-size:15px"><b>Budget:</b> {_money(b["budget_usd"])} &middot; '
                       f'<b style="color:{color}">{e(b["status"])}</b> ({_money(abs(b["difference_usd"]))} '
                       f'{"left" if b["difference_usd"] >= 0 else "over"}, {b["used_pct"]}% used)</p>')
    rows, last_cat = [], None
    for l in boq["lines"]:
        if l["category"] != last_cat:
            rows.append(f'<tr class="cat"><td colspan="5">{e(l["category"])}</td></tr>')
            last_cat = l["category"]
        rows.append(f"<tr><td>{e(l['material'])}</td><td class=n>{_fmt_qty(l['order_qty'])}</td><td>{e(l['unit'])}</td>"
                    f"<td class=n>{_money(l['unit_price_usd'])}</td><td class=n>{_money(l['total_usd'])}</td></tr>")
    assumptions = "".join(f"<li>{e(a)}</li>" for a in boq["assumptions"]) or "<li>None</li>"
    warnings = ""
    if boq.get("warnings"):
        warnings = ('<h2 style="color:#b3202f">Sanity warnings - check before ordering</h2><ul>'
                    + "".join(f"<li>{e(w)}</li>" for w in boq["warnings"]) + "</ul>")
    banner = ""
    if boq.get("estimate_type") in ("concept", "room"):
        banner = ('<p style="background:#fff4d6;padding:8px 12px;border-radius:6px"><b>Early estimate</b> - '
                  'no drawings yet, typically within +/-25%. Replace with a detailed take-off once drawings exist.</p>')
    elements = "".join(f"<li><b>{e(x['id'])}</b> {e(x['label'])}</li>" for x in boq["elements"])
    stats = ""
    if meta:
        stats = (f"<p class=meta>Agent run: {meta.get('turns')} turns &middot; {meta.get('human_interventions')} human questions "
                 f"&middot; AI cost ${meta.get('cost_usd', 0):.3f}</p>")
    return f"""<!doctype html><html><head><meta charset="utf-8"><title>BOQ - {e(boq['project'])}</title>
<style>
body{{font:14px/1.45 system-ui,Segoe UI,sans-serif;max-width:900px;margin:32px auto;padding:0 16px;color:#1a1a1a}}
h1{{margin:0 0 4px;font-size:24px}} .sub{{color:#666;margin:0 0 20px}}
table{{width:100%;border-collapse:collapse;margin:12px 0 24px}} th,td{{padding:6px 8px;border-bottom:1px solid #e5e5e5;text-align:left}}
th{{background:#111;color:#fff;font-weight:600}} td.n{{text-align:right;font-variant-numeric:tabular-nums}}
tr.cat td{{background:#f5f1ec;font-weight:700;color:#b3202f}} tfoot td{{font-weight:700;font-size:16px;border-top:2px solid #111}}
.meta{{color:#666;font-size:12px}} h2{{font-size:16px;margin:20px 0 6px}}
</style></head><body>
<h1>Bill of quantities &mdash; {e(boq['project'])}</h1>
<p class=sub>{e(boq['location'])} &middot; concrete: {e(boq['concrete_supply'].replace('_','-'))} &middot; {date.today():%d %b %Y}</p>
{banner}
{drawing}
{budget_html}
<table><thead><tr><th>Material</th><th>Qty</th><th>Unit</th><th>Unit price</th><th>Total</th></tr></thead>
<tbody>{''.join(rows)}</tbody>
<tfoot><tr><td colspan=4>Materials total (indicative prices)</td><td class=n>{_money(boq['total_usd'])}</td></tr>
<tr><td colspan=4 style="font-weight:400;font-size:14px;border-top:0">Labour &amp; installation allowance ({boq.get('labour_allowance_pct', 0):.0%})</td><td class=n style="font-weight:400;font-size:14px;border-top:0">{_money(boq.get('labour_allowance_usd'))}</td></tr>
<tr><td colspan=4>Estimated total incl. labour</td><td class=n>{_money(boq.get('grand_total_usd'))}</td></tr></tfoot></table>
{warnings}
<h2>Assumptions the engineer must confirm</h2><ul>{assumptions}</ul>
<h2>Elements taken off</h2><ul>{elements}</ul>
{stats}
<p class=meta>Generated by GoldenBrick. Quantities include standard waste allowances. Verify against final structural drawings.</p>
</body></html>"""
