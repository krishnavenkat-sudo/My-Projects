"""Generate a synthetic card-transaction dataset with labelled fraud patterns.

Everything here is fake: cardholders, merchants and amounts are randomly
generated from a fixed seed so the demo is reproducible.
"""
from __future__ import annotations

import csv
import math
import random
from datetime import datetime, timedelta
from pathlib import Path

CITIES = {
    # city: (country, lat, lon)
    "Hyderabad": ("IN", 17.385, 78.487),
    "Bengaluru": ("IN", 12.972, 77.595),
    "Mumbai": ("IN", 19.076, 72.878),
    "Delhi": ("IN", 28.704, 77.102),
    "Chennai": ("IN", 13.083, 80.271),
    "Pune": ("IN", 18.520, 73.857),
}
FOREIGN = {
    "Lagos": ("NG", 6.524, 3.379),
    "Bucharest": ("RO", 44.426, 26.103),
    "Miami": ("US", 25.762, -80.192),
    "Bangkok": ("TH", 13.756, 100.502),
}
EVERYDAY_MCC = {
    "5411": "Grocery",
    "5812": "Restaurants",
    "5541": "Fuel",
    "5912": "Pharmacy",
    "4121": "Ride hailing",
    "5814": "Fast food",
    "5311": "Department store",
    "4899": "Streaming / OTT",
}
RISKY_MCC = {
    "5732": "Electronics",
    "5944": "Jewellery",
    "6051": "Crypto / quasi-cash",
    "5815": "Digital goods / gift cards",
}
ALL_MCC = {**EVERYDAY_MCC, **RISKY_MCC}

FIELDS = [
    "txn_id", "card_id", "timestamp", "amount", "mcc", "category",
    "merchant", "city", "country", "channel", "is_fraud", "fraud_pattern",
]


def _row(rng, txn_no, card, ts, amount, mcc, city, channel, fraud="", ):
    country = (CITIES.get(city) or FOREIGN[city])[0]
    return {
        "txn_id": f"T{txn_no:06d}",
        "card_id": card["card_id"],
        "timestamp": ts.strftime("%Y-%m-%d %H:%M:%S"),
        "amount": f"{amount:.2f}",
        "mcc": mcc,
        "category": ALL_MCC[mcc],
        "merchant": f"{ALL_MCC[mcc].split(' ')[0]} #{rng.randint(100, 999)}",
        "city": city,
        "country": country,
        "channel": channel,
        "is_fraud": 1 if fraud else 0,
        "fraud_pattern": fraud,
    }


def generate(n_cards: int = 60, days: int = 60, seed: int = 7,
             start: datetime = datetime(2026, 10, 1)) -> list[dict]:
    rng = random.Random(seed)
    rows: list[dict] = []
    txn_no = 0

    cards = []
    for i in range(n_cards):
        cards.append({
            "card_id": f"C{1000 + i}",
            "home": rng.choice(list(CITIES)),
            "mccs": rng.sample(list(EVERYDAY_MCC), k=rng.randint(3, 5)),
            # median everyday ticket in INR, log-normal around it
            "median": rng.choice([350, 600, 900, 1500, 2500]),
            "per_day": rng.uniform(0.6, 2.2),
        })

    # 1) normal behaviour
    for card in cards:
        for d in range(days):
            # most days at home; occasionally a whole day in another Indian city
            city = card["home"] if rng.random() > 0.04 else rng.choice(list(CITIES))
            for _ in range(_poisson(rng, card["per_day"])):
                ts = start + timedelta(days=d, hours=rng.choice(
                    range(7, 23)), minutes=rng.randint(0, 59))
                amount = rng.lognormvariate(math.log(card["median"]), 0.55)
                mcc = rng.choice(card["mccs"])
                channel = "ECOM" if mcc in ("4899",) or rng.random() < 0.15 else "POS"
                txn_no += 1
                rows.append(_row(rng, txn_no, card, ts, amount, mcc, city, channel))

    # 2) inject fraud in the last 15 days (the "live" scoring window)
    attack_start = start + timedelta(days=days - 15)
    victims = rng.sample(cards, k=16)
    patterns = ["card_testing", "impossible_travel", "account_takeover_spike",
                "cross_border_quasi_cash"]
    for idx, card in enumerate(victims):
        pattern = patterns[idx % len(patterns)]
        t0 = attack_start + timedelta(days=rng.randint(0, 13),
                                      hours=rng.randint(0, 23), minutes=rng.randint(0, 59))
        if pattern == "card_testing":
            # tiny e-com probes, then the real hit
            for k in range(rng.randint(4, 6)):
                txn_no += 1
                rows.append(_row(rng, txn_no, card, t0 + timedelta(minutes=k * 2),
                                 rng.uniform(1, 9), "5815", card["home"], "ECOM", pattern))
            txn_no += 1
            rows.append(_row(rng, txn_no, card, t0 + timedelta(minutes=14),
                             rng.uniform(18000, 45000), "5732", card["home"], "ECOM", pattern))
        elif pattern == "impossible_travel":
            # genuine-looking local purchase, then a counterfeit swipe abroad 50 min later
            txn_no += 1
            rows.append(_row(rng, txn_no, card, t0, card["median"] * 1.1,
                             card["mccs"][0], card["home"], "POS"))
            txn_no += 1
            rows.append(_row(rng, txn_no, card, t0 + timedelta(minutes=50),
                             rng.uniform(25000, 70000), "5944", rng.choice(list(FOREIGN)),
                             "POS", pattern))
        elif pattern == "account_takeover_spike":
            ts = t0.replace(hour=rng.choice([1, 2, 3, 4]))
            for k in range(rng.randint(2, 3)):
                txn_no += 1
                rows.append(_row(rng, txn_no, card, ts + timedelta(minutes=k * 6),
                                 rng.uniform(30000, 90000), "5732", card["home"], "ECOM", pattern))
        else:  # cross_border_quasi_cash
            txn_no += 1
            rows.append(_row(rng, txn_no, card, t0, rng.uniform(15000, 60000), "6051",
                             rng.choice(list(FOREIGN)), "ECOM", pattern))

    # 3) a few legitimate-but-unusual purchases, so the model has to earn its precision
    for card in rng.sample(cards, k=10):
        ts = attack_start + timedelta(days=rng.randint(0, 13), hours=rng.randint(10, 20))
        txn_no += 1
        rows.append(_row(rng, txn_no, card, ts, card["median"] * rng.uniform(8, 20),
                         rng.choice(["5732", "5311"]), card["home"], "POS"))

    rows.sort(key=lambda r: (r["timestamp"], r["txn_id"]))
    return rows


def _poisson(rng: random.Random, lam: float) -> int:
    l, k, p = math.exp(-lam), 0, 1.0
    while True:
        p *= rng.random()
        if p <= l:
            return k
        k += 1


def write_csv(rows: list[dict], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    out = Path(__file__).resolve().parent.parent / "data" / "transactions.csv"
    rows = generate()
    write_csv(rows, out)
    print(f"wrote {len(rows)} transactions to {out}")
