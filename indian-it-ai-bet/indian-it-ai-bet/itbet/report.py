"""Self-contained HTML report with inline SVG charts (no dependencies)."""
from __future__ import annotations

import html
import math
from pathlib import Path

from .model import MODELS, Firm, break_even_adoption, cagr, no_ai_headcount, sensitivity, sweep

SERIES = {"tm": "var(--s1)", "outcome": "var(--s2)", "pivot": "var(--s3)"}

CSS = """
.viz-root{color-scheme:light;--bg:#f6f7f9;--surface:#ffffff;--text:#191919;--text2:#666666;--grid:#e6e8ec;
--axis:#b5bac3;--s1:#257de0;--s2:#f47230;--s3:#00b894;--good:#1b6b3a;--bad:#a4161a;--hero:#264653}
@media (prefers-color-scheme:dark){:root:where(:not([data-theme="light"])) .viz-root{color-scheme:dark;--bg:#111214;
--surface:#191919;--text:#efefef;--text2:#9c9c9c;--grid:#2c2e33;--axis:#4a4e55;--s1:#338ced;--s2:#e76624;--s3:#00a888;
--good:#5cc98a;--bad:#f07d7e;--hero:#1d3640}}
body{margin:0}.viz-root{font-family:-apple-system,Segoe UI,Roboto,sans-serif;background:var(--bg);color:var(--text);min-height:100vh}
header{background:var(--hero);color:#fff;padding:24px 40px}header h1{margin:0;font-size:26px}
header p{margin:6px 0 0;opacity:.85;max-width:980px}main{padding:22px 40px;max-width:1200px}
.card{background:var(--surface);border-radius:10px;padding:16px 18px;box-shadow:0 1px 3px rgba(0,0,0,.08);margin-bottom:16px}
h2{font-size:17px;margin:0 0 4px}.sub{color:var(--text2);font-size:13px;margin:0 0 12px}
table{width:100%;border-collapse:collapse;font-size:13px;font-variant-numeric:tabular-nums}
th,td{padding:7px 8px;text-align:right;border-top:1px solid var(--grid)}th{color:var(--text2);font-weight:600;border:0}
td:first-child,th:first-child,td:nth-child(2),th:nth-child(2){text-align:left}
.ok{color:var(--good);font-weight:700}.no{color:var(--bad);font-weight:700}
.row{display:flex;gap:16px;flex-wrap:wrap}.row>.card{flex:1;min-width:340px}
.legend{display:flex;gap:18px;font-size:13px;color:var(--text);margin:4px 0 8px}
.legend i{display:inline-block;width:14px;height:3px;border-radius:2px;vertical-align:middle;margin-right:6px}
svg text{font-family:inherit;fill:var(--text2);font-size:12px}svg .lbl{fill:var(--text);font-size:13px;font-weight:600}
.tip{position:fixed;pointer-events:none;background:var(--surface);color:var(--text);border:1px solid var(--grid);
border-radius:6px;padding:6px 9px;font-size:12px;box-shadow:0 2px 8px rgba(0,0,0,.15);display:none;white-space:nowrap}
.kpis{display:flex;gap:16px;flex-wrap:wrap}.kpi{flex:1;min-width:220px}.kpi b{display:block;font-size:30px;margin:2px 0}
.kpi span{color:var(--text2);font-size:13px}
"""

JS = """
const tip=document.querySelector('.tip');
document.querySelectorAll('[data-tip]').forEach(el=>{
 el.addEventListener('mousemove',e=>{tip.innerHTML=el.dataset.tip;tip.style.display='block';
  tip.style.left=(e.clientX+12)+'px';tip.style.top=(e.clientY+12)+'px'});
 el.addEventListener('mouseleave',()=>tip.style.display='none');});
"""


def _legend() -> str:
    return "<div class='legend'>" + "".join(
        f"<span><i style='background:{SERIES[k]}'></i>{html.escape(v)}</span>" for k, v in MODELS.items()) + "</div>"


def _bet_chart(firm: Firm) -> str:
    W, H, L, R, T, B = 1100, 420, 54, 190, 22, 44
    curves = {k: sweep(firm, k, points=41) for k in MODELS}
    xmax = max(x for c in curves.values() for x, _ in c)
    ys = [y for c in curves.values() for _, y in c] + [firm.priced_in_growth]
    ylo, yhi = min(ys) - 0.005, max(ys) + 0.005
    ylo, yhi = math.floor(ylo * 50) / 50, math.ceil(yhi * 50) / 50
    X = lambda x: L + (W - L - R) * x / xmax
    Y = lambda y: T + (H - T - B) * (yhi - y) / (yhi - ylo)
    g = []
    step = 0.02
    v = ylo
    while v <= yhi + 1e-9:
        g.append(f"<line x1='{L}' x2='{W - R}' y1='{Y(v):.1f}' y2='{Y(v):.1f}' stroke='var(--grid)'/>"
                 f"<text x='{L - 8}' y='{Y(v) + 4:.1f}' text-anchor='end'>{v:.0%}</text>")
        v += step
    for x in range(0, int(xmax * 100) + 1, 10):
        g.append(f"<text x='{X(x / 100):.1f}' y='{H - B + 16}' text-anchor='middle'>{x}%</text>")
    g.append(f"<text x='{(L + W - R) / 2}' y='{H - 4}' text-anchor='middle'>Share of today's work done by agents by FY{firm.horizon_year}</text>")
    # scenarios as vertical markers
    for scen in firm.scenarios:
        from .model import run
        x = run(firm, scen, "tm")[-1].work_automated
        g.append(f"<line x1='{X(x):.1f}' x2='{X(x):.1f}' y1='{T}' y2='{H - B}' stroke='var(--axis)' stroke-dasharray='2 3'/>"
                 f"<text x='{X(x) + 4:.1f}' y='{T - 6 + 10}'>{html.escape(scen.name)}</text>")
    hy = Y(firm.priced_in_growth)
    g.append(f"<line x1='{L}' x2='{W - R}' y1='{hy:.1f}' y2='{hy:.1f}' stroke='var(--text)' stroke-width='1.5' stroke-dasharray='6 4'/>"
             f"<text class='lbl' x='{L + 6}' y='{hy - 7:.1f}'>Priced in: {firm.priced_in_growth:.0%}/yr</text>")
    for k, pts in curves.items():
        d = " ".join(f"{'M' if i == 0 else 'L'}{X(x):.1f},{Y(y):.1f}" for i, (x, y) in enumerate(pts))
        g.append(f"<path d='{d}' fill='none' stroke='{SERIES[k]}' stroke-width='2' stroke-linejoin='round'/>")
        x_end, y_end = pts[-1]
        g.append(f"<text class='lbl' x='{X(x_end) + 8:.1f}' y='{Y(y_end) + 4:.1f}'>{html.escape(MODELS[k].split(' (')[0])}</text>")
        for x, y in pts[::2]:
            g.append(f"<circle cx='{X(x):.1f}' cy='{Y(y):.1f}' r='9' fill='transparent' "
                     f"data-tip='<b>{html.escape(MODELS[k])}</b><br>agents do {x:.0%} of work<br>revenue CAGR {y:.1%}'/>")
        be = break_even_adoption(firm, k)
        if be is not None and be < 1:
            bx = be * firm.weighted_exposure
            g.append(f"<circle cx='{X(bx):.1f}' cy='{hy:.1f}' r='5' fill='{SERIES[k]}' stroke='var(--surface)' stroke-width='2' "
                     f"data-tip='<b>{html.escape(MODELS[k])}</b><br>breaks below {firm.priced_in_growth:.0%} at {bx:.0%} of work automated'/>")
    return f"<svg viewBox='0 0 {W} {H}' width='100%' role='img' aria-label='Revenue growth against share of work automated'>{''.join(g)}</svg>"


def _paths_chart(firm: Firm, results, scen, all_rev) -> str:
    W, H, L, R, T, B = 360, 220, 46, 14, 14, 26
    lo, hi = min(all_rev) * 0.95 / 1000, max(all_rev) * 1.03 / 1000
    lo, hi = int(lo // 5 * 5), int(-(-hi // 5) * 5)
    years = firm.years
    X = lambda i: L + (W - L - R) * i / (len(years) - 1)
    Y = lambda v: T + (H - T - B) * (hi - v) / (hi - lo)
    g = []
    for v in range(lo, hi + 1, 5):
        g.append(f"<line x1='{L}' x2='{W - R}' y1='{Y(v):.1f}' y2='{Y(v):.1f}' stroke='var(--grid)'/>"
                 f"<text x='{L - 6}' y='{Y(v) + 4:.1f}' text-anchor='end'>${v}B</text>")
    for i, yr in enumerate(years):
        g.append(f"<text x='{X(i):.1f}' y='{H - 8}' text-anchor='middle'>FY{str(yr)[2:]}</text>")
    for k in MODELS:
        path = results[(scen.key, k)]
        d = " ".join(f"{'M' if i == 0 else 'L'}{X(i):.1f},{Y(y.revenue / 1000):.1f}" for i, y in enumerate(path))
        g.append(f"<path d='{d}' fill='none' stroke='{SERIES[k]}' stroke-width='2' stroke-linejoin='round'/>")
        for i, y in enumerate(path):
            g.append(f"<circle cx='{X(i):.1f}' cy='{Y(y.revenue / 1000):.1f}' r='8' fill='transparent' "
                     f"data-tip='<b>{html.escape(MODELS[k])}</b><br>FY{y.year}: ${y.revenue / 1000:.1f}B, margin {y.margin:.0%}<br>"
                     f"{y.headcount / 1000:.0f}k people'/>")
    return (f"<div class='card'><h2>{html.escape(scen.name)}</h2><p class='sub'>Revenue, FY{years[0]} to FY{years[-1]}</p>"
            f"<svg viewBox='0 0 {W} {H}' width='100%' role='img' aria-label='Revenue path, {html.escape(scen.name)}'>{''.join(g)}</svg></div>")


def _tornado(firm: Firm) -> str:
    scen = firm.scenario("messy")
    rows = sensitivity(firm, scen)
    base = rows[0][3] / 1000
    span = max(max(abs(lo / 1000 - base), abs(hi / 1000 - base)) for _, lo, hi, _ in rows)
    W, L, R, rowh = 1100, 400, 70, 32
    H = rowh * len(rows) + 30
    cx = L + (W - L - R) / 2
    sx = (W - L - R - 120) / 2 / span
    g = [f"<line x1='{cx:.1f}' x2='{cx:.1f}' y1='4' y2='{H - 22}' stroke='var(--axis)'/>",
         f"<text x='{cx:.1f}' y='{H - 6}' text-anchor='middle'>base ${base:.1f}B</text>"]
    for i, (label, lo, hi, _) in enumerate(rows):
        y = 6 + i * rowh
        g.append(f"<text x='{L - 12}' y='{y + 16}' text-anchor='end' style='fill:var(--text);font-size:13px'>{html.escape(label)}</text>")
        for v in (lo / 1000, hi / 1000):
            col = "var(--s1)" if v >= base else "var(--s2)"
            x0, x1 = sorted((cx, cx + (v - base) * sx))
            g.append(f"<rect x='{x0:.1f}' y='{y + 4}' width='{max(1, x1 - x0):.1f}' height='16' rx='4' fill='{col}' "
                     f"data-tip='{html.escape(label)}<br>FY{firm.horizon_year} operating profit ${v:.1f}B'/>")
            tx, anchor = (x1 + 6, "start") if v >= base else (x0 - 6, "end")
            g.append(f"<text x='{tx:.1f}' y='{y + 16}' text-anchor='{anchor}'>${v:.1f}B</text>")
    leg = ("<div class='legend'><span><i style='background:var(--s2)'></i>lowers profit</span>"
           "<span><i style='background:var(--s1)'></i>raises profit</span></div>")
    return leg + f"<svg viewBox='0 0 {W} {H}' width='100%' role='img' aria-label='Sensitivity of operating profit'>{''.join(g)}</svg>"


def render(firm: Firm, results, path: Path) -> None:
    n = firm.horizon_year - firm.base_year
    gap0 = no_ai_headcount(firm, n)
    rows = ""
    for scen in firm.scenarios:
        for k, label in MODELS.items():
            p = results[(scen.key, k)]
            e, g = p[-1], cagr(p)
            cls = "ok" if g >= firm.priced_in_growth else "no"
            rows += (f"<tr><td>{html.escape(scen.name)}</td><td>{html.escape(label)}</td><td>{e.work_automated:.0%}</td>"
                     f"<td>${e.revenue / 1000:.1f}B</td><td class='{cls}'>{g:.1%} {'✓' if cls == 'ok' else '✗'}</td>"
                     f"<td>{e.margin:.0%}</td><td>${e.op_profit / 1000:.1f}B</td><td>{e.headcount / 1000:.0f}k</td>"
                     f"<td>{(gap0 - e.headcount) / 1000:.0f}k</td><td>{e.verifiers / 1000:.0f}k</td></tr>")
    be_tm = break_even_adoption(firm, "tm")
    be_out = break_even_adoption(firm, "outcome")
    be_pv = break_even_adoption(firm, "pivot")

    def kpi(be, label):
        if be is None:
            return f"<div class='kpi card'><span>{label}</span><b>never</b><span>misses the hurdle even with no AI</span></div>"
        if be >= 1:
            return f"<div class='kpi card'><span>{label}</span><b>always</b><span>clears {firm.priced_in_growth:.0%} at any adoption</span></div>"
        return (f"<div class='kpi card'><span>{label}</span><b>&lt; {be * firm.weighted_exposure:.0%}</b>"
                f"<span>of today's work done by agents by FY{firm.horizon_year}, or growth falls below {firm.priced_in_growth:.0%}</span></div>")

    base = results[(firm.scenarios[0].key, "tm")][0]
    all_rev = [y.revenue for p in results.values() for y in p]
    page = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>The Indian IT bet</title>
<meta name="viewport" content="width=device-width,initial-scale=1"><style>{CSS}</style></head>
<body><div class="viz-root"><header><h1>The Indian IT bet &middot; what agents do to a headcount &times; rate P&amp;L</h1>
<p>Synthetic IT-services firm: ${base.revenue / 1000:.0f}B revenue, {base.headcount / 1000:.0f}k people, {base.margin:.0%} margin in FY{firm.base_year}.
Three adoption scenarios &times; three ways of getting paid, FY{firm.base_year}&ndash;FY{firm.horizon_year}, constant prices. All data synthetic.</p></header>
<main>
<div class="kpis">{kpi(be_tm, MODELS['tm'])}{kpi(be_out, MODELS['outcome'])}{kpi(be_pv, MODELS['pivot'])}</div>
<div class="card"><h2>Which bet are you making?</h2>
<p class="sub">Revenue growth for each pricing model as agents take more of the work. Below the dashed line, the firm misses the growth its share price assumes.</p>
{_legend()}{_bet_chart(firm)}</div>
<div class="row">{''.join(_paths_chart(firm, results, s, all_rev) for s in firm.scenarios)}</div>
<div class="card"><h2>All nine runs</h2><p class="sub">"Never hired" is the gap to the headcount the firm would have had at pre-AI growth: the jobs that never get posted.</p>
<table><tr><th>Scenario</th><th>Pricing model</th><th>Work by agents</th><th>FY{firm.horizon_year} revenue</th><th>Revenue CAGR</th>
<th>Margin</th><th>Op. profit</th><th>People</th><th>Never hired</th><th>Verifiers</th></tr>{rows}</table></div>
<div class="card"><h2>What moves FY{firm.horizon_year} operating profit most</h2>
<p class="sub">{html.escape(firm.scenario('messy').name)}, outcome pricing + verifier pivot. Each bar flexes one assumption, others at base.</p>{_tornado(firm)}</div>
</main><div class="tip"></div></div><script>{JS}</script></body></html>"""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(page, encoding="utf-8")
