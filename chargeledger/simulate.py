"""Run one day of charging sessions through both strategies on identical conditions."""
from __future__ import annotations

import random

from .client import naive_charge, retry_soft_declines, safe_charge
from .gateway import Gateway
from .reconcile import reconcile


def make_day(n: int = 4000, seed: int = 9):
    rng = random.Random(seed)
    cards, sessions = {}, []
    for i in range(n):
        cid = f"card_{i:05d}"
        r = rng.random()
        status = "hard_decline" if r < 0.008 else "soft_decline" if r < 0.04 else "ok"
        cards[cid] = {"status": status, "funds_next_day": rng.random() < 0.6}
        kwh = rng.uniform(8, 60)
        sessions.append({"id": f"S{i:05d}", "card": cid, "kwh": round(kwh, 1),
                         "amount": int(round(kwh * 2400))})   # ₹24/kWh, in paise
    return sessions, cards


def run(strategy: str, n: int = 4000, seed: int = 9) -> dict:
    sessions, cards = make_day(n, seed)
    gw = Gateway(seed=seed)
    results = {}
    for s in sessions:
        fn = naive_charge if strategy == "naive" else safe_charge
        results[s["id"]] = fn(gw, s, cards[s["card"]])
    gw.day = 1
    recovered = retry_soft_declines(gw, sessions, cards, results) if strategy == "safe" else 0
    if strategy == "safe":
        # Before reconciling, resolve uncertain outcomes by looking the keys up instead of guessing
        # (in production: GET /payments?idempotency_key=...).
        for s in sessions:
            if results[s["id"]]["status"] != "captured":
                for key in (f"session-{s['id']}", f"session-{s['id']}-dunning-1"):
                    if gw._by_key.get(key, {}).get("status") == "captured":
                        results[s["id"]] = {**gw._by_key[key], "attempts": results[s["id"]]["attempts"]}
    recon = reconcile(sessions, results, gw.settlement_file())
    billed = sum(s["amount"] for s in sessions)
    return {"strategy": strategy, "sessions": len(sessions), "gateway_calls": gw.calls,
            "billed_value": billed, "recovered_by_dunning": recovered, "recon": recon,
            "declined_retries": gw.declined_retries,
            "collected": sum(c.amount for c in gw.captures)}
