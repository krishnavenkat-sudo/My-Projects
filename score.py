"""Score a company against what its customers expect.

delivery (0–100) = how well the company meets an expectation, from its yes / partly / no checks
gap              = importance to a segment (1–5, as a share of 5) × (100 − delivery)
Gap Index        = average gap, weighted by the company's customer mix. 0 = meets every expectation.
"""
from __future__ import annotations

from dataclasses import dataclass

from .expectations import BY_KEY, EXPECTATIONS, SEGMENTS

VALUE = {"y": 1.0, "p": 0.5, "n": 0.0}


@dataclass
class Result:
    name: str
    industry: str
    delivery: dict              # key → 0–100
    importance: dict            # key → 1–5, blended by customer mix
    gap: dict                   # key → gap, blended
    segment_index: dict         # segment → Gap Index for that segment alone
    index: float
    fix_first: list             # [(key, gap, [failing checks])]
    budget: dict                # closes_top_gap / other_expectations / theatre → % of AI budget
    initiatives: list
    quadrant: dict              # key → fix now | keep it up | over-served | watch


def _gap(importance: float, delivery: float) -> float:
    return importance / 5 * (100 - delivery)


def score(company: dict) -> Result:
    ans = company["answers"]
    delivery = {e.key: round(100 * sum(VALUE[c] for c in ans[e.key]) / len(e.checks), 1) for e in EXPECTATIONS}
    mix = company["mix"]
    total = sum(mix.values())
    importance = {k: sum(SEGMENTS[s][1][k] * w for s, w in mix.items()) / total for k in delivery}
    gap = {k: round(_gap(importance[k], delivery[k]), 1) for k in delivery}
    seg_index = {s: round(sum(_gap(SEGMENTS[s][1][k], delivery[k]) for k in delivery) / len(delivery), 1)
                 for s in SEGMENTS}
    index = round(sum(seg_index[s] * w for s, w in mix.items()) / total, 1)

    ranked = sorted(gap, key=gap.get, reverse=True)
    fix = [(k, gap[k], [c for c, a in zip(BY_KEY[k].checks, ans[k]) if a != "y"]) for k in ranked[:3]]
    top = set(ranked[:3])
    budget = {"closes_top_gap": 0, "other_expectations": 0, "theatre": 0}
    for i in company["initiatives"]:
        bucket = "theatre" if not i["serves"] else "closes_top_gap" if i["serves"] in top else "other_expectations"
        budget[bucket] += i["budget_pct"]

    quadrant = {}
    for k in delivery:
        hi_imp, hi_del = importance[k] >= 3.3, delivery[k] >= 60
        quadrant[k] = ("fix now" if hi_imp and not hi_del else "keep it up" if hi_imp
                       else "over-served" if hi_del else "watch")
    return Result(company["name"], company["industry"], delivery, importance, gap, seg_index, index, fix, budget,
                  company["initiatives"], quadrant)
