"""Turn a role and a skills check into a week-by-week plan.

Pick the modules that close the gap between where you are and where your role needs to be,
add anything they depend on, order them so prerequisites come first and the biggest gaps early,
then fit them into the hours you have each week.
"""
from __future__ import annotations

from dataclasses import dataclass

from .curriculum import BY_ID, MODULES, ROLES, Module


@dataclass
class Plan:
    role: str
    current: dict
    target: dict
    weeks: list          # list of lists of Module
    hours: float
    skipped: list        # modules you already know

    @property
    def gap(self) -> dict:
        return {s: max(0, self.target[s] - self.current.get(s, 0)) for s in self.target}


def _with_prereqs(chosen: set[str], current: dict) -> set[str]:
    stack = list(chosen)
    while stack:
        for p in BY_ID[stack.pop()].prereqs:
            m = BY_ID[p]
            if p not in chosen and m.level > current.get(m.skill, 0):
                chosen.add(p)
                stack.append(p)
    return chosen


def build(role_key: str, current: dict, hours_per_week: float = 3.0) -> Plan:
    role = ROLES[role_key]
    need = {m.mid for m in MODULES
            if current.get(m.skill, 0) < m.level <= role.target[m.skill] and m.mid != "M16"}
    need = _with_prereqs(need | {"M16"}, current)  # everyone ends with a capstone on their own work
    gap = {s: role.target[s] - current.get(s, 0) for s in role.target}

    ordered: list[Module] = []
    done = {m.mid for m in MODULES if m.mid not in need}
    while len(ordered) < len(need):
        ready = [BY_ID[i] for i in need if BY_ID[i] not in ordered and all(p in done for p in BY_ID[i].prereqs)]
        nxt = min(ready, key=lambda m: (m.mid == "M16", m.level, -gap.get(m.skill, 0), m.mid))
        ordered.append(nxt)
        done.add(nxt.mid)

    # fill each week in order; if the next module doesn't fit, pull forward a later one that does
    weeks, left, placed = [], list(ordered), {m.mid for m in MODULES if m.mid not in need}
    while left:
        week, used = [], 0.0
        for m in list(left):
            fits = used + m.hours <= hours_per_week + 0.01 or not week
            if fits and all(p in placed for p in m.prereqs):
                week.append(m)
                used += m.hours
                left.remove(m)
                placed.add(m.mid)
        weeks.append(week)
    skipped = [m for m in MODULES if m.level <= current.get(m.skill, 0)]
    return Plan(role_key, current, dict(role.target), weeks, sum(m.hours for m in ordered), skipped)
