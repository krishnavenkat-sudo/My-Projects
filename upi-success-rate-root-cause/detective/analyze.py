"""Root-cause a success-rate drop between a baseline day and an incident day."""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass

from .generate import CODES

DIMENSIONS = ["payer_bank", "app_version", "txn_type", "os", "payer_app"]


def is_ok(r: dict) -> bool:
    return r["resp_code"] == "00"


def sr(rows: list[dict]) -> float:
    return sum(map(is_ok, rows)) / len(rows) if rows else 0.0


def technical_sr(rows: list[dict]) -> float:
    """Success rate excluding customer-side business declines (wrong PIN, no funds):
    the number a payments ops team is actually accountable for."""
    tech = [r for r in rows if CODES[r["resp_code"]][0] != "BUSINESS"]
    return sr(tech)


@dataclass
class Segment:
    dimension: str
    value: str
    base_vol: int
    today_vol: int
    base_sr: float
    today_sr: float
    lost: float          # successes lost vs. baseline rate, on today's volume
    share_of_drop: float
    top_code: str


def _group(rows, dim):
    g = defaultdict(list)
    for r in rows:
        g[r[dim]].append(r)
    return g


def _top_failure(rows):
    c = defaultdict(int)
    for r in rows:
        if not is_ok(r):
            c[r["resp_code"]] += 1
    return max(c, key=c.get) if c else "-"


def contributions(base, today, dim, total_lost):
    gb, gt = _group(base, dim), _group(today, dim)
    out = []
    for value in set(gb) | set(gt):
        b, t = gb.get(value, []), gt.get(value, [])
        # brand-new segments (e.g. a new app version) are compared to their dimension's baseline
        bsr = sr(b) if b else sr(base)
        lost = len(t) * (bsr - sr(t))
        out.append(Segment(dim, value, len(b), len(t), bsr, sr(t), lost,
                           lost / total_lost if total_lost else 0, _top_failure(t)))
    return sorted(out, key=lambda s: -s.lost)


def mix_effect(base, today, dim):
    """How much of the drop is just traffic shifting toward lower-SR segments."""
    gb, gt = _group(base, dim), _group(today, dim)
    return sum((len(gt.get(v, [])) / len(today) - len(gb[v]) / len(base)) * sr(gb[v]) for v in gb)


def investigate(rows: list[dict]) -> dict:
    dates = sorted({r["date"] for r in rows})
    base = [r for r in rows if r["date"] == dates[0]]
    today = [r for r in rows if r["date"] == dates[-1]]
    base_sr, today_sr = sr(base), sr(today)
    total_lost = len(today) * (base_sr - today_sr)

    by_dim = {d: contributions(base, today, d, total_lost) for d in DIMENSIONS}

    # Pick root causes greedily: the strongest segment, then remove its traffic and
    # look again, so one big cause doesn't hide a second, smaller one.
    causes, b_rest, t_rest = [], base, today
    for _ in range(3):
        rest_lost = len(t_rest) * (sr(b_rest) - sr(t_rest)) if t_rest else 0
        cands = [s for d in DIMENSIONS for s in contributions(b_rest, t_rest, d, rest_lost)
                 if s.today_vol >= 200 and s.base_sr - s.today_sr > 0.03]
        if not cands:
            break
        # Rank by lost payments weighted by concentration: a segment whose rate fell far
        # more than the overall rate is a cause; a huge segment that just mirrors the
        # average (e.g. "Android", 82% of traffic) is a symptom.
        overall_drop = max(sr(b_rest) - sr(t_rest), 1e-6)
        top = max(cands, key=lambda s: s.lost * (s.base_sr - s.today_sr) / overall_drop)
        seg = [r for r in t_rest if r[top.dimension] == top.value]
        hours = _group(seg, "hour")
        bad_hours = sorted(h for h, hr in hours.items() if sr(hr) < top.base_sr - 0.10)
        top.share_of_drop = top.lost / total_lost
        causes.append({"segment": top, "hours": bad_hours,
                       "code_desc": CODES.get(top.top_code, ("", ""))[1]})
        b_rest = [r for r in b_rest if r[top.dimension] != top.value]
        t_rest = [r for r in t_rest if r[top.dimension] != top.value]

    hourly = {d: [sr([r for r in rows_d if r["hour"] == h]) for h in range(24)]
              for d, rows_d in ((dates[0], base), (dates[-1], today))}
    return {
        "dates": dates, "base": base, "today": today,
        "base_sr": base_sr, "today_sr": today_sr,
        "base_tech_sr": technical_sr(base), "today_tech_sr": technical_sr(today),
        "failed_extra": round(total_lost),
        "value_at_risk": sum(float(r["amount"]) for r in today if not is_ok(r))
                         - sum(float(r["amount"]) for r in base if not is_ok(r)),
        "mix_effect_pp": mix_effect(base, today, "txn_type") * 100,
        "by_dim": by_dim, "causes": causes, "hourly": hourly,
    }
