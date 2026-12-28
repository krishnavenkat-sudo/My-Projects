"""The agent loop: read → write → grade → fix the weakest part → re-grade → pick, with a trace of every step.

Stops when each platform has three strong, different hooks, or after MAX_ROUNDS.
Writers can be rules or Claude; the grader and the grounding gate are always the same code.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .extract import Facts, extract
from .grade import PLATFORMS, Grade, grade
from .tools import FIXERS, Hook, write

TARGET = 80      # a hook this good stops the agent working on that platform
MAX_ROUNDS = 3
PICKS = 3


@dataclass
class Result:
    draft: str
    facts: Facts
    hooks: list[Hook]
    grades: dict                  # (text, platform) → Grade
    picks: dict                   # platform → [Hook]
    rejected: list[tuple[Hook, Grade]]
    trace: list[str] = field(default_factory=list)
    rounds: int = 0

    def g(self, h: Hook, p: str) -> Grade:
        return self.grades[(h.text, p)]


def _similar(a: str, b: str) -> bool:
    x, y = set(a.lower().split()), set(b.lower().split())
    return len(x & y) / max(1, len(x | y)) > .5


def _pick(cands: list[Hook], gr, platform: str) -> list[Hook]:
    ranked = sorted((h for h in cands if gr[(h.text, platform)].grounded and h.pattern != "your opener"),
                    key=lambda h: -gr[(h.text, platform)].total)
    out = []
    for strict in (True, False):  # first pass: one per pattern; second: fill up with any distinct hook
        for h in ranked:
            if len(out) == PICKS:
                return out
            if h not in out and all((h.pattern != o.pattern or not strict) and not _similar(h.text, o.text) for o in out):
                out.append(h)
    return out


def run(draft: str, writer=None, platforms=tuple(PLATFORMS)) -> Result:
    facts = extract(draft)
    trace = [f"read: {len(facts.sentences)} sentences, {len(facts.stats)} with numbers, "
             f"{len(facts.contrasts)} with a turn, {len(facts.lessons)} lessons"]
    hooks = write(facts)
    trace.append(f"write (rules): {len(hooks)} candidates across {len({h.pattern for h in hooks})} patterns")
    if writer:
        extra = writer(draft)
        hooks += extra
        trace.append(f"write (Claude): {len(extra)} more candidates")
    grades: dict = {}

    def score(h: Hook):
        for p in platforms:
            grades.setdefault((h.text, p), grade(h.text, draft, p))

    for h in hooks:
        score(h)
    rejected = [h for h in hooks if not grades[(h.text, platforms[0])].grounded]
    for h in rejected:
        trace.append(f"reject: \"{h.text[:60]}\" ({grades[(h.text, platforms[0])].problems[0]})")

    rounds = 0
    for rounds in range(1, MAX_ROUNDS + 1):
        open_platforms = [p for p in platforms
                          if sum(grades[(h.text, p)].total >= TARGET for h in _pick(hooks, grades, p)) < PICKS]
        if not open_platforms:
            trace.append(f"stop: every platform has {PICKS} hooks scoring {TARGET}+")
            rounds -= 1
            break
        made = 0
        for p in open_platforms:
            for h in list(hooks):
                gr: Grade = grades[(h.text, p)]
                if not gr.grounded or gr.total >= TARGET:
                    continue
                for weak in gr.weakest_first():  # try the fix for the weakest part; if it can't help, the next
                    new = FIXERS[weak](h, facts)
                    if not new or any(new == x.text for x in hooks):
                        continue
                    child = Hook(new, h.pattern if h.pattern != "your opener" else "rewrite of your opener",
                                 parent=h.text, tool=FIXERS[weak].__name__, source=h.source)
                    score(child)
                    cg = grades[(new, p)]
                    if cg.grounded and cg.total > gr.total:
                        hooks.append(child)
                        made += 1
                        trace.append(f"round {rounds} · {p}: weakest was {weak} → {child.tool}: "
                                     f"{gr.total:.0f} → {cg.total:.0f}")
                        break
        if not made:
            trace.append(f"round {rounds}: no fix improved anything, stopping")
            break
    picks = {p: _pick(hooks, grades, p) for p in platforms}
    for p in platforms:
        best = picks[p][0] if picks[p] else None
        if best:
            trace.append(f"pick · {p}: \"{best.text[:70]}\" ({grades[(best.text, p)].total:.0f})")
    return Result(draft, facts, hooks, grades, picks,
                  [(h, grades[(h.text, platforms[0])]) for h in rejected], trace, rounds)
