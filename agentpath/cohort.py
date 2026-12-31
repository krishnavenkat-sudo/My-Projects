"""The L&D view: run the skills check across a (synthetic) company and see where the gaps are.

Answers are simulated per role with different starting points (engineers know tools; most
business roles have used a chatbot but not an agent). Seeded, so the numbers are reproducible.
"""
from __future__ import annotations

import random
from collections import Counter
from dataclasses import dataclass

from .assess import QUESTIONS, score
from .curriculum import BY_ID, ROLES, SKILLS
from .planner import build

# chance of answering a question right, by role and question difficulty (level 1, 2, 3)
P_RIGHT = {
    "finance": (.80, .40, .15), "hr": (.75, .35, .10), "ops": (.80, .45, .20),
    "sales": (.85, .45, .15), "pm": (.90, .60, .35), "eng": (.95, .75, .50),
}
BOOST = {("eng", "tools"): .15, ("eng", "basics"): .1, ("pm", "redesign"): .1, ("sales", "context"): .1,
         ("finance", "trust"): -.05, ("hr", "tools"): -.1}
HEADCOUNT = {"finance": 30, "hr": 20, "ops": 45, "sales": 35, "pm": 20, "eng": 30}


@dataclass
class Employee:
    eid: str
    role: str
    levels: dict


def simulate(seed: int = 7) -> list[Employee]:
    rng = random.Random(seed)
    people = []
    for role, n in HEADCOUNT.items():
        for i in range(n):
            answers = []
            for q in QUESTIONS:
                p = P_RIGHT[role][q.level - 1] + BOOST.get((role, q.skill), 0)
                answers.append(q.answer if rng.random() < p else (q.answer + 1) % len(q.options))
            people.append(Employee(f"{role[:2].upper()}{i:03d}", role, score(answers)))
    return people


def summarise(people: list[Employee], hours_per_week: float = 3.0) -> dict:
    gaps = {r: {s: 0.0 for s in SKILLS} for r in ROLES}
    ready = Counter()
    count = Counter()
    hours, weeks = [], []
    demand = Counter()
    for e in people:
        plan = build(e.role, e.levels, hours_per_week)
        count[e.role] += 1
        for s, g in plan.gap.items():
            gaps[e.role][s] += g
        ready[e.role] += all(g == 0 for g in plan.gap.values())
        hours.append(plan.hours)
        weeks.append(len(plan.weeks))
        for w in plan.weeks:
            for m in w:
                demand[m.mid] += 1
    for r in gaps:
        for s in gaps[r]:
            gaps[r][s] /= max(count[r], 1)
    return {
        "people": len(people), "count": dict(count), "gaps": gaps, "ready": dict(ready),
        "total_hours": sum(hours), "median_weeks": sorted(weeks)[len(weeks) // 2],
        "demand": [(BY_ID[m], n) for m, n in demand.most_common()],
    }
