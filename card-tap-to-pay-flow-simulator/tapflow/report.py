"""Self-contained HTML report: swimlane timeline + scenarios + money flow."""
from __future__ import annotations

import html
from pathlib import Path

LANES = ["Card", "Terminal", "Acquirer", "Network", "Issuer"]
CSS = """
body{font-family:-apple-system,Segoe UI,Roboto,sans-serif;margin:0;background:#f6f7f9;color:#1d2330}
header{background:#03045e;color:#fff;padding:24px 40px}header h1{margin:0;font-size:26px}
header p{margin:6px 0 0;opacity:.8}main{padding:24px 40px;max-width:1200px}
.card{background:#fff;border-radius:10px;padding:16px 18px;box-shadow:0 1px 3px rgba(0,0,0,.08);margin-bottom:16px}
h2{font-size:17px;margin:0 0 12px}.grid{display:grid;grid-template-columns:1.25fr 1fr;gap:16px}
table{width:100%;border-collapse:collapse;font-size:13px}td,th{padding:6px;border-top:1px solid #eef1f6;text-align:left}
th{color:#5b6475;font-weight:600;border:0}.c{font-weight:700;border-radius:4px;padding:1px 7px;font-size:12px}
.ok{background:#e1f5e8;color:#1b6b3a}.no{background:#fde2e1;color:#a4161a}.pin{background:#fff1d6;color:#8a5300}
.mono{font-family:ui-monospace,Menlo,monospace;font-size:12px}
"""


def _swimlane(r, w=1120, lane_h=34):
    total = r.total_ms
    x = lambda ms: 110 + ms / total * (w - 130)
    svg = []
    for i, lane in enumerate(LANES):
        y = 20 + i * lane_h
        svg.append(f'<text x="0" y="{y + 4}" font-size="12" fill="#5b6475">{lane}</text>'
                   f'<line x1="110" x2="{w - 20}" y1="{y}" y2="{y}" stroke="#e3e8ef"/>')
    t = 0
    for h in r.hops:
        if h.frm not in LANES or h.to not in LANES:
            continue
        y1, y2 = 20 + LANES.index(h.frm) * lane_h, 20 + LANES.index(h.to) * lane_h
        x1, x2 = x(t), x(t + h.ms)
        svg.append(f'<line x1="{x1:.0f}" y1="{y1}" x2="{x2:.0f}" y2="{y2}" stroke="#0077b6" stroke-width="2.5"/>'
                   f'<circle cx="{x2:.0f}" cy="{y2}" r="4" fill="#0077b6"/>')
        t += h.ms
    for ms in range(0, total + 1, 100):
        svg.append(f'<text x="{x(ms):.0f}" y="{20 + len(LANES) * lane_h}" font-size="10" fill="#5b6475" '
                   f'text-anchor="middle">{ms} ms</text>')
    return f'<svg viewBox="0 0 {w} {30 + len(LANES) * lane_h}" width="100%">{"".join(svg)}</svg>'


def render(results, split, path: Path) -> None:
    first = results[0]
    cls = lambda c: "ok" if c == "00" else "pin" if c == "--" else "no"
    scen = "".join(f"<tr><td>{html.escape(r.title)}</td><td>₹{r.amount / 100:,.0f}</td>"
                   f"<td><span class='c {cls(r.code)}'>{r.code}</span></td><td>{html.escape(r.text)}</td>"
                   f"<td>{r.total_ms} ms</td></tr>" for r in results)
    iso = "".join(f"<tr><td>{k}</td><td class='mono'>{html.escape(v)}</td></tr>" for k, v in first.iso.items())
    money = "".join(f"<tr><td>{w}</td><td>₹{a / 100:,.2f}</td></tr>" for w, a in split)
    page = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>Tap-to-Pay Walkthrough</title><style>{CSS}</style></head>
<body><header><h1>Tap-to-Pay Walkthrough &middot; what happens in the {first.total_ms} ms after you tap</h1>
<p>Card &rarr; terminal &rarr; acquirer &rarr; network &rarr; issuer and back &middot; simplified, simulated, educational</p></header>
<main><div class="card"><h2>{html.escape(first.title)}: ₹{first.amount / 100:,.0f}, approved in {first.total_ms} ms</h2>{_swimlane(first)}</div>
<div class="grid"><div class="card"><h2>Six scenarios</h2><table><tr><th>Scenario</th><th>Amount</th><th>DE39</th><th>Outcome</th><th>Time</th></tr>{scen}</table></div>
<div class="card"><h2>ISO 8583 authorisation request</h2><table>{iso}</table>
<h2 style="margin-top:16px">Settlement next day: who gets what</h2><table>{money}</table></div></div>
</main></body></html>"""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(page, encoding="utf-8")
