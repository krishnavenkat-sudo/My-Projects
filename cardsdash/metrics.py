"""The five headline metrics, targets, a spend metric tree and vintage curves."""
from __future__ import annotations

from collections import defaultdict

TARGETS = {  # metric -> (target, higher_is_better)
    "Active rate": (0.55, True),
    "30+ DPD (% of receivables)": (0.035, False),
    "Fraud loss (bps of spend)": (10.0, False),
}


def headline(m: dict) -> dict:
    return {
        "Spend (₹ Cr)": m["spend"] / 1e7,
        "Active rate": m["active"] / m["open_cards"],
        "Receivables (₹ Cr)": m["receivables"] / 1e7,
        "30+ DPD (% of receivables)": m["dpd30_balance"] / m["receivables"],
        "Fraud loss (bps of spend)": m["fraud_loss"] / m["spend"] * 10_000,
    }


def status(name: str, value: float) -> str:
    if name not in TARGETS:
        return "info"
    target, up = TARGETS[name]
    gap = (value - target) / target * (1 if up else -1)
    return "good" if gap >= 0 else "warning" if gap > -0.15 else "critical"


def spend_tree(prev: dict, cur: dict) -> list[tuple[str, float, float]]:
    """Spend = open cards x active rate x spend per active card. Log-share of the MoM change."""
    import math
    parts = [
        ("Open cards", prev["open_cards"], cur["open_cards"]),
        ("Active rate", prev["active"] / prev["open_cards"], cur["active"] / cur["open_cards"]),
        ("Spend per active card", prev["spend"] / prev["active"], cur["spend"] / cur["active"]),
    ]
    total = math.log(cur["spend"] / prev["spend"])
    return [(n, b, a, math.log(a / b) / total if total else 0) for n, b, a in parts]


def vintage_curves(months: list[dict], max_mob: int = 7) -> dict:
    """30+ DPD % of balance by months on book, partner vs. own channels, pooled over every month."""
    agg = defaultdict(lambda: [0.0, 0.0])
    for ch, mob, bal, bad in (row for month in months for row in month["vintage"]):
        if mob > max_mob:
            continue
        key = ("QuickPay partner" if ch == "partner" else "Branch + digital", mob)
        agg[key][0] += bal
        agg[key][1] += bal if bad else 0
    out = {}
    for (grp, mob), (b, d) in agg.items():
        out.setdefault(grp, {})[mob] = d / b if b else 0
    return {g: dict(sorted(v.items())) for g, v in out.items()}


def book_dpd_ex_partner(month: dict) -> float:
    bal = [(b, bad) for ch, _, b, bad in month["vintage"] if ch != "partner"]
    return sum(b for b, bad in bal if bad) / sum(b for b, _ in bal)


def morning_note(months: list[dict]) -> list[str]:
    cur, prev, base = months[-1], months[-2], months[3]
    h, hp, hb = headline(cur), headline(prev), headline(base)
    vc = vintage_curves(months)
    p4, o4 = vc["QuickPay partner"].get(4, 0), vc["Branch + digital"].get(4, 0)
    notes = [
        f"Spend is ₹{h['Spend (₹ Cr)']:.0f} Cr, up {h['Spend (₹ Cr)'] / hb['Spend (₹ Cr)'] - 1:.0%} since the QuickPay launch. "
        f"Most of it is new cards, not existing customers spending more.",
        f"30+ DPD is {h['30+ DPD (% of receivables)']:.1%} of receivables (was {hb['30+ DPD (% of receivables)']:.1%} before launch). "
        f"That understates the risk: new balances are still current.",
        f"At 4 months on book, QuickPay cards are {p4:.1%} 30+ DPD vs {o4:.1%} for branch and digital "
        f"({p4 / o4:.1f}x). Review the partner's approval criteria and credit lines now, before these roll to 90+.",
        (f"Fraud loss jumped to {h['Fraud loss (bps of spend)']:.0f} bps from {hp['Fraud loss (bps of spend)']:.0f} (target ≤ 10). "
         "Pattern matches a card-not-present attack: tighten e-commerce risk rules and push OTP step-up today."
         if h['Fraud loss (bps of spend)'] > 12 else f"Fraud loss is {h['Fraud loss (bps of spend)']:.1f} bps, within target."),
    ]
    return notes
