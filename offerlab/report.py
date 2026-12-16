"""Self-contained HTML report."""
from __future__ import annotations

from pathlib import Path

CSS = """
body{font-family:-apple-system,Segoe UI,Roboto,sans-serif;margin:0;background:#f6f7f9;color:#1d2330}
header{background:#1b4332;color:#fff;padding:24px 40px}header h1{margin:0;font-size:26px}
header p{margin:6px 0 0;opacity:.8}main{padding:24px 40px;max-width:1200px}
.kpis{display:grid;grid-template-columns:repeat(4,1fr);gap:16px;margin-bottom:20px}
.card{background:#fff;border-radius:10px;padding:16px 18px;box-shadow:0 1px 3px rgba(0,0,0,.08)}
.v{font-size:28px;font-weight:700}.l{font-size:13px;color:#5b6475}.grid{display:grid;grid-template-columns:1fr 1fr;gap:16px}
h2{font-size:17px;margin:0 0 12px}table{width:100%;border-collapse:collapse;font-size:13px}
th{text-align:left;color:#5b6475;font-weight:600;padding:6px}td{padding:6px;border-top:1px solid #eef1f6}
.bar{height:14px;background:#e3e8ef;border-radius:4px}.bar>div{height:14px;border-radius:4px;background:#2d6a4f}
.bad>div{background:#c0392b}.good{color:#1b6b3a;font-weight:700}.note{font-size:13px;color:#5b6475;margin-top:10px}
"""


def _bar(frac, cls=""):
    return f"<div class='bar {cls}'><div style='width:{min(max(frac, 0), 1) * 100:.0f}%'></div></div>"


def render(r: dict, leaks: list[dict], fixes: list[dict], path: Path) -> None:
    ret = r["return"]
    lo, hi = ret["ci95"]
    kpis = [(f"+{ret['rel_lift']:.0%}", "14-day return to charge (treatment vs control)"),
            (f"p = {ret['p_value']:.0e}" if ret["p_value"] < 1e-3 else f"p = {ret['p_value']:.3f}",
             f"95% CI +{lo * 100:.1f} to +{hi * 100:.1f} pp"),
            (f"{r['redemption_rate']:.1%}", "offers redeemed in store"),
            (f"{fixes[-1]['redemption_rate']:.1%}", "redemption after the three fixes")]
    funnel = "".join(f"<tr><td>{s['step']}</td><td style='width:45%'>{_bar(s['of_sent'])}</td>"
                     f"<td>{s['n']:,}</td><td>{s['of_prev']:.0%} of previous</td></tr>" for s in r["funnel"])
    leak = "".join(f"<tr><td>{x['segment']}</td><td>{x['share_of_opens']:.0%}</td>"
                   f"<td>{x['redeem_seg']:.0%}</td><td>{x['redeem_rest']:.0%}</td></tr>" for x in leaks)
    top = fixes[-1]["redemption_rate"]
    fx = "".join(f"<tr><td>{f['scenario']}</td><td style='width:30%'>{_bar(f['redemption_rate'] / top)}</td>"
                 f"<td>{f['redemption_rate']:.1%}</td><td>{f['redeem_per_100_sent']:.1f}</td></tr>" for f in fixes)
    page = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>Geofence Offer Lab</title><style>{CSS}</style></head>
<body><header><h1>Geofence Offer Lab &middot; A/B test + redemption diagnosis</h1>
<p>Synthetic EV charging network &middot; {r['n_control'] + r['n_treatment']:,} drivers randomised &middot; needed {r['needed_per_group']:,} per group to detect a 10% lift</p></header>
<main><div class="kpis">{''.join(f'<div class="card"><div class="v">{v}</div><div class="l">{l}</div></div>' for v, l in kpis)}</div>
<div class="grid"><div class="card"><h2>Offer funnel (treatment group)</h2><table>{funnel}</table>
<p class="note">The offer works for the network (drivers come back), but four in five pushes are never opened.</p></div>
<div class="card"><h2>Where opened offers die</h2><table><tr><th>Segment</th><th>Share of opens</th><th>Redeemed</th><th>Everyone else</th></tr>{leak}</table>
<p class="note">Offers sent when the store is closed can never be redeemed; short DC sessions and long walks halve redemption.</p></div></div>
<div class="card" style="margin-top:16px"><h2>What if we fix it? (same drivers, same random seed)</h2>
<table><tr><th>Scenario</th><th></th><th>Redemption</th><th>Per 100 pushes sent</th></tr>{fx}</table></div>
</main></body></html>"""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(page, encoding="utf-8")
