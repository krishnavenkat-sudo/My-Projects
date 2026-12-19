"""Two ways to charge a driver when a charging session ends."""
from __future__ import annotations

import random

from .gateway import Gateway, Timeout, Unavailable


def naive_charge(gw: Gateway, session: dict, card: dict, max_attempts: int = 4) -> dict:
    """What many first versions do: on any error, just try again. No idempotency key."""
    for attempt in range(1, max_attempts + 1):
        try:
            res = gw.capture(session["id"], session["amount"], card)
            if res["status"] == "captured" or res.get("code") == "HARD":
                return {**res, "attempts": attempt}
        except (Timeout, Unavailable):
            continue
    return {"status": "failed", "attempts": max_attempts}


def safe_charge(gw: Gateway, session: dict, card: dict, max_attempts: int = 5,
                rng: random.Random | None = None) -> dict:
    """Idempotency key per session, retry only what's retryable, exponential backoff with jitter."""
    rng = rng or random.Random(0)
    key = f"session-{session['id']}"          # same key for every retry of this session
    waited = 0.0
    for attempt in range(1, max_attempts + 1):
        try:
            res = gw.capture(session["id"], session["amount"], card, idempotency_key=key)
        except (Timeout, Unavailable):
            res = {"status": "retryable"}
        if res["status"] == "captured":
            return {**res, "attempts": attempt, "waited_s": round(waited, 1)}
        if res.get("code") == "HARD":
            return {**res, "attempts": attempt, "waited_s": round(waited, 1)}   # never retry a hard decline
        if res.get("code") == "SOFT":
            # don't hammer a soft decline: park it for a later retry (e.g. next morning).
            # The key changes because it's a genuinely new attempt.
            return {"status": "pending_retry", "attempts": attempt, "waited_s": round(waited, 1)}
        waited += min(2 ** attempt, 30) * (0.5 + rng.random())   # 2s, 4s, 8s... with jitter
    return {"status": "unknown", "attempts": max_attempts, "waited_s": round(waited, 1)}


def retry_soft_declines(gw: Gateway, sessions: list[dict], cards: dict, results: dict) -> int:
    """The next-day dunning run for parked soft declines."""
    recovered = 0
    for s in sessions:
        if results[s["id"]]["status"] != "pending_retry":
            continue
        key = f"session-{s['id']}-dunning-1"
        try:
            res = gw.capture(s["id"], s["amount"], cards[s["card"]], idempotency_key=key)
        except (Timeout, Unavailable):
            continue
        if res["status"] == "captured":
            results[s["id"]] = {**res, "attempts": results[s["id"]]["attempts"] + 1, "dunning": True}
            recovered += 1
    return recovered
