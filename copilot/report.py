"""Self-contained HTML report of the demo conversations."""
from __future__ import annotations

import html
from pathlib import Path

from .guardrails import redact

COLORS = {"answer": "#1b6b3a", "urgent_fraud": "#a4161a", "security_warning": "#a4161a",
          "needs_authentication": "#8a5300", "out_of_scope": "#5b6475", "escalate": "#3a0ca3"}
CSS = """
body{font-family:-apple-system,Segoe UI,Roboto,sans-serif;margin:0;background:#f6f7f9;color:#1d2330}
header{background:#7b2cbf;color:#fff;padding:24px 40px}header h1{margin:0;font-size:26px}
header p{margin:6px 0 0;opacity:.85}main{padding:20px 40px;display:grid;grid-template-columns:1fr 1fr;gap:14px}
.c{background:#fff;border-radius:10px;padding:12px 16px;box-shadow:0 1px 3px rgba(0,0,0,.08);font-size:13px}
.q{font-weight:600;margin-bottom:6px}.a{color:#333;line-height:1.45}.tag{display:inline-block;color:#fff;border-radius:4px;
padding:1px 7px;font-size:11px;font-weight:700;margin-right:6px}.red{background:#fde2e1;color:#a4161a;border-radius:4px;padding:1px 6px;font-size:11px}
"""


def render(rows, path: Path) -> None:
    cards = "".join(
        f"<div class='c'><div class='q'>{html.escape(redact(q)[0])}</div>"
        f"<div><span class='tag' style='background:{COLORS.get(r.route, '#333')}'>{r.route}</span>"
        + "".join(f"<span class='red'>redacted {x}</span> " for x in r.redactions)
        + f"</div><div class='a' style='margin-top:6px'>{html.escape(r.answer)}</div></div>" for q, r in rows)
    page = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>Card Support Copilot</title><style>{CSS}</style></head>
<body><header><h1>Card Support Copilot &middot; AI answers with guardrails</h1>
<p>PII redaction &middot; safety routing before the model &middot; answers only from policy &middot; citations checked &middot; fails closed</p></header>
<main>{cards}</main></body></html>"""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(page, encoding="utf-8")
