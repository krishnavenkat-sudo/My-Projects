"""Self-contained HTML report: a learner's plan, and the company's skills-gap heatmap and module demand."""
from __future__ import annotations

import html
from pathlib import Path

from .curriculum import LEVELS, ROLES, SKILLS

E = html.escape
SHORT = {"basics": "Agent basics", "context": "Instructions & context", "tools": "Tools & connections",
         "trust": "Trust & safety", "redesign": "Work redesign"}
CSS = """
.viz-root{--surface-0:#f4f5f7;--surface-1:#fff;--grid:#e6e8ec;--text-primary:#191919;--text-secondary:#666;--series-1:#257de0;--series-2:#f47230}
body{margin:0;font-family:-apple-system,Segoe UI,Roboto,sans-serif;background:var(--surface-0);color:var(--text-primary)}
header{background:#14365e;color:#fff;padding:22px 36px}header h1{margin:0;font-size:24px}header p{margin:5px 0 0;opacity:.85}
main{padding:18px 36px;max-width:1240px}.kpis{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin-bottom:12px}
.card{background:var(--surface-1);border-radius:10px;padding:14px 18px;box-shadow:0 1px 3px rgba(0,0,0,.07);margin-bottom:12px}
.v{font-size:26px;font-weight:700}.l{font-size:12.5px;color:var(--text-secondary)}.grid2{display:grid;grid-template-columns:1fr 1fr;gap:12px}
h2{font-size:15px;margin:0 0 8px}table{border-collapse:collapse;width:100%;font-size:12.5px}
td,th{padding:5px 6px;border-top:1px solid var(--grid);text-align:left;vertical-align:top}th{color:var(--text-secondary);font-weight:600;border:0}
.hm td{text-align:center;border:2px solid #fff;font-weight:600}.hm td:first-child{text-align:left;font-weight:400}
.week{display:grid;grid-template-columns:70px 1fr;gap:8px;border-top:1px solid var(--grid);padding:6px 0;font-size:12.5px}
.wk{font-weight:700;color:var(--text-secondary)}.mod b{font-weight:600}.res{color:var(--text-secondary);font-size:12px}
.lab{display:inline-block;background:#e8f1fc;color:#14365e;border-radius:4px;padding:0 5px;font-size:11px;margin-left:4px}
.note{font-size:12px;color:var(--text-secondary);margin:6px 0 0}
"""
RAMP = ["#eef4fc", "#cfe0f7", "#9cc1ef", "#5f9be2", "#257de0", "#1a5aa6"]  # one hue, light → dark


def _heat(gaps):
    hi = max(v for g in gaps.values() for v in g.values()) or 1
    head = "".join(f"<th style='text-align:center'>{E(SHORT[s])}</th>" for s in SKILLS)
    rows = []
    for r, g in gaps.items():
        cells = []
        for s in SKILLS:
            v = g[s]
            k = min(len(RAMP) - 1, int(v / hi * (len(RAMP) - 1) + .5))
            ink = "#fff" if k >= 4 else "var(--text-primary)"
            cells.append(f"<td style='background:{RAMP[k]};color:{ink}' title='{E(ROLES[r].name)} · {E(SHORT[s])}: "
                         f"{v:.1f} levels short on average'>{v:.1f}</td>")
        rows.append(f"<tr><td>{E(ROLES[r].name)}</td>{''.join(cells)}</tr>")
    return f"<table class='hm'><tr><th></th>{head}</tr>{''.join(rows)}</table>"


def _demand(demand, people, w=560, row_h=26, pl=275):
    rows = demand[1:9]  # the capstone is for everyone; show the rest
    h = 10 + row_h * len(rows)
    sx = lambda n: n / people * (w - pl - 70)
    g = []
    for i, (m, n) in enumerate(rows):
        y = 4 + i * row_h
        g.append(f'<text x="{pl - 8}" y="{y + 14}" font-size="11.5" text-anchor="end" fill="var(--text-primary)">{E(m.mid + " " + m.title)}</text>'
                 f'<rect x="{pl}" y="{y + 3}" width="{sx(n):.1f}" height="15" rx="4" fill="var(--series-1)"><title>{E(m.title)}: {n} of {people} people</title></rect>'
                 f'<text x="{pl + sx(n) + 6:.1f}" y="{y + 14}" font-size="11.5" fill="var(--text-primary)">{n}</text>')
    return f'<svg viewBox="0 0 {w} {h}" width="100%">{"".join(g)}</svg>'


def write_report(plan, s, out: Path) -> Path:
    role = ROLES[plan.role]
    worst_role, worst_skill = max(((r, k) for r, g in s["gaps"].items() for k in g), key=lambda x: s["gaps"][x[0]][x[1]])
    kpi = lambda v, l: f'<div class="card"><div class="v">{v}</div><div class="l">{l}</div></div>'
    avg_h = s["total_hours"] / s["people"]
    worst_gap = s["gaps"][worst_role][worst_skill]
    body = [f'<div class="kpis">{kpi(s["people"], "employees took the 15-question skills check (synthetic)")}'
            f'{kpi(f"{avg_h:.0f} h", "average learning per person to reach their role target")}'
            f'{kpi(str(s["median_weeks"]) + " weeks", "median plan length at 3 hours a week")}'
            f'{kpi(SHORT[worst_skill], f"biggest gap: {ROLES[worst_role].name}, {worst_gap:.1f} levels short on average")}</div>']
    body.append(f'<div class="grid2"><div class="card"><h2>Where each team is short (average levels below its role target)</h2>{_heat(s["gaps"])}'
                f'<p class="note">Darker = bigger gap. Levels: 0 new, 1 aware, 2 practitioner, 3 builder. Targets differ by role.</p></div>'
                f'<div class="card"><h2>Modules most people need: run these as live cohorts</h2>{_demand(s["demand"], s["people"])}'
                f'<p class="note">Out of {s["people"]}. Everyone also does the capstone on their own process.</p></div></div>')
    skills = "".join(f"<tr><td>{E(SHORT[k])}</td><td>{LEVELS[plan.current.get(k, 0)]}</td><td>{LEVELS[plan.target[k]]}</td>"
                     f"<td>{'✓ there' if plan.current.get(k, 0) >= plan.target[k] else f'{plan.target[k] - plan.current.get(k, 0)} to go'}</td></tr>"
                     for k in SKILLS)
    weeks = "".join(
        f'<div class="week"><div class="wk">Week {i}</div><div>' + "".join(
            f'<div class="mod"><b>{E(m.mid)} {E(m.title)}</b> · {m.hours:g} h'
            + (f'<span class="lab">lab {m.lab}</span>' if m.lab else "")
            + f'<div class="res">{E(m.resource)}</div></div>' for m in w) + "</div></div>"
        for i, w in enumerate(plan.weeks, 1))
    body.append(f'<div class="grid2"><div class="card"><h2>Sample learner: {E(role.name)}, uses chatbots, never set up an agent</h2>'
                f'<table><tr><th>Skill</th><th>Now</th><th>Target</th><th></th></tr>{skills}</table>'
                f'<p class="note"><b>Practise on:</b> {E(role.practice)}</p><p class="note"><b>Capstone:</b> {E(role.capstone)}</p></div>'
                f'<div class="card"><h2>Their plan: {plan.hours:g} hours over {len(plan.weeks)} weeks</h2>{weeks}</div></div>')
    doc = (f'<!doctype html><html><head><meta charset="utf-8"><title>AgentPath report</title><style>{CSS}</style></head>'
           f'<body class="viz-root"><header><h1>AgentPath: learning AI agents at work, role by role</h1>'
           f'<p>A 15-question skills check, a week-by-week plan with free courses and hands-on labs, and a skills-gap view for L&amp;D.</p>'
           f'</header><main>{"".join(body)}</main></body></html>')
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(doc, encoding="utf-8")
    return out
