"""Self-contained HTML report: the autonomy dial per process, value vs 'full autonomy everywhere', and why."""
from __future__ import annotations

import html
from pathlib import Path

from .model import LEVELS, inr, outcome

E = html.escape
CSS = """
.viz-root{--surface-0:#f4f5f7;--surface-1:#fff;--grid:#e6e8ec;--text-primary:#191919;--text-secondary:#666;
--series-1:#257de0;--series-2:#f47230;--series-3:#00b894;--series-4:#6a4ce2;--muted:#c9ccd1}
body{margin:0;font-family:-apple-system,Segoe UI,Roboto,sans-serif;background:var(--surface-0);color:var(--text-primary)}
header{background:#1b3a2f;color:#fff;padding:22px 36px}header h1{margin:0;font-size:24px}header p{margin:5px 0 0;opacity:.88}
main{padding:18px 36px;max-width:1240px}.kpis{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin-bottom:12px}
.card{background:var(--surface-1);border-radius:10px;padding:14px 18px;box-shadow:0 1px 3px rgba(0,0,0,.07);margin-bottom:12px}
.v{font-size:26px;font-weight:700}.l{font-size:12.5px;color:var(--text-secondary)}.grid2{display:grid;grid-template-columns:1fr 1fr;gap:12px}
h2{font-size:15px;margin:0 0 8px}table{border-collapse:collapse;width:100%;font-size:12.5px}
td,th{padding:5px 6px;border-top:1px solid var(--grid);text-align:left;vertical-align:middle}th{color:var(--text-secondary);font-weight:600;border:0}
.dial{display:flex;gap:2px;min-width:100px}.dial span{width:22px;height:10px;border-radius:2px;background:var(--grid)}.dial span.on{background:var(--series-1)}
.note{font-size:12px;color:var(--text-secondary);margin:6px 0 0}.leg{font-size:12px;color:var(--text-secondary);display:flex;gap:14px;margin-top:6px}
.sw{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:4px;vertical-align:middle}
"""
L = inr


def _dial(level):
    return '<div class="dial">' + "".join(f'<span class="{"on" if i <= level else ""}" title="{E(LEVELS[i])}"></span>'
                                          for i in range(1, len(LEVELS))) + "</div>"


def _value_chart(rows, w=600, row_h=34, pl=262):
    """rows: (name, recommended value, full-auto value). Bars from a zero line; negatives go left."""
    lo = min(0, min(min(a, b) for _, a, b in rows))
    hi = max(max(a, b) for _, a, b in rows)
    sx = lambda v: pl + (v - lo) / (hi - lo) * (w - pl - 70)
    h = 16 + row_h * len(rows)
    g = [f'<line x1="{sx(0):.1f}" x2="{sx(0):.1f}" y1="4" y2="{h - 8}" stroke="var(--text-secondary)" stroke-width="1"/>']
    for i, (name, rec, auto) in enumerate(rows):
        y = 6 + i * row_h
        g.append(f'<text x="{pl - 8}" y="{y + 16}" font-size="11.5" text-anchor="end" fill="var(--text-primary)">{E(name)}</text>')
        for j, (v, color, label) in enumerate(((rec, "var(--series-1)", "evidence-based"), (auto, "var(--series-2)", "full autonomy everywhere"))):
            x0, x1 = sorted((sx(0), sx(v)))
            yy = y + 2 + j * 13
            g.append(f'<rect x="{x0:.1f}" y="{yy}" width="{max(x1 - x0, 1):.1f}" height="11" rx="3" fill="{color}">'
                     f'<title>{E(name)}, {label}: {L(v)} a year</title></rect>')
            if v >= 0:
                g.append(f'<text x="{x1 + 4:.1f}" y="{yy + 10}" font-size="10.5" fill="var(--text-secondary)">{L(v)}</text>')
            elif x1 - x0 > 60:  # a loss: label inside the bar, so it never runs into the process name
                g.append(f'<text x="{x0 + 5:.1f}" y="{yy + 9.5}" font-size="10" fill="#fff" font-weight="600">{L(v)}</text>')
            else:
                g.append(f'<text x="{sx(0) + 4:.1f}" y="{yy + 10}" font-size="10.5" fill="var(--text-secondary)">{L(v)}</text>')
    return f'<svg viewBox="0 0 {w} {h}" width="100%">{"".join(g)}</svg>'


def _breakdown(p, w=580, row_h=30, pl=110):
    acc = p.pilot_ok / p.pilot_n
    outs = [outcome(p, lv, acc) for lv in range(len(LEVELS))]
    hi = max(o.cost for o in outs)
    parts = [("people", "people time", "var(--series-1)"), ("agent", "agent runs", "var(--series-3)"),
             ("fixed", "platform", "var(--series-4)"), ("error", "errors that get through", "var(--series-2)")]
    h = 8 + row_h * len(outs)
    g = []
    for i, o in enumerate(outs):
        y, x = 4 + i * row_h, pl
        g.append(f'<text x="{pl - 8}" y="{y + 15}" font-size="11.5" text-anchor="end" fill="var(--text-primary)">{E(LEVELS[i])}</text>')
        for attr, label, color in parts:
            v = getattr(o, attr)
            width = v / hi * (w - pl - 160)
            if width >= 1:
                g.append(f'<rect x="{x:.1f}" y="{y + 3}" width="{max(width - 2, 1):.1f}" height="16" rx="3" fill="{color}">'
                         f'<title>{E(LEVELS[i])}: {E(label)} ₹{v:,.0f}</title></rect>')
            x += width
        mark = "" if o.within_risk else " ⚠ over risk cap"
        g.append(f'<text x="{x + 6:.1f}" y="{y + 15}" font-size="11" fill="var(--text-primary)">₹{o.cost:,.0f}{mark}</text>')
    legend = "".join(f'<span><span class="sw" style="background:{c}"></span>{E(l)}</span>' for _, l, c in parts)
    return f'<svg viewBox="0 0 {w} {h}" width="100%">{"".join(g)}</svg><div class="leg">{legend}</div>'


def write_report(decisions, out: Path) -> Path:
    from .cli import full_auto_value
    by = {d.process.key: d for d in decisions}
    total = sum(d.saving_year[1] for d in decisions)
    hype = sum(full_auto_value(d.process) for d in decisions)
    approve = sum(d.level == 2 for d in decisions)
    held = sum(d.naive_level > d.level for d in decisions)
    kpi = lambda v, l: f'<div class="card"><div class="v">{v}</div><div class="l">{l}</div></div>'
    body = [f'<div class="kpis">{kpi(L(total), "a year from the evidence-based plan (median of 4,000 simulations)")}'
            f'{kpi(L(hype), "a year if every process went to full autonomy, with the losses counted")}'
            f'{kpi(f"{approve} of {len(decisions)}", "processes where a person should still approve every case")}'
            f'{kpi(held, "processes where the pilot looks good enough for more autonomy, but the evidence isn&#39;t there yet")}</div>']
    rows = [(d.process.name, d.saving_year[1], full_auto_value(d.process)) for d in decisions]
    body.append(f'<div class="grid2"><div class="card"><h2>Value per year: evidence-based vs full autonomy everywhere</h2>'
                f'{_value_chart(rows)}<div class="leg"><span><span class="sw" style="background:var(--series-1)"></span>evidence-based</span>'
                f'<span><span class="sw" style="background:var(--series-2)"></span>full autonomy everywhere</span></div></div>'
                f'<div class="card"><h2>Why: NDA clause review, cost per case at each level</h2>{_breakdown(by["nda"].process)}'
                f'<p class="note">An uncaught error in an NDA costs ₹2,00,000. At 95% pilot accuracy, the agent saves people time '
                f'but the errors that get through cost far more. A lawyer approving each draft is the cheapest safe option.</p></div></div>')
    trs = []
    for d in decisions:
        p = d.process
        nxt = d.level + 1 if d.level + 1 < len(LEVELS) else None
        unlock = ""
        if d.unlock:
            lv, n = d.unlock
            months = (n - p.pilot_n) / p.volume
            unlock = f"{LEVELS[lv]} after ~{n:,} pilot cases" + (f" ({months:.0f} months of volume)" if months >= 1 else "")
        lo, mid, hi = d.saving_year
        val = f"{L(mid)} <span class='note'>({L(lo)}–{L(hi)})</span>" if d.level else "—"
        safe_next = f"{d.p_safe[nxt]:.0%}" if nxt is not None else "—"
        trs.append(f"<tr><td>{E(p.name)}</td><td>{p.pilot_ok}/{p.pilot_n}</td><td>{_dial(d.level)}</td><td><b>{E(LEVELS[d.level])}</b></td>"
                   f"<td>{val}</td><td>{safe_next}</td><td class='note'>{E(unlock)}</td></tr>")
    body.append('<div class="card"><h2>The autonomy dial, process by process</h2><table><tr><th>Process</th><th>Pilot right</th>'
                '<th colspan="2">Recommended level</th><th>Value / year (P10–P90)</th><th>Chance the next level stays within risk</th><th>To unlock more autonomy</th></tr>'
                + "".join(trs) + '</table><p class="note">Dial: assist → approve each → spot-check → full autonomy. A level is '
                'recommended only if it stays within the risk cap in 90% of simulations and saves money in 80%.</p></div>')
    doc = (f'<!doctype html><html><head><meta charset="utf-8"><title>Autonomy Dial report</title><style>{CSS}</style></head>'
           f'<body class="viz-root"><header><h1>Autonomy Dial: how much should an AI agent do on its own?</h1>'
           f'<p>Cost per case at five levels of autonomy, counting the errors nobody catches, with autonomy earned by pilot evidence.</p>'
           f'</header><main>{"".join(body)}<p class="note">All processes, costs and pilot results are synthetic, in ₹.</p></main></body></html>')
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(doc, encoding="utf-8")
    return out
