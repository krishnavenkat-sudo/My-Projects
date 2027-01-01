"""Self-contained HTML report: the gap heatmap, where the AI budget goes, segments, and what to fix first."""
from __future__ import annotations

import html
from pathlib import Path

from .expectations import BY_KEY, EXPECTATIONS, SEGMENTS

E = html.escape
CSS = """
.viz-root{--surface-0:#f4f5f7;--surface-1:#fff;--grid:#e6e8ec;--text-primary:#191919;--text-secondary:#666;
--series-1:#257de0;--series-2:#f47230;--series-3:#00b894;--muted:#c9ccd1}
body{margin:0;font-family:-apple-system,Segoe UI,Roboto,sans-serif;background:var(--surface-0);color:var(--text-primary)}
header{background:#4a1d5e;color:#fff;padding:22px 36px}header h1{margin:0;font-size:24px}header p{margin:5px 0 0;opacity:.88}
main{padding:18px 36px;max-width:1240px}.kpis{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin-bottom:12px}
.card{background:var(--surface-1);border-radius:10px;padding:14px 18px;box-shadow:0 1px 3px rgba(0,0,0,.07);margin-bottom:12px}
.v{font-size:26px;font-weight:700}.l{font-size:12.5px;color:var(--text-secondary)}.grid2{display:grid;grid-template-columns:1.25fr 1fr;gap:12px}
.grid3{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}
h2{font-size:15px;margin:0 0 8px}h3{font-size:13.5px;margin:0 0 4px}table{border-collapse:collapse;width:100%;font-size:12.5px}
td,th{padding:5px 6px;text-align:left;vertical-align:middle}th{color:var(--text-secondary);font-weight:600}
.hm td{text-align:center;border:2px solid #fff;font-weight:600}.hm td:first-child{text-align:left;font-weight:400}
.note{font-size:12px;color:var(--text-secondary);margin:6px 0 0}ul{margin:4px 0 8px;padding-left:18px;font-size:12.5px}
.idx{font-size:22px;font-weight:700}.seg{font-size:12px;color:var(--text-secondary)}
.leg{font-size:12px;color:var(--text-secondary);display:flex;gap:14px;margin-top:6px}.sw{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:4px;vertical-align:middle}
"""
RAMP = ["#fbf3fd", "#efd6f5", "#dcaeea", "#c27fd9", "#a04fc2", "#742f93"]  # one hue: darker = bigger gap
BUDGET = [("closes_top_gap", "closes a top-3 gap", "var(--series-3)"),
          ("other_expectations", "other expectations", "var(--series-1)"),
          ("theatre", "matches no consumer expectation", "var(--muted)")]


def _heat(results):
    head = "".join(f"<th style='text-align:center'>{E(r.name)}</th>" for r in results)
    rows = []
    for e in sorted(EXPECTATIONS, key=lambda e: -sum(r.gap[e.key] for r in results)):
        cells = []
        for r in results:
            g = r.gap[e.key]
            k = min(len(RAMP) - 1, int(g / 80 * (len(RAMP) - 1) + .5))
            ink = "#fff" if k >= 4 else "var(--text-primary)"
            cells.append(f"<td style='background:{RAMP[k]};color:{ink}' title='{E(r.name)}: delivers {r.delivery[e.key]:.0f}%, "
                         f"matters {r.importance[e.key]:.1f}/5 → gap {g:.0f}'>{g:.0f}</td>")
        rows.append(f"<tr><td>{E(e.promise)}</td>{''.join(cells)}</tr>")
    return f"<table class='hm'><tr><th>What customers expect</th>{head}</tr>{''.join(rows)}</table>"


def _budget(results, w=480, row_h=34, pl=120):
    h = 8 + row_h * len(results)
    g = []
    for i, r in enumerate(results):
        y, x = 6 + i * row_h, pl
        g.append(f'<text x="{pl - 8}" y="{y + 15}" font-size="12" text-anchor="end" fill="var(--text-primary)">{E(r.name)}</text>')
        for key, label, color in BUDGET:
            v = r.budget[key]
            width = v / 100 * (w - pl - 10)
            if v:
                g.append(f'<rect x="{x:.1f}" y="{y + 2}" width="{max(width - 2, 1):.1f}" height="20" rx="3" fill="{color}">'
                         f'<title>{E(r.name)}: {v}% {E(label)}</title></rect>')
                if width > 30:
                    ink = "#fff" if color != "var(--muted)" else "var(--text-primary)"
                    g.append(f'<text x="{x + 6:.1f}" y="{y + 16}" font-size="11.5" fill="{ink}">{v}%</text>')
            x += width
    legend = "".join(f'<span><span class="sw" style="background:{c}"></span>{E(l)}</span>' for _, l, c in BUDGET)
    return f'<svg viewBox="0 0 {w} {h}" width="100%">{"".join(g)}</svg><div class="leg">{legend}</div>'


def _company(r):
    segs = " · ".join(f"{E(SEGMENTS[s][0].split(' (')[0])} <b>{v:.0f}</b>" for s, v in r.segment_index.items())
    fixes = "".join(f"<h3>{i}. {E(BY_KEY[k].promise)} <span class='seg'>gap {g:.0f}</span></h3>"
                    f"<ul>{''.join(f'<li>{E(f)}</li>' for f in fails)}</ul>"
                    for i, (k, g, fails) in enumerate(r.fix_first, 1))
    theatre = [i["name"] for i in r.initiatives if not i["serves"]]
    return (f'<div class="card"><h2>{E(r.name)} <span class="seg">· {E(r.industry)}</span></h2>'
            f'<div class="idx">{r.index:.0f}<span class="seg"> / 100 gap index</span></div>'
            f'<div class="seg">By segment: {segs}</div><p class="note"><b>Fix first</b></p>{fixes}'
            f'<p class="note"><b>Spending on:</b> {E(", ".join(theatre))}, which no consumer expectation asks for '
            f'({r.budget["theatre"]}% of the AI budget).</p></div>')


def write_report(results, out: Path) -> Path:
    n = len(results)
    theatre = sum(r.budget["theatre"] for r in results) / n
    top = sum(r.budget["closes_top_gap"] for r in results) / n
    worst = max(EXPECTATIONS, key=lambda e: sum(r.gap[e.key] for r in results))
    kpi = lambda v, l: f'<div class="card"><div class="v">{v}</div><div class="l">{l}</div></div>'
    body = [f'<div class="kpis">{kpi(f"{sum(r.index for r in results) / n:.0f} / 100", "average AI Expectation Gap Index (0 = meets every expectation)")}'
            f'{kpi(f"{theatre:.0f}%", "of AI budget goes to features no consumer expectation asks for")}'
            f'{kpi(f"{top:.0f}%", "of AI budget goes to the customer&#39;s top-3 gaps")}'
            f'{kpi(E(worst.promise), "the widest gap across the three companies")}</div>']
    body.append(f'<div class="grid2"><div class="card"><h2>Gap by expectation (importance × what\'s missing)</h2>{_heat(results)}'
                f'<p class="note">Darker = bigger gap. Importance is blended from each company\'s customer mix.</p></div>'
                f'<div class="card"><h2>Where the AI budget goes</h2>{_budget(results)}'
                f'<p class="note">The budget mostly funds what looks impressive (avatars, AR, AI videos), while customers\' '
                f'biggest gaps are basics: reach a person, be right, remember me.</p></div></div>')
    body.append('<div class="grid3">' + "".join(_company(r) for r in results) + "</div>")
    doc = (f'<!doctype html><html><head><meta charset="utf-8"><title>AI Expectation Gap report</title><style>{CSS}</style></head>'
           f'<body class="viz-root"><header><h1>The AI Expectation Gap: what customers now expect, and where companies fall short</h1>'
           f'<p>10 expectations from consumer research, a 30-check company audit, scores by customer segment, and a check on where the AI budget goes.</p>'
           f'</header><main>{"".join(body)}<p class="note">Companies are synthetic. Consumer evidence: Salesforce (2024), Gartner (2024), Adobe (2026). '
           f'Segment weights are assumptions you can change.</p></main></body></html>')
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(doc, encoding="utf-8")
    return out
