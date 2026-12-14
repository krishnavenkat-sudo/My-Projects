"""Self-contained HTML report with an inline SVG chart."""
from __future__ import annotations

import html
from pathlib import Path

CSS = """
body{font-family:-apple-system,Segoe UI,Roboto,sans-serif;margin:0;background:#f6f7f9;color:#1d2330}
header{background:#0f3d3e;color:#fff;padding:24px 40px}header h1{margin:0;font-size:26px}
header p{margin:6px 0 0;opacity:.8}main{padding:24px 40px;max-width:1200px}
.kpis{display:grid;grid-template-columns:repeat(4,1fr);gap:16px;margin-bottom:20px}
.card{background:#fff;border-radius:10px;padding:16px 18px;box-shadow:0 1px 3px rgba(0,0,0,.08)}
.v{font-size:28px;font-weight:700}.l{font-size:13px;color:#5b6475}
h2{font-size:18px;margin:24px 0 10px}.grid{display:grid;grid-template-columns:1.2fr 1fr;gap:16px}
table{width:100%;border-collapse:collapse;font-size:13px}th{text-align:left;color:#5b6475;font-weight:600;padding:6px}
td{padding:6px;border-top:1px solid #eef1f6}.bar{height:10px;background:#e3e8ef;border-radius:5px}
.bar>div{height:10px;background:#c0392b;border-radius:5px}.cause{margin:0 0 10px;font-size:14px}
.tag{display:inline-block;background:#fde2e1;color:#a4161a;border-radius:4px;padding:1px 7px;font-size:12px;font-weight:700}
"""


def _chart(hourly: dict, w=620, h=230, pad=36) -> str:
    (d0, base), (d1, today) = hourly.items()
    lo = min(min(base), min(today)) - 0.02
    sx = lambda i: pad + i * (w - 2 * pad) / 23
    sy = lambda v: h - pad - (v - lo) / (1 - lo) * (h - 2 * pad)
    line = lambda ys, col: (f'<polyline fill="none" stroke="{col}" stroke-width="2.5" points="'
                            + " ".join(f"{sx(i):.1f},{sy(v):.1f}" for i, v in enumerate(ys)) + '"/>')
    grid = "".join(f'<line x1="{pad}" x2="{w - pad}" y1="{sy(v):.1f}" y2="{sy(v):.1f}" stroke="#eef1f6"/>'
                   f'<text x="4" y="{sy(v) + 4:.1f}" font-size="10" fill="#5b6475">{v:.0%}</text>'
                   for v in [lo + (1 - lo) * k / 4 for k in range(5)])
    xl = "".join(f'<text x="{sx(i):.1f}" y="{h - 12}" font-size="10" fill="#5b6475" text-anchor="middle">{i:02d}</text>'
                 for i in range(0, 24, 3))
    legend = (f'<text x="{w - 250}" y="16" font-size="12" fill="#7f8c8d">— {d0} (baseline)</text>'
              f'<text x="{w - 250}" y="32" font-size="12" fill="#c0392b">— {d1} (incident)</text>')
    return (f'<svg viewBox="0 0 {w} {h}" width="100%">{grid}{xl}{line(base, "#95a5a6")}'
            f'{line(today, "#c0392b")}{legend}</svg>')


def render(f: dict, brief_md: str, path: Path) -> None:
    drop = (f["base_sr"] - f["today_sr"]) * 100
    kpis = [(f"{f['base_sr']:.1%} → {f['today_sr']:.1%}", "UPI success rate"),
            (f"−{drop:.1f} pp", f"{drop / f['base_sr']:.1f}% relative drop".replace("%", "%", 1)),
            (f"{f['failed_extra']:,}", "extra failed payments"),
            (f"₹{f['value_at_risk'] / 1e5:.1f} L", "extra failed value")]
    kpis[1] = (f"−{drop:.1f} pp", f"{drop / (f['base_sr'] * 100):.1%} relative drop")
    causes = "".join(
        f'<p class="cause"><span class="tag">#{i}</span> <b>{html.escape(c["segment"].value)}</b> '
        f'({c["segment"].dimension.replace("_", " ")}) explains <b>{c["segment"].share_of_drop:.0%}</b> of the drop: '
        f'{c["segment"].base_sr:.1%} → {c["segment"].today_sr:.1%}, mostly {c["segment"].top_code} '
        f'({html.escape(c["code_desc"])})</p>' for i, c in enumerate(f["causes"], 1))
    rows = ""
    for dim in ("payer_bank", "app_version", "txn_type"):
        for s in f["by_dim"][dim][:4]:
            pct = max(s.share_of_drop, 0)
            rows += (f"<tr><td>{dim.replace('_', ' ')}</td><td>{html.escape(s.value)}</td>"
                     f"<td>{s.base_sr:.1%} → {s.today_sr:.1%}</td><td style='width:35%'><div class='bar'>"
                     f"<div style='width:{min(pct, 1) * 100:.0f}%'></div></div></td><td>{s.share_of_drop:.0%}</td></tr>")
    page = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>UPI Drop Detective</title>
<style>{CSS}</style></head><body><header><h1>UPI Drop Detective &middot; success-rate root cause</h1>
<p>Synthetic UPI logs &middot; {f['dates'][0]} vs {f['dates'][-1]} &middot; {len(f['today']):,} transactions on the incident day</p></header>
<main><div class="kpis">{''.join(f'<div class="card"><div class="v">{v}</div><div class="l">{l}</div></div>' for v, l in kpis)}</div>
<div class="grid"><div class="card"><h2 style="margin-top:0">Success rate by hour</h2>{_chart(f['hourly'])}</div>
<div class="card"><h2 style="margin-top:0">Root causes found</h2>{causes}
<p class="cause" style="color:#5b6475">Traffic mix shift toward merchant payments: {f['mix_effect_pp']:+.2f} pp (not a failure).</p></div></div>
<h2>Where the drop comes from, by dimension</h2>
<div class="card"><table><tr><th>Dimension</th><th>Segment</th><th>Success rate</th><th>Share of drop</th><th></th></tr>{rows}</table></div>
</main></body></html>"""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(page, encoding="utf-8")
