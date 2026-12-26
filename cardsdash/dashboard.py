"""Self-contained HTML dashboard: five tiles, morning note, vintage curves, spend tree, table view."""
from __future__ import annotations

import html
from pathlib import Path

from .metrics import TARGETS, headline, spend_tree, status, vintage_curves

CSS = """
.viz-root{color-scheme:light;--surface-0:#f4f5f7;--surface-1:#ffffff;--grid:#e6e8ec;--text-primary:#191919;
--text-secondary:#666666;--series-1:#257de0;--series-2:#f47230;--good:#0aac23;--warning:#fbb315;--critical:#dc3c3d}
body{margin:0;font-family:-apple-system,Segoe UI,Roboto,sans-serif;background:var(--surface-0);color:var(--text-primary)}
header{background:#13233f;color:#fff;padding:22px 36px}header h1{margin:0;font-size:24px}header p{margin:5px 0 0;opacity:.8}
main{padding:20px 36px;max-width:1240px}.tiles{display:grid;grid-template-columns:repeat(5,1fr);gap:12px}
.card{background:var(--surface-1);border-radius:10px;padding:14px 16px;box-shadow:0 1px 3px rgba(0,0,0,.07)}
.lab{font-size:12px;color:var(--text-secondary)}.val{font-size:26px;font-weight:700;margin:4px 0 2px}
.delta{font-size:12px;color:var(--text-secondary)}.st{font-size:11.5px;font-weight:600;margin-top:4px}
.st i{font-style:normal;display:inline-block;width:15px;height:15px;border-radius:50%;color:#fff;text-align:center;line-height:15px;font-size:10px;margin-right:4px}
.grid2{display:grid;grid-template-columns:1.15fr 1fr;gap:12px;margin-top:12px}
h2{font-size:15px;margin:0 0 10px}ul{margin:0;padding-left:18px;font-size:13.5px;line-height:1.5}li{margin-bottom:6px}
table{border-collapse:collapse;width:100%;font-size:12.5px}td,th{padding:5px 6px;border-top:1px solid var(--grid);text-align:right}
th{color:var(--text-secondary);font-weight:600}td:first-child,th:first-child{text-align:left}
.leg{font-size:12px;color:var(--text-secondary);display:flex;gap:16px;margin-bottom:4px}.sw{display:inline-block;width:14px;height:3px;border-radius:2px;vertical-align:middle;margin-right:5px}
details{margin-top:12px}summary{cursor:pointer;font-size:13px;color:var(--text-secondary)}
"""

FMT = {
    "Spend (₹ Cr)": lambda v: f"₹{v:.1f} Cr",
    "Active rate": lambda v: f"{v:.1%}",
    "Receivables (₹ Cr)": lambda v: f"₹{v:.1f} Cr",
    "30+ DPD (% of receivables)": lambda v: f"{v:.2%}",
    "Fraud loss (bps of spend)": lambda v: f"{v:.1f} bps",
}
ICON = {"good": ("✓", "On target"), "warning": ("!", "Near limit"), "critical": ("✕", "Off target"), "info": ("", "")}


def _spark(vals, w=180, h=38):
    lo, hi = min(vals), max(vals)
    rng = (hi - lo) or 1
    pts = [(4 + i * (w - 8) / (len(vals) - 1), h - 4 - (v - lo) / rng * (h - 8)) for i, v in enumerate(vals)]
    line = " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    x, y = pts[-1]
    return (f'<svg viewBox="0 0 {w} {h}" width="100%" height="{h}"><polyline points="{line}" fill="none" '
            f'stroke="var(--series-1)" stroke-width="2" stroke-linejoin="round"/>'
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" fill="var(--series-1)" stroke="var(--surface-1)" stroke-width="2"/></svg>')


def _vintage_chart(curves, w=620, h=250, pad_l=44, pad_b=34, pad_r=150):
    mobs = sorted({m for c in curves.values() for m in c})
    import math
    step = 0.02
    top = math.ceil(max(v for c in curves.values() for v in c.values()) / step) * step
    sx = lambda m: pad_l + (m - mobs[0]) / (mobs[-1] - mobs[0]) * (w - pad_l - pad_r)
    sy = lambda v: h - pad_b - v / top * (h - pad_b - 12)
    g = []
    for k in range(round(top / step) + 1):
        v = step * k
        g.append(f'<line x1="{pad_l}" x2="{w - pad_r}" y1="{sy(v):.1f}" y2="{sy(v):.1f}" stroke="var(--grid)" stroke-width="1"/>'
                 f'<text x="{pad_l - 6}" y="{sy(v) + 4:.1f}" font-size="10.5" fill="var(--text-secondary)" text-anchor="end">{v:.0%}</text>')
    for m in mobs:
        g.append(f'<text x="{sx(m):.1f}" y="{h - 16}" font-size="10.5" fill="var(--text-secondary)" text-anchor="middle">{m}</text>')
    g.append(f'<text x="{(pad_l + w - pad_r) / 2:.0f}" y="{h + 2}" font-size="10.5" fill="var(--text-secondary)" text-anchor="middle">months on book</text>')
    for name, col in (("Branch + digital", "var(--series-1)"), ("QuickPay partner", "var(--series-2)")):
        c = curves[name]
        pts = " ".join(f"{sx(m):.1f},{sy(v):.1f}" for m, v in c.items())
        g.append(f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="2" stroke-linejoin="round"/>')
        for m, v in c.items():
            g.append(f'<circle cx="{sx(m):.1f}" cy="{sy(v):.1f}" r="4" fill="{col}" stroke="var(--surface-1)" stroke-width="2">'
                     f'<title>{name}, month {m} on book: {v:.1%} 30+ DPD</title></circle>')
        m, v = list(c.items())[-1]
        g.append(f'<text x="{sx(m) + 8:.1f}" y="{sy(v) + 4:.1f}" font-size="11.5" fill="var(--text-primary)">{name} {v:.1%}</text>')
    return f'<svg viewBox="0 0 {w} {h + 8}" width="100%" role="img" aria-label="30+ DPD by months on book">{"".join(g)}</svg>'


def render(months: list[dict], notes: list[str], path: Path) -> None:
    hs = [headline(m) for m in months]
    cur, prev = hs[-1], hs[-2]
    tiles = ""
    for name, v in cur.items():
        st = status(name, v)
        icon, label = ICON[st]
        d = v - prev[name]
        dtxt = (f"{d * 100:+.2f} pp" if "DPD" in name else f"{d * 100:+.1f} pp" if "rate" in name
                else f"{d:+.1f} bps" if "bps" in name else f"{d / prev[name]:+.1%}")
        tgt = TARGETS.get(name)
        ttxt = f" · target {'≥' if tgt and tgt[1] else '≤'} {FMT[name](tgt[0])}" if tgt else ""
        stat = (f'<div class="st"><i style="background:var(--{st})">{icon}</i>{label}</div>' if st != "info"
                else '<div class="st">&nbsp;</div>')
        tiles += (f'<div class="card"><div class="lab">{name}</div><div class="val">{FMT[name](v)}</div>'
                  f'<div class="delta">{dtxt} vs last month{ttxt}</div>{stat}{_spark([h[name] for h in hs])}</div>')
    fv = lambda n, x: f"₹{x:,.0f}" if "Spend" in n else f"{x:,.0f}" if x > 1 else f"{x:.1%}"
    tree = "".join(f"<tr><td>{n}</td><td>{fv(n, b)}</td><td>{fv(n, a)}</td>"
                   f"<td>{share:+.0%}</td></tr>" for n, b, a, share in spend_tree(months[-2], months[-1]))
    table = "".join("<tr><td>M" + str(m["month"]) + "</td>" + "".join(f"<td>{FMT[k](v)}</td>" for k, v in h.items()) + "</tr>"
                    for m, h in zip(months, hs))
    page = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>Head of Cards dashboard</title><style>{CSS}</style></head>
<body class="viz-root"><header><h1>Head of Cards &middot; portfolio health, month {months[-1]['month']}</h1>
<p>Synthetic portfolio &middot; {months[-1]['open_cards']:,} open cards &middot; five numbers to read every morning</p></header>
<main><div class="tiles">{tiles}</div>
<div class="grid2"><div class="card"><h2>Morning note</h2><ul>{''.join(f'<li>{html.escape(n)}</li>' for n in notes)}</ul>
<h2 style="margin-top:14px">Why spend moved this month (share of change)</h2>
<table><tr><th>Driver</th><th>Last month</th><th>This month</th><th>Share</th></tr>{tree}</table></div>
<div class="card"><h2>Delinquency by vintage: the risk the headline hides</h2>
<div class="leg"><span><span class="sw" style="background:var(--series-1)"></span>Branch + digital</span>
<span><span class="sw" style="background:var(--series-2)"></span>QuickPay partner</span></div>
{_vintage_chart(vintage_curves(months))}
<p class="lab" style="margin:6px 0 0">30+ DPD as % of balances, by months since the card was opened, pooled over 12 months.</p></div></div>
<details class="card"><summary>Table view: all five metrics by month</summary>
<table><tr><th>Month</th>{''.join(f'<th>{k}</th>' for k in cur)}</tr>{table}</table></details>
</main></body></html>"""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(page, encoding="utf-8")
