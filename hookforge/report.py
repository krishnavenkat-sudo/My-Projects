"""Self-contained HTML report: before/after scores, best hooks per platform, why they won, what the gate refused."""
from __future__ import annotations

import html
from pathlib import Path

from .grade import PLATFORMS, WEIGHTS

E = html.escape
CSS = """
.viz-root{--surface-0:#f4f5f7;--surface-1:#fff;--grid:#e6e8ec;--text-primary:#191919;--text-secondary:#666;
--series-1:#257de0;--series-2:#f47230;--good:#0aac23;--critical:#dc3c3d}
body{margin:0;font-family:-apple-system,Segoe UI,Roboto,sans-serif;background:var(--surface-0);color:var(--text-primary)}
header{background:#3b1d6e;color:#fff;padding:22px 36px}header h1{margin:0;font-size:24px}header p{margin:5px 0 0;opacity:.85}
main{padding:18px 36px;max-width:1240px}.kpis{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin-bottom:12px}
.card{background:var(--surface-1);border-radius:10px;padding:14px 18px;box-shadow:0 1px 3px rgba(0,0,0,.07);margin-bottom:12px}
.v{font-size:26px;font-weight:700}.l{font-size:12.5px;color:var(--text-secondary)}
h2{font-size:15px;margin:0 0 8px}h3{font-size:13px;margin:10px 0 4px;color:var(--text-secondary);text-transform:uppercase;letter-spacing:.04em}
.opener{background:#fdf0f0;border-left:3px solid var(--critical);padding:6px 10px;font-size:13px;margin:4px 0}
.hook{border-left:3px solid var(--series-1);padding:5px 10px;margin:4px 0;font-size:13.5px}
.score{display:inline-block;min-width:32px;font-weight:700}.tag{font-size:11.5px;color:var(--text-secondary)}
.rej{font-size:12.5px;margin:3px 0}.rej b{color:var(--critical)}.grid3{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}
.bar{display:flex;height:8px;border-radius:4px;overflow:hidden;background:var(--grid);margin-top:3px;gap:2px}
.leg{font-size:12px;color:var(--text-secondary);display:flex;gap:14px;margin-top:4px}.dot{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:4px;vertical-align:middle}
details{font-size:12px;color:var(--text-secondary)}ol{margin:4px 0;padding-left:18px}
"""
PART_COLOR = {"specific": "#257de0", "curiosity": "#f47230", "length": "#00b894", "clarity": "#6a4ce2", "fresh": "#9aa0a6"}


def _dumbbell(rows, w=1160, row_h=34, pl=200, pr=40):
    h = 30 + row_h * len(rows)
    sx = lambda v: pl + v / 100 * (w - pl - pr)
    g = []
    for v in range(0, 101, 20):
        g.append(f'<line x1="{sx(v):.0f}" x2="{sx(v):.0f}" y1="8" y2="{h - 20}" stroke="var(--grid)"/>'
                 f'<text x="{sx(v):.0f}" y="{h - 6}" font-size="10.5" text-anchor="middle" fill="var(--text-secondary)">{v}</text>')
    for i, (name, a, b) in enumerate(rows):
        y = 20 + i * row_h
        g.append(f'<text x="{pl - 10}" y="{y + 4}" font-size="12" text-anchor="end" fill="var(--text-primary)">{E(name)}</text>'
                 f'<line x1="{sx(a):.1f}" x2="{sx(b):.1f}" y1="{y}" y2="{y}" stroke="var(--grid)" stroke-width="4"/>'
                 f'<circle cx="{sx(a):.1f}" cy="{y}" r="6" fill="var(--series-2)" stroke="#fff" stroke-width="2"><title>Your opener: {a:.0f}</title></circle>'
                 f'<circle cx="{sx(b):.1f}" cy="{y}" r="6" fill="var(--series-1)" stroke="#fff" stroke-width="2"><title>Agent best: {b:.0f}</title></circle>'
                 f'<text x="{sx(a) - 10:.1f}" y="{y + 4}" font-size="11" text-anchor="end" fill="var(--text-secondary)">{a:.0f}</text>'
                 f'<text x="{sx(b) + 10:.1f}" y="{y + 4}" font-size="11" fill="var(--text-primary)">{b:.0f}</text>')
    return f'<svg viewBox="0 0 {w} {h}" width="100%">{"".join(g)}</svg>'


def _bar(parts):
    return '<div class="bar">' + "".join(
        f'<span style="width:{WEIGHTS[k] * v:.1f}%;background:{PART_COLOR[k]}" title="{k}: {WEIGHTS[k] * v:.0f}/{WEIGHTS[k]}"></span>'
        for k, v in parts.items()) + "</div>"


def write_report(results, out: Path) -> Path:
    rows, n_hooks, n_rej = [], 0, 0
    for name, r in results:
        best = r.picks["linkedin"][0] if r.picks["linkedin"] else None
        rows.append((name.replace(".md", ""), r.grades[(r.facts.opener, "linkedin")].total,
                     r.g(best, "linkedin").total if best else 0))
        n_hooks += len(r.hooks)
        n_rej += len(r.rejected)
    avg_a = sum(a for _, a, _ in rows) / len(rows)
    avg_b = sum(b for _, _, b in rows) / len(rows)
    kpi = lambda v, l: f'<div class="card"><div class="v">{v}</div><div class="l">{l}</div></div>'
    body = [f'<div class="kpis">{kpi(f"{avg_a:.0f} → {avg_b:.0f}", "average LinkedIn hook score: your opener → agent best")}'
            f'{kpi(len(results), "drafts")}{kpi(n_hooks, "hooks written and graded")}'
            f'{kpi(n_rej, "hooks refused: they claimed facts the draft never said")}</div>']
    body.append('<div class="card"><h2>Your opener vs the agent\'s best LinkedIn hook (score out of 100)</h2>'
                + _dumbbell(rows)
                + '<div class="leg"><span><span class="dot" style="background:var(--series-2)"></span>your opener</span>'
                  '<span><span class="dot" style="background:var(--series-1)"></span>agent best</span>'
                  '<span>Score = specific 25 + curiosity 25 + length fit 20 + clarity 15 + no clichés 15</span></div></div>')
    for name, r in results:
        og = r.grades[(r.facts.opener, "linkedin")]
        cols = []
        for p in PLATFORMS:
            hs = "".join(
                f'<div class="hook"><span class="score">{r.g(h, p).total:.0f}</span>{E(h.text)}'
                f'<div class="tag">{E(h.pattern)}{" · fixed by " + E(h.tool) if h.tool else ""}'
                f'{" · by " + E(h.source) if h.source != "rules" else ""}</div>{_bar(r.g(h, p).parts)}</div>'
                for h in r.picks[p])
            cols.append(f'<div><h3>{p}</h3>{hs}</div>')
        rej = "".join(f'<div class="rej"><b>✗ refused</b> “{E(h.text)}” — {E("; ".join(g.problems[:2]))}</div>'
                      for h, g in r.rejected)
        trace = "".join(f"<li>{E(t)}</li>" for t in r.trace)
        body.append(f'<div class="card"><h2>{E(name)}</h2>'
                    f'<div class="opener"><span class="score">{og.total:.0f}</span>Your opener: “{E(r.facts.opener)}”'
                    f'<div class="tag">{E("; ".join(og.problems) or "no problems found")}</div></div>'
                    f'<div class="grid3">{"".join(cols)}</div>{rej}'
                    f'<details><summary>Agent trace ({len(r.trace)} steps)</summary><ol>{trace}</ol></details></div>')
    legend = " ".join(f'<span><span class="dot" style="background:{c}"></span>{k}</span>' for k, c in PART_COLOR.items())
    doc = (f'<!doctype html><html><head><meta charset="utf-8"><title>HookForge report</title><style>{CSS}</style></head>'
           f'<body class="viz-root"><header><h1>HookForge: the first line decides if anyone reads the rest</h1>'
           f'<p>An agent writes hooks from your draft, grades them per platform, fixes the weakest part, and refuses any hook '
           f'that says something your draft doesn\'t.</p></header><main>{"".join(body)}'
           f'<div class="leg">Bar segments: {legend}</div></main></body></html>')
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(doc, encoding="utf-8")
    return out
