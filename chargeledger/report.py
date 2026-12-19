"""Self-contained HTML report."""
from __future__ import annotations

from pathlib import Path

CSS = """
body{font-family:-apple-system,Segoe UI,Roboto,sans-serif;margin:0;background:#f6f7f9;color:#1d2330}
header{background:#14213d;color:#fff;padding:24px 40px}header h1{margin:0;font-size:26px}
header p{margin:6px 0 0;opacity:.8}main{padding:24px 40px;max-width:1200px}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:16px;margin-bottom:16px}
.card{background:#fff;border-radius:10px;padding:18px 20px;box-shadow:0 1px 3px rgba(0,0,0,.08)}
.naive{border-top:5px solid #c0392b}.safe{border-top:5px solid #2d6a4f}
h2{font-size:18px;margin:0 0 4px}.sub{font-size:13px;color:#5b6475;margin:0 0 14px}
.kp{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}.v{font-size:26px;font-weight:700}.l{font-size:12px;color:#5b6475}
.bad{color:#c0392b}.good{color:#2d6a4f}pre{background:#0f172a;color:#e2e8f0;border-radius:8px;padding:14px;font-size:12.5px;line-height:1.5;margin:0;overflow:auto}
"""

FLOW = """driver unplugs ──▶ POST /capture  (Idempotency-Key: session-S01234)
                      │
          ┌───────────┼─────────────────────────────────────────┐
          ▼           ▼                     ▼                   ▼
      captured     timeout / 503        soft decline        hard decline
          │        retry SAME key        park → next-day     stop, ask driver
          │        backoff 2s,4s,8s+jit  dunning (new key)   for a new card
          ▼           │
       ledger ◀───────┘  gateway replays the original result: never charges twice
          │
          ▼
 end of day: ledger ⇄ settlement file → double charges · ghosts · unpaid → refunds / re-attempts"""


def _side(r, cls, title, sub):
    rc = r["recon"]
    k = [(len(rc["double_charged"]), "drivers charged twice"),
         (f"₹{rc['refunds_due'] / 100:,.0f}", "refunds owed"),
         (f"{len(rc['unpaid'])}", "unpaid sessions"),
         (f"{len(rc['charged_but_we_think_failed'])}", "charged but marked failed"),
         (f"{r['declined_retries']}", "same-day retries on declined cards"),
         (f"{r['recovered_by_dunning']}", "recovered by next-day dunning")]
    col = "bad" if cls == "naive" else "good"
    tiles = "".join(f"<div><div class='v {col if i < 2 else ''}'>{v}</div><div class='l'>{l}</div></div>"
                    for i, (v, l) in enumerate(k))
    return f"<div class='card {cls}'><h2>{title}</h2><p class='sub'>{sub}</p><div class='kp'>{tiles}</div></div>"


def render(naive, safe, path: Path) -> None:
    page = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>ChargeLedger</title><style>{CSS}</style></head>
<body><header><h1>ChargeLedger &middot; payment retries that never double-charge</h1>
<p>Synthetic EV charging network &middot; {naive['sessions']:,} sessions &middot; same drivers, same cards, same flaky gateway</p></header>
<main><div class="grid">{_side(naive, 'naive', 'Naive retry', 'Retry on any error, no idempotency key')}
{_side(safe, 'safe', 'Idempotent retry + reconciliation', 'One key per session, retry only what is retryable, backoff, dunning')}</div>
<div class="card"><h2>How the safe flow works</h2><pre>{FLOW}</pre></div></main></body></html>"""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(page, encoding="utf-8")
