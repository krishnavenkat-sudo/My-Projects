"""Synthetic UPI transaction logs for two days: a normal baseline and an incident day.

All banks and apps are fictional. Three things are hidden in the incident day:
  1. a remitter bank's core-banking system timing out in the evening peak,
  2. a new app release that breaks requests for one payer app,
  3. a festival-sale traffic mix shift toward merchant payments (not a failure at all).
"""
from __future__ import annotations

import csv
import random
from pathlib import Path

BANKS = {  # remitter bank: share of traffic
    "Kaveri Bank": 0.26, "Deccan Bank": 0.20, "Indus Coast Bank": 0.18,
    "Sahyadri Bank": 0.14, "Ganga Bank": 0.12, "Narmada Co-op Bank": 0.10,
}
APPS = {"PayKart": 0.38, "Zippy": 0.30, "Chillar": 0.20, "Paisa+": 0.12}
OS = {"Android": 0.82, "iOS": 0.18}
HOUR_WEIGHT = [1, 1, 1, 1, 1, 2, 3, 5, 7, 8, 8, 8, 9, 8, 7, 7, 8, 9, 11, 12, 11, 8, 5, 2]

# UPI-style response codes (simplified)
CODES = {
    "00": ("SUCCESS", "Success"),
    "Z9": ("BUSINESS", "Insufficient funds in payer account"),
    "ZM": ("BUSINESS", "Invalid UPI PIN"),
    "U16": ("RISK", "Risk threshold exceeded"),
    "U30": ("TECHNICAL", "Debit failed at remitter bank"),
    "U68": ("TECHNICAL", "Remitter bank response timeout"),
    "XY": ("TECHNICAL", "Malformed request from payer app"),
}
FIELDS = ["txn_id", "date", "hour", "payer_bank", "payer_app", "app_version", "os",
          "txn_type", "amount", "resp_code"]


def _pick(rng: random.Random, weights: dict) -> str:
    return rng.choices(list(weights), weights=list(weights.values()))[0]


def generate(per_day: int = 60_000, seed: int = 11) -> list[dict]:
    rng = random.Random(seed)
    rows, n = [], 0
    for date, incident in (("2026-12-12", False), ("2026-12-13", True)):
        for _ in range(per_day):
            n += 1
            hour = rng.choices(range(24), weights=HOUR_WEIGHT)[0]
            bank, app, os_ = _pick(rng, BANKS), _pick(rng, APPS), _pick(rng, OS)
            # festival sale: merchant (P2M) share jumps from 45% to 62%
            p2m_share = 0.62 if incident else 0.45
            ttype = "P2M" if rng.random() < p2m_share else "P2P"
            # new Zippy release rolling out on the incident day, Android only
            if app == "Zippy" and os_ == "Android":
                version = "7.4.0" if incident and rng.random() < 0.55 else "7.3.2"
            else:
                version = {"PayKart": "12.1", "Zippy": "7.3.2", "Chillar": "3.8", "Paisa+": "2.2"}[app]
            amount = round(rng.lognormvariate(5.6 if ttype == "P2M" else 6.4, 1.0), 2)

            # baseline failure rates
            p = {"Z9": 0.018, "ZM": 0.012, "U16": 0.004, "U30": 0.006, "U68": 0.008, "XY": 0.001}
            if ttype == "P2M":  # merchant payments fail a little more (small-ticket, low balance)
                p["Z9"] += 0.03
            if incident and bank == "Deccan Bank" and 18 <= hour <= 22:
                p["U68"] += 0.42  # core banking timeouts in the evening peak
                p["U30"] += 0.08
            if version == "7.4.0":
                p["XY"] += 0.22   # the release sends a malformed field on some devices
            r, code = rng.random(), "00"
            for c, prob in p.items():
                if r < prob:
                    code = c
                    break
                r -= prob
            rows.append({"txn_id": f"UPI{n:07d}", "date": date, "hour": hour, "payer_bank": bank,
                         "payer_app": app, "app_version": f"{app} {version}", "os": os_,
                         "txn_type": ttype, "amount": amount, "resp_code": code})
    return rows


def write_sample(rows: list[dict], path: Path, k: int = 500) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(random.Random(1).sample(rows, k))
