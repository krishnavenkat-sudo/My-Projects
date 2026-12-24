"""Which metric should be the program's north star? Test candidates against 2-year value
across many random program designs."""
from __future__ import annotations

import random
import statistics

from .model import Program, run


def designs(k: int = 40, seed: int = 3) -> list[Program]:
    rng = random.Random(seed)
    out = []
    for i in range(k):
        base = rng.choice([1, 1.5, 2, 3, 4])
        bonus = base * rng.choice([1, 2, 3, 4, 6])
        ms = rng.choice([0, 0, 150_000, 250_000, 400_000])
        out.append(Program(f"design {i}", base, bonus, ms, rng.choice([5_000, 10_000, 20_000]) if ms else 0,
                           rng.choice([1e12, 15_000, 30_000])))
    return out


CANDIDATES = {
    "Total card spend": lambda o: o.spend,
    "Points issued": lambda o: o.points_issued,
    "Redemption rate": lambda o: o.redemption_rate,
    "Engaged members (earn + redeem)": lambda o: o.engaged,
    "Spend per ₹1 of rewards cost": lambda o: o.spend / o.rewards_cost,
    "Net margin per engaged member": lambda o: o.profit / max(o.engaged, 1),
}


def corr(x, y):
    mx, my = statistics.fmean(x), statistics.fmean(y)
    sx = sum((a - mx) ** 2 for a in x) ** 0.5
    sy = sum((b - my) ** 2 for b in y) ** 0.5
    return sum((a - mx) * (b - my) for a, b in zip(x, y)) / (sx * sy)


def evaluate(k: int = 40, n: int = 3000) -> list[tuple[str, float]]:
    outs = [run(p, n=n) for p in designs(k)]
    value = [o.profit + o.year2_value for o in outs]
    return sorted(((name, corr([f(o) for o in outs], value)) for name, f in CANDIDATES.items()), key=lambda x: -x[1])
