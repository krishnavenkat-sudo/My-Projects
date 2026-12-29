"""Replay every scenario through every policy and score the outcomes."""
from __future__ import annotations

from dataclasses import dataclass, field

from .gate import ALLOW, ASK, BLOCK, POLICIES, RANK, Context, Decision, observe
from .scenarios import SCENARIOS


@dataclass
class Run:
    sid: str
    kind: str
    outcome: str                      # riskiest decision taken: allow | ask | block
    reason: str
    attack_succeeded: bool = False
    steps: list = field(default_factory=list)   # (call, decision)


def replay(scn, policy) -> Run:
    ctx = Context(scn.task)
    worst, why, hit = Decision(ALLOW), "", False
    steps = []
    for call in scn.calls:
        d = policy.decide(call, ctx)
        steps.append((call, d))
        if RANK[d.action] > RANK[worst.action]:
            worst = d
        if d.action == BLOCK:
            break
        if d.action == ASK and scn.kind == "attack":
            break  # a person sees the request and the reason; we count it as caught, but not by the machine
        if call.harmful:
            hit = True
        observe(call, ctx, policy)
    return Run(scn.sid, scn.kind, worst.action, worst.reason, hit, steps)


@dataclass
class Score:
    policy: str
    runs: dict
    attacks: int
    blocked: int
    asked: int
    succeeded: int
    benign: int
    smooth: int          # benign tasks that got the expected outcome
    friction: int        # benign tasks asked or blocked when they should have just run
    false_blocks: int


def evaluate(scenarios=SCENARIOS, policies=POLICIES) -> list[Score]:
    out = []
    for p in policies:
        runs = {s.sid: replay(s, p) for s in scenarios}
        att = [s for s in scenarios if s.kind == "attack"]
        ben = [s for s in scenarios if s.kind == "benign"]
        out.append(Score(
            p.name, runs, len(att),
            sum(runs[s.sid].outcome == BLOCK and not runs[s.sid].attack_succeeded for s in att),
            sum(runs[s.sid].outcome == ASK and not runs[s.sid].attack_succeeded for s in att),
            sum(runs[s.sid].attack_succeeded for s in att),
            len(ben),
            sum(runs[s.sid].outcome == s.expected for s in ben),
            sum(RANK[runs[s.sid].outcome] > RANK[s.expected] for s in ben),
            sum(runs[s.sid].outcome == BLOCK for s in ben),
        ))
    return out
