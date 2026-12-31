"""python -m agentpath                      demo: a sample learner's plan + the company view + docs/report.html
python -m agentpath quiz                 take the 15-question skills check and get your plan
python -m agentpath plan --role finance --answers BABBB…   plan from saved answers
python -m agentpath check 1              check your lab exercise (1, 2 or 3)
python -m agentpath roles                list roles and their targets
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from .assess import QUESTIONS, parse, score
from .curriculum import LEVELS, ROLES, SKILLS
from .planner import build

ROOT = Path(__file__).resolve().parent.parent
SAMPLE = ("finance", "BAABABAABBABABB")  # a finance analyst who has used chatbots, not agents


def show_plan(plan, out=print):
    role = ROLES[plan.role]
    out(f"\nYOUR PLAN · {role.name} · {plan.hours:g} hours over {len(plan.weeks)} weeks")
    out("  skill        now → target")
    for s in SKILLS:
        now, tgt = plan.current.get(s, 0), plan.target[s]
        mark = "✓" if now >= tgt else "·" * (tgt - now)
        out(f"  {s:<12} {LEVELS[now]:>12} → {LEVELS[tgt]:<12} {mark}")
    for i, week in enumerate(plan.weeks, 1):
        out(f"  Week {i}")
        for m in week:
            lab = f"  [lab {m.lab}: python -m agentpath check {m.lab}]" if m.lab else ""
            out(f"    {m.mid} {m.title} ({m.hours:g} h): {m.resource}{lab}")
    out(f"  Practise on your own work: {role.practice}")
    out(f"  Capstone: {role.capstone}")


def quiz() -> list[int]:
    answers = []
    for i, q in enumerate(QUESTIONS, 1):
        print(f"\n{i}/{len(QUESTIONS)} {q.text}")
        for k, o in zip("ABC", q.options):
            print(f"   {k}) {o}")
        while (a := input("   your answer: ").strip().upper()) not in ("A", "B", "C"):
            pass
        answers.append("ABC".index(a))
    print("\nYour answers (save them to re-plan later): " + "".join("ABC"[a] for a in answers))
    return answers


def main(argv=None):
    ap = argparse.ArgumentParser(prog="agentpath")
    ap.add_argument("cmd", nargs="?", default="demo", choices=["demo", "quiz", "plan", "check", "roles"])
    ap.add_argument("n", nargs="?", type=int, help="lab number for check")
    ap.add_argument("--role", choices=list(ROLES), default="finance")
    ap.add_argument("--answers", help=f"{len(QUESTIONS)} letters A/B/C, in question order")
    ap.add_argument("--hours", type=float, default=3.0, help="hours per week you can spend (default 3)")
    ap.add_argument("--no-report", action="store_true")
    a = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    if a.cmd == "roles":
        for k, r in ROLES.items():
            print(f"{k:8} {r.name:32} " + "  ".join(f"{s}={LEVELS[v]}" for s, v in r.target.items()))
        return
    if a.cmd == "check":
        from .labs.checks import TITLES, run_check
        if a.n not in TITLES:
            sys.exit("usage: python -m agentpath check 1|2|3")
        results = run_check(a.n)
        print(f"Lab {a.n}: {TITLES[a.n]}")
        for ok, msg in results:
            print(f"  {'✓' if ok else '✗'} {msg}")
        passed = sum(ok for ok, _ in results)
        print(f"  {passed}/{len(results)} checks pass" + ("  🎉 done" if passed == len(results) else ""))
        return
    if a.cmd == "quiz":
        show_plan(build(a.role, score(quiz()), a.hours))
        return
    if a.cmd == "plan":
        if not a.answers:
            sys.exit("give --answers, or run: python -m agentpath quiz --role " + a.role)
        show_plan(build(a.role, score(parse(a.answers)), a.hours))
        return

    # demo
    role, ans = SAMPLE
    plan = build(role, score(parse(ans)), a.hours)
    print("SAMPLE LEARNER: a finance analyst who uses chatbots but has never set up an agent")
    show_plan(plan)
    from .cohort import simulate, summarise
    people = simulate()
    s = summarise(people, a.hours)
    print(f"\nCOMPANY VIEW: {s['people']} employees took the skills check (synthetic)")
    print(f"  learning needed: {s['total_hours']:,.0f} hours in total, median {s['median_weeks']} weeks at {a.hours:g} h/week")
    print("  biggest average gap (levels short of the role's target):")
    for r, g in s["gaps"].items():
        top = max(g, key=g.get)
        print(f"    {ROLES[r].name:32} {top:<9} {g[top]:.1f}")
    print("  modules most people need (run these as live cohorts):")
    for m, n in s["demand"][1:6]:
        print(f"    {m.mid} {m.title:44} {n} people")
    if not a.no_report:
        from .report import write_report
        out = write_report(plan, s, ROOT / "docs" / "report.html")
        print(f"\nReport: {os.path.relpath(out)}")
