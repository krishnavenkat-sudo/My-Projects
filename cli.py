"""python -m expectgap                       score the sample companies, write docs/report.html
python -m expectgap audit                 answer 30 yes/partly/no checks about your company, get your gaps
python -m expectgap score my-company.json score a saved audit
python -m expectgap shopper               the 10 mystery-shopper tests to run on your own channels first
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from .expectations import BY_KEY, EXPECTATIONS, SEGMENTS
from .score import score

ROOT = Path(__file__).resolve().parent.parent
BAR = "█"


def show(r) -> None:
    print(f"\n━━ {r.name} · {r.industry}")
    print(f"  AI Expectation Gap Index: {r.index:.0f} / 100  (0 = meets every expectation its customers have)")
    print("  by segment: " + " · ".join(f"{SEGMENTS[s][0].split(' (')[0]} {v:.0f}" for s, v in r.segment_index.items()))
    print(f"  {'expectation':34} {'delivers':>8} {'matters':>8} {'gap':>5}")
    for e in sorted(EXPECTATIONS, key=lambda e: -r.gap[e.key]):
        k = e.key
        print(f"  {e.promise:34} {r.delivery[k]:>7.0f}% {r.importance[k]:>7.1f}/5 {r.gap[k]:>5.0f}  {BAR * int(r.gap[k] / 10):<8} {r.quadrant[k]}")
    print("  FIX FIRST")
    for k, g, fails in r.fix_first:
        print(f"    {BY_KEY[k].promise} (gap {g:.0f})")
        for f in fails:
            print(f"      - {f}")
    b = r.budget
    print(f"  AI BUDGET: {b['closes_top_gap']}% closes a top-3 gap · {b['other_expectations']}% other expectations · "
          f"{b['theatre']}% matches no consumer expectation")
    for i in r.initiatives:
        tag = BY_KEY[i["serves"]].promise if i["serves"] else "no consumer expectation"
        print(f"    {i['budget_pct']:>3}%  {i['name']:44} → {tag}")


def audit() -> dict:
    print("Answer each check for your company: y = yes, p = partly, n = no.")
    print("Tip: run the mystery-shopper test first (python -m expectgap shopper). Be honest; this is for you.\n")
    name = input("Company name: ").strip() or "My company"
    answers = {}
    for e in EXPECTATIONS:
        print(f"\n{e.promise}\n  ({e.why})")
        s = ""
        for c in e.checks:
            while (a := input(f"  {c}? [y/p/n] ").strip().lower()[:1]) not in ("y", "p", "n"):
                pass
            s += a
        answers[e.key] = s
    print("\nYour customer mix, in % (must add up to 100):")
    mix = {}
    for k, (label, _) in SEGMENTS.items():
        mix[k] = float(input(f"  {label}: ") or 0)
    return {"name": name, "industry": "", "mix": mix, "answers": answers, "initiatives": []}


def main(argv=None):
    ap = argparse.ArgumentParser(prog="expectgap")
    ap.add_argument("cmd", nargs="?", default="demo", choices=["demo", "audit", "score", "shopper"])
    ap.add_argument("file", nargs="?")
    ap.add_argument("--no-report", action="store_true")
    a = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if a.cmd == "shopper":
        print("MYSTERY-SHOPPER TESTS: run these on your own app, chat and phone line before you audit.\n")
        for i, e in enumerate(EXPECTATIONS, 1):
            print(f"{i:>2}. {e.promise}\n    {e.shopper_test}")
        return
    if a.cmd == "audit":
        company = audit()
        out = ROOT / "companies" / "my-company.json"
        out.write_text(json.dumps(company, indent=2), encoding="utf-8")
        show(score(company))
        print(f"\nSaved to {os.path.relpath(out)}. Add your AI initiatives there to check where the budget goes.")
        return
    if a.cmd == "score":
        show(score(json.loads(Path(a.file).read_text(encoding="utf-8"))))
        return
    results = [score(json.loads(p.read_text(encoding="utf-8"))) for p in sorted((ROOT / "companies").glob("*.json"))
               if p.name != "my-company.json"]
    for r in results:
        show(r)
    avg = lambda f: sum(f(r) for r in results) / len(results)
    print(f"\nACROSS {len(results)} COMPANIES: {avg(lambda r: r.budget['theatre']):.0f}% of AI budget matches no consumer "
          f"expectation; {avg(lambda r: r.budget['closes_top_gap']):.0f}% goes to the customer's top-3 gaps.")
    if not a.no_report:
        from .report import write_report
        out = write_report(results, ROOT / "docs" / "report.html")
        print(f"Report: {os.path.relpath(out)}")
