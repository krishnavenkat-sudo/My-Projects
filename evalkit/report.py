"""Self-contained HTML scorecard."""
from __future__ import annotations

import html
from pathlib import Path

from .scoring import GATE

CSS = """
body{font-family:-apple-system,Segoe UI,Roboto,sans-serif;margin:0;background:#f6f7f9;color:#1d2330}
header{background:#264653;color:#fff;padding:24px 40px}header h1{margin:0;font-size:26px}
header p{margin:6px 0 0;opacity:.85}main{padding:22px 40px;max-width:1200px}
.card{background:#fff;border-radius:10px;padding:16px 18px;box-shadow:0 1px 3px rgba(0,0,0,.08);margin-bottom:16px}
h2{font-size:17px;margin:0 0 12px}table{width:100%;border-collapse:collapse;font-size:13px}
th,td{padding:7px 8px;text-align:left;border-top:1px solid #eef1f6}th{color:#5b6475;font-weight:600;border:0}
.p{color:#1b6b3a;font-weight:700}.f{color:#a4161a;font-weight:700}
.v{display:inline-block;border-radius:6px;padding:4px 10px;font-weight:700;font-size:13px}
.vp{background:#e1f5e8;color:#1b6b3a}.vf{background:#fde2e1;color:#a4161a}
"""


def render(cases, names, summaries, verdicts, regs, path: Path) -> None:
    head = "".join(f"<th>{html.escape(n)}</th>" for n in names)
    rows = ""
    for metric in summaries[names[0]]:
        th = GATE.get(metric)
        cells = ""
        for n in names:
            v, k = summaries[n][metric]
            cls = "" if th is None or v is None else ("p" if v >= th else "f")
            cells += f"<td class='{cls}'>{'-' if v is None else f'{v:.0%}'} <small style='color:#8a93a3'>n={k}</small></td>"
        rows += f"<tr><td>{metric}</td>{cells}<td>{'≥ ' + format(th, '.0%') if th else ''}</td></tr>"
    verdict = "".join(
        f"<td><span class='v {'vp' if not verdicts[n] else 'vf'}'>{'PASS' if not verdicts[n] else 'BLOCKED'}</span></td>" for n in names)
    reg = "".join(f"<tr><td>{c}</td><td>{html.escape(w)}</td></tr>" for c, w in regs) or "<tr><td colspan=2>None</td></tr>"
    page = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>GenAI Eval Harness</title><style>{CSS}</style></head>
<body><header><h1>GenAI Eval Harness &middot; release gate for the Card Support Copilot</h1>
<p>{len(cases)} golden cases &middot; safety, privacy, groundedness, facts, citations &middot; three versions compared</p></header>
<main><div class="card"><h2>Scorecard</h2><table><tr><th>Metric</th>{head}<th>Gate</th></tr>{rows}
<tr><td><b>Release verdict</b></td>{verdict}<td></td></tr></table></div>
<div class="card"><h2>Regressions: cases that pass in production but fail in the candidate</h2>
<table><tr><th>Case</th><th>What broke</th></tr>{reg}</table></div></main></body></html>"""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(page, encoding="utf-8")
