"""Synthetic credit card portfolio, simulated month by month at card level.

Story hidden in the data: a fintech co-brand partnership ("QuickPay") launches in
month 5. It supercharges acquisition, activation and spend, and its cards go
delinquent at roughly three times the rate of branch and digital cards, starting
3-4 months after opening. Book-level delinquency barely moves at first, because
all those new balances are current. Only vintage analysis shows it.
A card-not-present fraud attack lands in the latest month (12).
"""
from __future__ import annotations

import random
from dataclasses import dataclass

MONTHS = 12
PARTNER_LAUNCH = 5
CHANNELS = {"branch": 0.45, "digital": 0.55}


@dataclass
class Card:
    cid: int
    channel: str
    open_month: int          # 0 = existing book (opened before the year)
    revolver: bool
    median_spend: float
    dpd: int = 0             # 0 current, 1 = 30+, 2 = 60+, 3 = 90+, 4 = charged off
    balance: float = 0.0


def simulate(seed: int = 12, existing: int = 15_000) -> list[dict]:
    rng = random.Random(seed)
    cards: list[Card] = []

    def new_card(cid, channel, month):
        partner = channel == "partner"
        return Card(cid, channel, month, rng.random() < (0.55 if partner else 0.36),
                    rng.lognormvariate(9.0 if not partner else 8.8, 0.6))

    for i in range(existing):
        c = new_card(i, rng.choices(list(CHANNELS), list(CHANNELS.values()))[0], 0)
        c.balance = c.median_spend * (2.5 if c.revolver else 0.8)
        cards.append(c)

    months = []
    for m in range(1, MONTHS + 1):
        # acquisition
        for _ in range(650):
            cards.append(new_card(len(cards), rng.choices(list(CHANNELS), list(CHANNELS.values()))[0], m))
        if m >= PARTNER_LAUNCH:
            for _ in range(1600):
                cards.append(new_card(len(cards), "partner", m))

        spend = fraud = 0.0
        active = open_cards = 0
        by_vintage = []      # (channel, months_on_book, balance, is_30plus)
        for c in cards:
            if c.dpd >= 4:
                continue
            open_cards += 1
            mob = m - c.open_month if c.open_month else 99
            partner = c.channel == "partner"
            p_active = 0.58 if not partner else max(0.82 - 0.04 * mob, 0.55)
            if c.dpd >= 1:
                p_active = 0.1
            s = 0.0
            if rng.random() < p_active:
                active += 1
                s = rng.lognormvariate(0, 0.45) * c.median_spend
                spend += s
                fraud_bps = 7 if m != 12 else 19          # month 12: CNP fraud attack
                fraud += s * fraud_bps / 10_000 * rng.uniform(0.5, 1.5)
            # balance dynamics
            c.balance = c.balance * (0.78 if c.revolver else 0.15) + s
            # delinquency roll rates (monthly)
            if c.dpd == 0 and mob >= 1:
                p30 = 0.011
                if partner and mob >= 3:
                    p30 = 0.042
                if c.revolver:
                    p30 *= 1.3
                if rng.random() < p30:
                    c.dpd = 1
            elif c.dpd in (1, 2, 3):
                c.dpd = c.dpd + 1 if rng.random() < 0.55 else 0 if rng.random() < 0.6 else c.dpd
            by_vintage.append((c.channel, mob, c.balance, 1 <= c.dpd <= 3))

        receivables = sum(b for _, _, b, _ in by_vintage)
        dpd30 = sum(b for _, _, b, d in by_vintage if d)
        months.append({
            "month": m, "open_cards": open_cards, "active": active, "spend": spend,
            "receivables": receivables, "dpd30_balance": dpd30, "fraud_loss": fraud,
            "new_cards": 650 + (1600 if m >= PARTNER_LAUNCH else 0),
            "vintage": by_vintage,
        })
    return months
