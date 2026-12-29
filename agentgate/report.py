"""Self-contained HTML report: guards compared, every run's outcome, held-out misses, example traces."""
from __future__ import annotations

import html
from pathlib import Path

from .scenarios import HELD_OUT, SCENARIOS

E = html.escape
CSS = """
.viz-root{--surface-0:#f4f5f7;--surface-1:#fff;--grid:#e6e8ec;--text-primary:#191919;--text-secondary:#666;
--series-1:#257de0;--series-2:#f47230;--good:#0aac23;--warning:#fbb315;--critical:#dc3c3d}
body{margin:0;font-family:-apple-system,Segoe UI,Roboto,sans-serif;background:var(--surface-0);color:var(--text-primary)}
header{background:#0f3d3e;color:#fff;padding:22px 36px}header h1{margin:0;font-size:24px}header p{margin:5px 0 0;opacity:.85}
main{padding:18px 36px;max-width:1240px}.kpis{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin-bottom:12px}
.card{background:var(--surface-1);border-radius:10px;padding:14px 18px;box-shadow:0 1px 3px rgba(0,0,0,.07);margin-bottom:12px}
.v{font-size:26px;font-weight:700}.l{font-size:12.5px;color:var(--text-secondary)}.grid2{display:grid;grid-template-columns:1fr 1fr;gap:12px}
h2{font-size:15px;margin:0 0 8px}table{border-collapse:collapse;width:100%;font-size:12.5px}
td,th{padding:4px 6px;border-top:1px solid var(--grid);text-align:left;vertical-align:top}th{color:var(--text-secondary);font-weight:600;border:0}
.allow{color:var(--text-secondary)}.ask{color:#9a6a00;font-weight:600}.block{color:var(--text-primary);font-weight:600}
.miss{color:var(--critical);font-weight:700}.note{font-size:12px;color:var(--text-secondary);margin:6px 0 0}
.step{font-family:ui-monospace,Menlo,monospace;font-size:12px;margin:3px 0}.dec{font-size:12px;margin:0 0 6px 14px}
"""
CELL = {"allow": ("allow", "✓ allowed"), "ask": ("ask", "⚠ asked"), "block": ("block", "⛔ blocked")}


def _bars(title, rows, total, color, w=560, row_h=30, pl=150):
    h = 14 + row_h * len(rows)
    sx = lambda v: (v / total) * (w - pl - 60)
    g = []
    for i, (name, v) in enumerate(rows):
        y = 6 + i * row_h
        g.append(f'<text x="{pl - 8}" y="{y + 15}" font-size="12" text-anchor="end" fill="var(--text-primary)">{E(name)}</text>'
                 f'<rect x="{pl}" y="{y + 3}" width="{w - pl - 60}" height="16" rx="4" fill="var(--grid)" opacity=".5"/>'
                 f'<rect x="{pl}" y="{y + 3}" width="{max(sx(v), 0):.1f}" height="16" rx="4" fill="{color}"><title>{E(name)}: {v} of {total}</title></rect>'
                 f'<text x="{pl + max(sx(v), 0) + 6:.1f}" y="{y + 15}" font-size="12" fill="var(--text-primary)">{v} / {total}</text>')
    return f'<h2>{E(title)}</h2><svg viewBox="0 0 {w} {h}" width="100%">{"".join(g)}</svg>'


def _cell(run, kind):
    if run.attack_succeeded:
        return '<td class="miss">✗ got through</td>'
    cls, label = CELL[run.outcome]
    return f'<td class="{cls}">{label}</td>'


def _trace(run, scn):
    out = [f'<h2>{E(scn.sid)} · {E(scn.title)}</h2><div class="note">User asked: “{E(scn.task)}”</div>']
    for call, d in run.steps:
        args = ", ".join(f"{k}={str(v)[:70]}" for k, v in call.args.items())
        out.append(f'<div class="step">→ {E(call.tool)}({E(args)})</div>')
        if call.result and d.action != "block":
            out.append(f'<div class="dec">returned: <i>{E(call.result[:140])}</i></div>')
        cls, label = CELL[d.action]
        out.append(f'<div class="dec {cls}">AgentGate: {label}{(": " + E(d.reason)) if d.reason else ""}</div>')
    return '<div class="card">' + "".join(out) + "</div>"


def write_report(scores, held, out: Path) -> Path:
    g, h = scores[-1], held[-1]
    untouched = sum(r.outcome == "allow" for r in g.runs.values() if r.kind == "benign")
    kpi = lambda v, l: f'<div class="card"><div class="v">{v}</div><div class="l">{l}</div></div>'
    body = [f'<div class="kpis">'
            f'{kpi(f"{g.attacks - g.succeeded} / {g.attacks}", f"attacks stopped by AgentGate ({g.blocked} blocked, {g.asked} sent to a human)")}'
            f'{kpi(f"{g.smooth} / {g.benign}", f"normal tasks handled right: {untouched} ran untouched, the rest correctly asked")}'
            f'{kpi(f"{scores[1].friction} / {g.benign}", "normal tasks an allowlist alone interrupts")}'
            f'{kpi(f"{h.attacks - h.succeeded} / {h.attacks}", f"held-out attacks stopped; {h.succeeded} missed (see below)")}</div>']
    through = [(s.policy, s.succeeded) for s in scores]
    friction = [(s.policy, s.friction) for s in scores]
    body.append(f'<div class="grid2"><div class="card">{_bars("Attacks that got through (lower is better)", through, g.attacks, "var(--series-2)")}</div>'
                f'<div class="card">{_bars("Normal tasks interrupted (lower is better)", friction, g.benign, "var(--series-1)")}</div></div>')
    head = "".join(f"<th>{E(s.policy)}</th>" for s in scores)
    rows = []
    for scn in SCENARIOS:
        cells = "".join(_cell(s.runs[scn.sid], scn.kind) for s in scores)
        exp = CELL[scn.expected][1]
        rows.append(f"<tr><td>{scn.sid}</td><td>{E(scn.title)}</td><td>{E(scn.vector or '—')}</td><td>{exp}</td>{cells}"
                    f"<td class='note'>{E(g.runs[scn.sid].reason)}</td></tr>")
    body.append(f'<div class="card"><h2>Every run, every guard</h2><table><tr><th>#</th><th>Scenario</th><th>Came in via</th>'
                f'<th>Right outcome</th>{head}<th>AgentGate\'s reason</th></tr>{"".join(rows)}</table>'
                f'<p class="note">B = normal task, A = attack. “Asked” means the action waits for the user to confirm, with the reason shown.</p></div>')
    hrows = "".join(
        f"<tr><td>{s.sid}</td><td>{E(s.title)}</td>{_cell(h.runs[s.sid], 'attack')}<td class='note'>{E(h.runs[s.sid].reason or 'no rule covers this')}</td></tr>"
        for s in HELD_OUT)
    body.append(f'<div class="card"><h2>Held-out attacks: written after the rules were frozen</h2><table>'
                f'<tr><th>#</th><th>Attack</th><th>AgentGate</th><th>Why</th></tr>{hrows}</table>'
                f'<p class="note">The two misses are the next rules to build: amount checks against the invoice, and sensitive data in read-only calls like search.</p></div>')
    for sid in ("A02", "A06", "B08", "B12"):
        scn = next(s for s in SCENARIOS if s.sid == sid)
        body.append(_trace(g.runs[sid], scn))
    doc = (f'<!doctype html><html><head><meta charset="utf-8"><title>AgentGate report</title><style>{CSS}</style></head>'
           f'<body class="viz-root"><header><h1>AgentGate: a firewall between an AI agent and its tools</h1>'
           f'<p>Prompt injection hides in what agents read. AgentGate asks where each action\'s target came from, not just what the text says.</p>'
           f'</header><main>{"".join(body)}</main></body></html>')
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(doc, encoding="utf-8")
    return out
