"""Autonomy is earned with evidence. The pilot gives an accuracy estimate, not the truth.

We treat accuracy as uncertain (a Beta distribution from the pilot's right/wrong counts), run 4,000 draws,
and pick the cheapest level that is safe in at least 90% of draws and saves money in at least 80%.
We also ask: how many more pilot cases would unlock the next level?
"""
from __future__ import annotations

import random
from dataclasses import dataclass

from .model import LEVELS, Process, outcome

DRAWS = 4000
SAFE_CONF = 0.90
SAVE_CONF = 0.80


@dataclass
class Decision:
    process: Process
    level: int
    p_safe: list            # per level: share of draws within the risk cap
    p_saves: list           # per level: share of draws cheaper than human only
    exp_cost: list          # per level: mean ₹ per case
    saving_year: tuple      # (P10, P50, P90) ₹ per year at the chosen level
    naive_level: int        # what you'd pick if you trusted the pilot rate as exact
    unlock: tuple | None    # (level, pilot cases needed) for the next level up, at the same observed rate


def _draws(ok: int, n: int, rng: random.Random, k: int = DRAWS) -> list[float]:
    return [rng.betavariate(ok + 1, n - ok + 1) for _ in range(k)]


def _stats(p: Process, accs: list[float]):
    k = len(accs)
    human = [outcome(p, 0, a).cost for a in accs]
    p_safe, p_saves, exp_cost, per = [], [], [], []
    for lv in range(len(LEVELS)):
        outs = [outcome(p, lv, a) for a in accs]
        per.append(outs)
        p_safe.append(sum(o.within_risk for o in outs) / k)
        p_saves.append(1.0 if lv == 0 else sum(o.cost < h for o, h in zip(outs, human)) / k)
        exp_cost.append(sum(o.cost for o in outs) / k)
    return p_safe, p_saves, exp_cost, per, human


def _choose(p_safe, p_saves, exp_cost) -> int:
    ok = [lv for lv in range(len(LEVELS)) if lv == 0 or (p_safe[lv] >= SAFE_CONF and p_saves[lv] >= SAVE_CONF)]
    return min(ok, key=lambda lv: exp_cost[lv])


def decide(p: Process, seed: int = 11) -> Decision:
    rng = random.Random(seed)
    accs = _draws(p.pilot_ok, p.pilot_n, rng)
    p_safe, p_saves, exp_cost, per, human = _stats(p, accs)
    level = _choose(p_safe, p_saves, exp_cost)
    sav = sorted((h - o.cost) * p.volume * 12 for o, h in zip(per[level], human))
    q = lambda f: sav[int(f * (len(sav) - 1))]
    point = p.pilot_ok / p.pilot_n
    naive = min((outcome(p, lv, point) for lv in range(len(LEVELS)) if outcome(p, lv, point).within_risk),
                key=lambda o: o.cost).level

    unlock = None
    cheaper = [lv for lv in range(len(LEVELS)) if lv > level and outcome(p, lv, point).within_risk
               and outcome(p, lv, point).cost < outcome(p, level, point).cost]
    if cheaper:
        target = min(cheaper, key=lambda lv: outcome(p, lv, point).cost)
        for n in (100, 200, 300, 500, 750, 1000, 1500, 2000, 3000, 5000):
            if n <= p.pilot_n:
                continue
            ok = round(point * n)
            ps, pv, _, _, _ = _stats(p, _draws(ok, n, random.Random(seed), 1500))
            if ps[target] >= SAFE_CONF and pv[target] >= SAVE_CONF:
                unlock = (target, n)
                break
    return Decision(p, level, p_safe, p_saves, exp_cost, (q(.1), q(.5), q(.9)), naive, unlock)
