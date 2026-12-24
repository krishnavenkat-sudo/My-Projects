"""Self-contained HTML report."""
from __future__ import annotations

import html
from pathlib import Path

CSS = """
.viz-root{color-scheme:light;--surface-0:#f4f5f7;--surface-1:#fff;--grid:#e6e8ec;--text-primary:#191919;--text-secondary:#666;
--series-1:#257de0;--neg:#ec4647}
body{margin:0;font-family:-apple-system,Segoe UI,Roboto,sans-serif;background:var(--surface-0);color:var(--text-primary)}
header{background:#5a189a;color:#fff;padding:22px 36px}header h1{margin:0;font-size:24px}header p{margin:5px 0 0;opacity:.85}
main{padding:20px 36px;max-width:1240px}.card{background:var(--surface-1);border-radius:10px;padding:14px 18px;box-shadow:0 1px 3px rgba(0,0,0,.07);margin-bottom:12px}
h2{font-size:15px;margin:0 0 10px}table{border-collapse:collapse;width:100%;font-size:13px}
td,th{padding:6px 8px;border-top:1px solid var(--grid);text-align:right}th{color:var(--text-secondary);font-weight:600;border:0}
td:first-child,th:first-child{text-align:left}.best td{font-weight:700}.grid2{display:grid;grid-template-columns:1fr 1fr;gap:12px}
.row{display:grid;grid-template-columns:250px 1fr 56px;align-items:center;gap:8px;font-size:13px;margin:7px 0}
.track{position:relative;height:14px}.zero{position:absolute;left:50%;top:-3px;bottom:-3px;width:1px;background:#999}
.bar{position:absolute;top:0;height:14px;border-radius:4px}.note{font-size:12.5px;color:var(--text-secondary);margin:8px 0 0}
"""


def _cr(x):
    return f"₹{x / 1e7:,.2f} Cr"


def _diverging(rows, maxabs):
    out = ""
    for label, v, txt in rows:
        w = abs(v) / maxabs * 50
        left = 50 if v >= 0 else 50 - w
        col = "var(--series-1)" if v >= 0 else "var(--neg)"
        out += (f"<div class='row'><div style='font-size:12.5px'>{html.escape(label)}</div><div class='track'><div class='zero'></div>"
                f"<div class='bar' style='left:{left:.1f}%;width:{w:.1f}%;background:{col}' title='{html.escape(label)}: {txt}'></div></div>"
                f"<div style='text-align:right'>{txt}</div></div>")
    return out


def render(programs, outs, northstar, path: Path) -> None:
    base = outs[0]
    best = max(range(len(outs)), key=lambda i: outs[i].profit + outs[i].year2_value)
    rows = "".join(
        f"<tr class='{'best' if i == best else ''}'><td>{html.escape(p.name)}</td><td>{p.effective_rate():.2%}</td><td>{_cr(o.spend)}</td>"
        f"<td>{_cr(o.rewards_cost)}</td><td>{o.redemption_rate:.0%}</td><td>{o.engaged / o.customers:.0%}</td>"
        f"<td>{_cr(o.profit)}</td><td>{_cr(o.profit + o.year2_value)}</td></tr>" for i, (p, o) in enumerate(zip(programs, outs)))
    deltas = [(p.name, (o.profit - base.profit) / base.profit,
               f"{(o.profit - base.profit) / base.profit:+.1%}") for p, o in zip(programs[1:], outs[1:])]
    ns = [(n, r, f"{r:+.2f}") for n, r in northstar]
    page = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>Rewards Economics Simulator</title><style>{CSS}</style></head>
<body class="viz-root"><header><h1>Rewards Economics Simulator &middot; is the rewards program earning its cost?</h1>
<p>10,000 synthetic cardholders in four segments &middot; spend response, breakage, retention &middot; four program designs</p></header>
<main><div class="card"><h2>Four program designs, one year</h2><table>
<tr><th>Program</th><th>Reward value</th><th>Spend</th><th>Rewards cost</th><th>Redemption</th><th>Engaged</th><th>Profit</th><th>2-year value</th></tr>{rows}</table>
<p class="note">Profit = interchange + net interest + fees − rewards redeemed. 2-year value adds next year's profit from retained customers. Bold = best.</p></div>
<div class="grid2"><div class="card"><h2>Profit vs today's program</h2>{_diverging(deltas, max(abs(v) for _, v, _ in deltas))}
<p class="note">The richest program (B) grows spend the most and still loses money. Targeted earn (C) wins.</p></div>
<div class="card"><h2>North star test: correlation with 2-year value (40 random designs)</h2>{_diverging(ns, 1)}
<p class="note">Activity metrics (points issued, redemption rate, engaged members) rise with any richer program, profitable or not.
Net margin per engaged member moves with value.</p></div></div>
</main></body></html>"""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(page, encoding="utf-8")
