"""End-of-day reconciliation: our ledger vs. the gateway's settlement file."""
from __future__ import annotations

from collections import defaultdict


def reconcile(sessions: list[dict], results: dict, settlement: list[dict]) -> dict:
    by_session = defaultdict(list)
    for row in settlement:
        by_session[row["session_id"]].append(row)

    breaks = {"double_charged": [], "charged_but_we_think_failed": [], "unpaid": [], "matched": 0}
    refunds = 0
    for s in sessions:
        caps = by_session.get(s["id"], [])
        ours = results[s["id"]]["status"]
        if len(caps) > 1:
            extra = sum(c["amount"] for c in caps[1:])
            refunds += extra
            breaks["double_charged"].append({"session": s["id"], "times": len(caps), "refund": extra})
        elif len(caps) == 1 and ours != "captured":
            breaks["charged_but_we_think_failed"].append({"session": s["id"], "our_status": ours})
        elif not caps:
            breaks["unpaid"].append({"session": s["id"], "our_status": ours, "amount": s["amount"]})
        else:
            breaks["matched"] += 1
    breaks["refunds_due"] = refunds
    breaks["unpaid_value"] = sum(u["amount"] for u in breaks["unpaid"])
    return breaks
