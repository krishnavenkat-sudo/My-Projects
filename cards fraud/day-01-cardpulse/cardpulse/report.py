"""Render a self-contained HTML report (no external assets)."""
from __future__ import annotations

import html
from collections import Counter
from pathlib import Path

CSS = """
body{font-family:-apple-system,Segoe UI,Roboto,sans-serif;margin:0;background:#f6f7f9;color:#1d2330}
header{background:#13233f;color:#fff;padding:24px 40px}
header h1{margin:0;font-size:26px}header p{margin:6px 0 0;opacity:.8}
main{padding:24px 40px;max-width:1200px}
.kpis{display:grid;grid-template-columns:repeat(4,1fr);gap:16px;margin-bottom:24px}
.kpi{background:#fff;border-radius:10px;padding:16px 18px;box-shadow:0 1px 3px rgba(0,0,0,.08)}
.kpi .v{font-size:28px;font-weight:700}.kpi .l{font-size:13px;color:#5b6475}
h2{font-size:18px;margin:28px 0 10px}
table{width:100%;border-collapse:collapse;background:#fff;border-radius:10px;overflow:hidden;
box-shadow:0 1px 3px rgba(0,0,0,.08);font-size:13px}
th{background:#eef1f6;text-align:left;padding:9px 10px;font-weight:600}
td{padding:9px 10px;border-top:1px solid #eef1f6;vertical-align:top}
.d{font-weight:700;border-radius:4px;padding:2px 7px;font-size:12px}
.DECLINE{background:#fde2e1;color:#a4161a}.REVIEW{background:#fff1d6;color:#8a5300}
.APPROVE{background:#e1f5e8;color:#1b6b3a}
.chip{display:inline-block;background:#eef1f6;border-radius:10px;padding:1px 7px;margin:1px;font-size:11px}
.bar{height:10px;background:#c9d3e3;border-radius:5px}.bar>div{height:10px;background:#13233f;border-radius:5px}
.ok{color:#1b6b3a}.miss{color:#a4161a}
"""


def render(results, metrics, rules, path: Path, limit: int = 40) -> None:
    flagged = sorted((s for s in results if s.decision != "APPROVE"), key=lambda s: -s.score)
    d, r = metrics["decline"], metrics["review_or_decline"]
    blocked = metrics["fraud_value_blocked"] / metrics["fraud_value"] if metrics["fraud_value"] else 0
    kpis = [
        (f"{len(results):,}", "live transactions scored"),
        (f"{d['precision']:.0%} / {d['recall']:.0%}", "decline precision / recall"),
        (f"{r['flagged'] / len(results):.1%}", "share sent to review or decline"),
        (f"{blocked:.0%}", "fraud value blocked at authorisation"),
    ]
    counts = Counter(code for s in flagged for code in s.reasons)
    top = max(counts.values()) if counts else 1

    rows = []
    for s in flagged[:limit]:
        t = s.txn
        truth = ('<span class="ok">fraud</span>' if t["is_fraud"] == "1"
                 else '<span class="miss">genuine</span>')
        chips = "".join(f'<span class="chip">{c}</span>' for c in s.reasons)
        rows.append(
            f"<tr><td>{t['txn_id']}<br><small>{t['timestamp']}</small></td><td>{t['card_id']}</td>"
            f"<td><span class='d {s.decision}'>{s.decision}</span><br>{s.score}</td>"
            f"<td>{chips}</td><td>{html.escape(s.explanation)}</td><td>{truth}</td></tr>")
    reason_rows = "".join(
        f"<tr><td><b>{c}</b></td><td>{html.escape(rules[c][1])}</td><td>{rules[c][0]:.2f}</td>"
        f"<td style='width:30%'><div class='bar'><div style='width:{counts.get(c, 0) / top * 100:.0f}%'>"
        f"</div></div></td><td>{counts.get(c, 0)}</td></tr>" for c in rules)

    page = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>CardPulse report</title>
<style>{CSS}</style></head><body>
<header><h1>CardPulse &middot; explainable card fraud scoring</h1>
<p>Synthetic portfolio &middot; behavioural profiles + issuer-style reason codes &middot; every decision explained</p></header>
<main><div class="kpis">{''.join(f'<div class="kpi"><div class="v">{v}</div><div class="l">{l}</div></div>' for v, l in kpis)}</div>
<h2>Highest-risk transactions</h2>
<table><tr><th>Txn</th><th>Card</th><th>Decision</th><th>Reasons</th><th>Explanation</th><th>Label</th></tr>
{''.join(rows)}</table>
<h2>Reason codes</h2>
<table><tr><th>Code</th><th>Signal</th><th>Weight</th><th>How often it fired</th><th>#</th></tr>{reason_rows}</table>
</main></body></html>"""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(page, encoding="utf-8")
