"""Two-proportion z-test, confidence interval and sample size: stdlib only."""
from __future__ import annotations

import math


def phi(z: float) -> float:
    return 0.5 * (1 + math.erf(z / math.sqrt(2)))


def two_prop(x_c: int, n_c: int, x_t: int, n_t: int) -> dict:
    pc, pt = x_c / n_c, x_t / n_t
    pool = (x_c + x_t) / (n_c + n_t)
    se0 = math.sqrt(pool * (1 - pool) * (1 / n_c + 1 / n_t))
    z = (pt - pc) / se0 if se0 else 0.0
    se = math.sqrt(pc * (1 - pc) / n_c + pt * (1 - pt) / n_t)
    diff = pt - pc
    return {"control": pc, "treatment": pt, "abs_lift": diff,
            "rel_lift": diff / pc if pc else 0.0,
            "ci95": (diff - 1.96 * se, diff + 1.96 * se),
            "p_value": 2 * (1 - phi(abs(z))), "z": z}


def sample_size(p_base: float, mde_rel: float, alpha: float = 0.05, power: float = 0.8) -> int:
    """Drivers per group needed to detect a relative lift of mde_rel."""
    p2 = p_base * (1 + mde_rel)
    za, zb = 1.959964, {0.8: 0.841621, 0.9: 1.281552}[power]
    pbar = (p_base + p2) / 2
    num = (za * math.sqrt(2 * pbar * (1 - pbar)) + zb * math.sqrt(p_base * (1 - p_base) + p2 * (1 - p2))) ** 2
    return math.ceil(num / (p2 - p_base) ** 2)
