"""Customer-level annual model of a credit card rewards program.

All numbers are synthetic and illustrative. Money is in rupees per year.
"""
from __future__ import annotations

import random
from dataclasses import dataclass

POINT_VALUE = 0.25          # ₹ per point at redemption
INTERCHANGE = 0.016         # issuer's share of spend
NIM_ON_REVOLVE = 0.28       # net interest margin on revolving balances, after cost of funds
ANNUAL_FEE = 999
BONUS_CATEGORY_SHARE = 0.30  # share of everyday spend that is dining + groceries

SEGMENTS = {
    # name: (share, base annual spend, revolving balance, spend elasticity to reward rate, base churn)
    "Transactors": (0.35, 320_000, 0, 0.30, 0.10),
    "Revolvers": (0.30, 170_000, 55_000, 0.06, 0.09),
    "Dormant": (0.20, 25_000, 0, 0.45, 0.25),
    "Points hunters": (0.15, 240_000, 0, 1.10, 0.20),
}


@dataclass
class Program:
    name: str
    base_pts_per_150: float = 2.0          # everyday earn
    bonus_pts_per_150: float = 2.0         # earn on dining + groceries
    milestone_spend: float = 0             # annual spend for a bonus (0 = none)
    milestone_pts: float = 0
    annual_cap_pts: float = 1e12

    def effective_rate(self) -> float:
        """Average reward value as a % of spend, before milestones."""
        pts = (1 - BONUS_CATEGORY_SHARE) * self.base_pts_per_150 + BONUS_CATEGORY_SHARE * self.bonus_pts_per_150
        return pts / 150 * POINT_VALUE


BASELINE = Program("A. Today: 2 pts / ₹150 flat")
PROGRAMS = [
    BASELINE,
    Program("B. Richer flat: 4 pts / ₹150", 4, 4),
    Program("C. 4x on dining & groceries, 1.5x elsewhere", 1.5, 8, annual_cap_pts=15_000),
    Program("D. Milestone: 10,000 bonus pts at ₹2.5L", 2, 2, 250_000, 10_000),
]


@dataclass
class Outcome:
    program: str
    customers: int
    spend: float
    interchange: float
    interest: float
    fees: float
    rewards_cost: float
    points_issued: float
    redemption_rate: float
    engaged: int              # earned and redeemed this year
    retained: float           # expected customers retained next year
    by_segment: dict

    @property
    def profit(self) -> float:
        return self.interchange + self.interest + self.fees - self.rewards_cost

    @property
    def year2_value(self) -> float:
        """Rough next-year value of the customers kept: average profit per customer x retained."""
        return self.profit / self.customers * self.retained


def run(program: Program, n: int = 10_000, seed: int = 21) -> Outcome:
    rng = random.Random(seed)
    base_rate = BASELINE.effective_rate()
    rate = program.effective_rate()
    tot = dict(spend=0.0, interchange=0.0, interest=0.0, fees=0.0, cost=0.0, pts=0.0, redeemed_pts=0.0,
               engaged=0, retained=0.0)
    seg_out = {s: {"spend": 0.0, "cost": 0.0, "profit": 0.0, "n": 0} for s in SEGMENTS}

    for _ in range(n):
        seg = rng.choices(list(SEGMENTS), [v[0] for v in SEGMENTS.values()])[0]
        _, spend0, revolve, elast, churn = SEGMENTS[seg]
        spend0 *= rng.lognormvariate(0, 0.5)
        # behavioural response to a richer (or leaner) reward rate, with diminishing returns
        lift = elast * (rate - base_rate) / base_rate
        spend = spend0 * (1 + max(min(lift, 1.5), -0.3) * rng.uniform(0.6, 1.4) * 0.5)
        # accelerators pull dining + grocery spend onto the card, mostly for hunters and transactors
        if program.bonus_pts_per_150 > program.base_pts_per_150 and seg in ("Points hunters", "Transactors"):
            spend *= 1.06 if seg == "Transactors" else 1.18
        pts = (spend * (1 - BONUS_CATEGORY_SHARE) * program.base_pts_per_150 +
               spend * BONUS_CATEGORY_SHARE * program.bonus_pts_per_150) / 150
        pts = min(pts, program.annual_cap_pts)
        # milestone: people within reach stretch to hit it
        if program.milestone_spend:
            if 0.75 * program.milestone_spend <= spend < program.milestone_spend and rng.random() < 0.55 + 0.25 * (seg == "Points hunters"):
                spend = program.milestone_spend
            if spend >= program.milestone_spend:
                pts += program.milestone_pts
        # redemption: meaningful balances get redeemed; small ones lapse (breakage)
        value = pts * POINT_VALUE
        p_redeem = min(0.95, 0.15 + value / 2500) * (1.25 if seg == "Points hunters" else 1.0)
        p_redeem = min(p_redeem, 0.97)
        redeemed = rng.random() < p_redeem
        redeemed_pts = pts * rng.uniform(0.7, 1.0) if redeemed else 0
        engaged = redeemed and spend > 50_000
        # retention: engaged members stay; hunters leave when a richer offer appears elsewhere
        c = churn * (0.55 if engaged else 1.0)
        interest = revolve * rng.uniform(0.6, 1.4) * NIM_ON_REVOLVE
        fee = 0 if spend >= 150_000 else ANNUAL_FEE
        cost = redeemed_pts * POINT_VALUE
        ic = spend * INTERCHANGE

        tot["spend"] += spend
        tot["interchange"] += ic
        tot["interest"] += interest
        tot["fees"] += fee
        tot["cost"] += cost
        tot["pts"] += pts
        tot["redeemed_pts"] += redeemed_pts
        tot["engaged"] += engaged
        tot["retained"] += 1 - c
        so = seg_out[seg]
        so["spend"] += spend
        so["cost"] += cost
        so["profit"] += ic + interest + fee - cost
        so["n"] += 1

    return Outcome(program.name, n, tot["spend"], tot["interchange"], tot["interest"], tot["fees"], tot["cost"],
                   tot["pts"], tot["redeemed_pts"] / tot["pts"], tot["engaged"], tot["retained"], seg_out)
