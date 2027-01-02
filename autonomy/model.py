"""Cost per case at five levels of agent autonomy, including the cost of the mistakes nobody catches.

    0 Human only        a person does the work
    1 Assist            the agent drafts, the person does the work faster
    2 Approve each      the agent does the work, a person reviews every case
    3 Spot-check        a person reviews what the agent flags as unsure, plus a random sample
    4 Full autonomy     the agent does the work; nobody checks before it counts

cost per case = people time + agent runs + platform cost + (chance an error gets through × what an error costs)
"""
from __future__ import annotations

from dataclasses import dataclass

LEVELS = ["Human only", "Assist", "Approve each", "Spot-check", "Full autonomy"]

ASSIST_SAVING = 0.35   # an agent draft saves a person about a third of the work
ASSIST_ERR = 0.85      # and catches a few of their slips
REVIEW_SHARE = 0.25    # reviewing a case takes a quarter of the time of doing it
CATCH = 0.90           # a reviewer catches 9 in 10 agent errors they look at
FLAG_RECALL = 0.60     # the agent flags 6 in 10 of its own errors as "unsure"
FALSE_FLAG = 0.05      # and flags 5% of its correct work too
SAMPLE = 0.10          # spot-check reviews 10% of unflagged cases at random


@dataclass(frozen=True)
class Process:
    key: str
    name: str
    volume: int            # cases per month
    human_min: float       # minutes for a person to do one case
    rate: float            # loaded cost per person-hour, ₹
    human_err: float       # share of cases a person gets wrong (and nobody catches)
    error_cost: float      # ₹ cost of one uncaught error (refund, rework, fine, lost customer)
    agent_cost: float      # ₹ per agent run (model + tools)
    fixed_month: float     # ₹ per month to run the agent on this process (integration, monitoring, evals)
    pilot_n: int           # pilot cases run
    pilot_ok: int          # pilot cases the agent got right
    regulated: bool        # if True, errors getting through may not exceed the human rate

    @property
    def risk_cap(self) -> float:
        """The most uncaught errors we accept: the human rate if regulated, 1.5× otherwise."""
        return self.human_err * (1.0 if self.regulated else 1.5)


@dataclass
class Outcome:
    level: int
    cost: float            # ₹ per case, all in
    people: float
    agent: float
    fixed: float
    error: float
    uncaught: float        # share of cases with an error that gets through
    within_risk: bool


def outcome(p: Process, level: int, acc: float) -> Outcome:
    """acc = chance the agent gets a case right."""
    wage = p.rate / 60
    miss = 1 - acc
    fix = p.human_min * wage                     # redoing a caught error costs a full case
    if level == 0:
        people, agent, fixed, uncaught = p.human_min * wage, 0.0, 0.0, p.human_err
    elif level == 1:
        people, agent, uncaught = p.human_min * (1 - ASSIST_SAVING) * wage, p.agent_cost, p.human_err * ASSIST_ERR
        fixed = p.fixed_month / p.volume
    elif level == 2:
        caught = miss * CATCH
        people = REVIEW_SHARE * p.human_min * wage + caught * fix
        agent, fixed, uncaught = p.agent_cost, p.fixed_month / p.volume, miss - caught
    elif level == 3:
        flagged = miss * FLAG_RECALL + acc * FALSE_FLAG
        reviewed = flagged + (1 - flagged) * SAMPLE
        seen_errors = miss * (FLAG_RECALL + (1 - FLAG_RECALL) * SAMPLE)
        caught = seen_errors * CATCH
        people = reviewed * REVIEW_SHARE * p.human_min * wage + caught * fix
        agent, fixed, uncaught = p.agent_cost, p.fixed_month / p.volume, miss - caught
    else:
        people, agent, fixed, uncaught = 0.0, p.agent_cost, p.fixed_month / p.volume, miss
    error = uncaught * p.error_cost
    return Outcome(level, people + agent + fixed + error, people, agent, fixed, error, uncaught,
                   uncaught <= p.risk_cap + 1e-12)


def best(p: Process, acc: float) -> Outcome:
    ok = [outcome(p, lv, acc) for lv in range(len(LEVELS))]
    ok = [o for o in ok if o.within_risk] or [ok[0]]
    return min(ok, key=lambda o: o.cost)


def inr(v: float) -> str:
    """₹ in lakh or crore, the way Indian finance teams read it."""
    sign = "−" if v < 0 else ""
    v = abs(v)
    return f"{sign}₹{v / 1e7:,.1f} cr" if v >= 1e7 else f"{sign}₹{v / 1e5:,.1f}L"
