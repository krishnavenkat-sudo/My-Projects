"""CardPulse scoring engine.

Builds a behavioural profile per card from history, then scores each new
transaction with issuer-style reason codes and a plain-English explanation.
"""
from __future__ import annotations

import math
import statistics
from collections import defaultdict, deque
from dataclasses import dataclass, field
from datetime import datetime, timedelta

from .generate import CITIES, FOREIGN, RISKY_MCC

COORDS = {c: (lat, lon) for c, (_, lat, lon) in {**CITIES, **FOREIGN}.items()}

# reason code -> (weight, short label). Weights combine as independent signals:
# risk = 1 - prod(1 - w)
RULES = {
    "R01": (0.55, "Amount spike vs. card's normal spend"),
    "R02": (0.15, "First-ever merchant category for this card"),
    "R03": (0.80, "Impossible travel between purchases"),
    "R04": (0.70, "Card-testing pattern (micro e-com probes)"),
    "R05": (0.25, "Unusual hour for this cardholder"),
    "R06": (0.20, "High-risk merchant category"),
    "R07": (0.35, "Cross-border transaction"),
    "R08": (0.30, "Burst velocity (many txns in 1 hour)"),
}
REVIEW_AT, DECLINE_AT = 40, 70


@dataclass
class Profile:
    amounts: list[float] = field(default_factory=list)
    mccs: set[str] = field(default_factory=set)
    hours: list[int] = field(default_factory=list)
    countries: set[str] = field(default_factory=set)

    @property
    def mean(self) -> float:
        return statistics.fmean(self.amounts) if self.amounts else 0.0

    @property
    def std(self) -> float:
        return statistics.pstdev(self.amounts) if len(self.amounts) > 1 else 0.0

    @property
    def median(self) -> float:
        return statistics.median(self.amounts) if self.amounts else 0.0

    def hour_share(self, hour: int) -> float:
        return self.hours.count(hour) / len(self.hours) if self.hours else 0.0


@dataclass
class Scored:
    txn: dict
    score: int
    decision: str
    reasons: list[str]
    explanation: str


def _km(a: str, b: str) -> float:
    (la1, lo1), (la2, lo2) = COORDS[a], COORDS[b]
    p1, p2 = math.radians(la1), math.radians(la2)
    dp, dl = p2 - p1, math.radians(lo2 - lo1)
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * 6371 * math.asin(math.sqrt(h))


def _ts(t: dict) -> datetime:
    return datetime.strptime(t["timestamp"], "%Y-%m-%d %H:%M:%S")


def _inr(x: float) -> str:
    return f"₹{x:,.0f}"


class CardPulse:
    def __init__(self) -> None:
        self.profiles: dict[str, Profile] = defaultdict(Profile)
        self.recent: dict[str, deque] = defaultdict(lambda: deque(maxlen=50))

    # ---- learning -------------------------------------------------------
    def learn(self, txns: list[dict]) -> None:
        for t in txns:
            self._absorb(t)

    def _absorb(self, t: dict, update_profile: bool = True) -> None:
        self.recent[t["card_id"]].append(t)
        if not update_profile:
            return
        p = self.profiles[t["card_id"]]
        p.amounts.append(float(t["amount"]))
        p.mccs.add(t["mcc"])
        p.hours.append(_ts(t).hour)
        p.countries.add(t["country"])

    # ---- scoring --------------------------------------------------------
    def score(self, t: dict) -> Scored:
        card, amt, now = t["card_id"], float(t["amount"]), _ts(t)
        p, recent = self.profiles[card], self.recent[card]
        hits: dict[str, str] = {}

        if p.amounts and p.std:
            z = (amt - p.mean) / p.std
            if z > 4 and amt > 5 * p.median:
                hits["R01"] = f"{_inr(amt)} is {amt / p.median:.0f}x this card's typical {_inr(p.median)}"
        if p.mccs and t["mcc"] not in p.mccs:
            hits["R02"] = f"never used at {t['category']} before"
        if recent:
            last = recent[-1]
            mins = max((now - _ts(last)).total_seconds() / 60, 1)
            km = _km(last["city"], t["city"])
            if km > 500 and km / (mins / 60) > 900:
                hits["R03"] = (f"{km:,.0f} km from the previous purchase in {last['city']} "
                               f"only {mins:.0f} min earlier")
        window = [r for r in recent if now - _ts(r) <= timedelta(minutes=20)]
        probes = [r for r in window if float(r["amount"]) < 10 and r["channel"] == "ECOM"]
        if len(probes) >= 2:
            hits["R04"] = f"{len(probes)} sub-₹10 online probes in the last 20 min"
        if p.hours and p.hour_share(now.hour) < 0.02 and now.hour < 6:
            hits["R05"] = f"{now:%H:%M} is outside this cardholder's normal hours"
        if t["mcc"] in RISKY_MCC:
            hits["R06"] = f"{t['category']} is a high-risk category"
        if p.countries and t["country"] not in p.countries:
            hits["R07"] = f"first transaction in {t['city']} ({t['country']})"
        hour_burst = [r for r in recent if now - _ts(r) <= timedelta(hours=1)]
        if len(hour_burst) >= 5:
            hits["R08"] = f"{len(hour_burst) + 1} transactions within an hour"

        risk = 1.0
        for code in hits:
            risk *= 1 - RULES[code][0]
        score = round((1 - risk) * 100)
        decision = "DECLINE" if score >= DECLINE_AT else "REVIEW" if score >= REVIEW_AT else "APPROVE"
        explanation = self._explain(t, score, decision, hits)
        # keep learning from the live stream, but never let suspicious spend
        # become part of the cardholder's "normal" (that's how fraud hides itself)
        self._absorb(t, update_profile=decision == "APPROVE")
        return Scored(t, score, decision, list(hits), explanation)

    @staticmethod
    def _explain(t: dict, score: int, decision: str, hits: dict[str, str]) -> str:
        head = f"{decision.title()} (risk {score}/100): {_inr(float(t['amount']))} at {t['category']}, {t['city']}"
        if not hits:
            return head + " - matches the cardholder's normal pattern."
        return head + " - " + "; ".join(hits.values()) + "."


def evaluate(results: list[Scored]) -> dict:
    """Precision / recall against the synthetic labels."""
    out = {}
    for name, flagged in {
        "decline": lambda s: s.decision == "DECLINE",
        "review_or_decline": lambda s: s.decision != "APPROVE",
    }.items():
        tp = sum(1 for s in results if flagged(s) and s.txn["is_fraud"] == "1")
        fp = sum(1 for s in results if flagged(s) and s.txn["is_fraud"] != "1")
        fn = sum(1 for s in results if not flagged(s) and s.txn["is_fraud"] == "1")
        out[name] = {
            "flagged": tp + fp,
            "precision": tp / (tp + fp) if tp + fp else 0.0,
            "recall": tp / (tp + fn) if tp + fn else 0.0,
        }
    fraud_amt = sum(float(s.txn["amount"]) for s in results if s.txn["is_fraud"] == "1")
    stopped = sum(float(s.txn["amount"]) for s in results
                  if s.txn["is_fraud"] == "1" and s.decision == "DECLINE")
    out["fraud_value"] = fraud_amt
    out["fraud_value_blocked"] = stopped
    return out
