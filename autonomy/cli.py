"""python -m autonomy                 recommend an autonomy level for every process + docs/report.html
python -m autonomy --process nda   show one process in detail (cost at every level)
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from .decide import decide
from .model import LEVELS, inr, outcome
from .processes import BY_KEY, PROCESSES

ROOT = Path(__file__).resolve().parent.parent
L = inr


def full_auto_value(p) -> float:
    """What 'let the agent do everything' is worth per year, at the pilot's accuracy."""
    acc = p.pilot_ok / p.pilot_n
    return (outcome(p, 0, acc).cost - outcome(p, 4, acc).cost) * p.volume * 12


def detail(p) -> None:
    acc = p.pilot_ok / p.pilot_n
    print(f"\n{p.name}: {p.volume:,} cases/month, pilot {p.pilot_ok}/{p.pilot_n} right ({acc:.1%}), "
          f"an uncaught error costs ₹{p.error_cost:,.0f}, risk cap {p.risk_cap:.1%} of cases")
    print(f"  {'level':15} {'₹/case':>8} {'people':>8} {'agent':>6} {'platform':>8} {'errors':>8} {'errors through':>15}")
    for lv in range(len(LEVELS)):
        o = outcome(p, lv, acc)
        flag = "" if o.within_risk else "  over the risk cap"
        print(f"  {LEVELS[lv]:15} {o.cost:>8,.0f} {o.people:>8,.0f} {o.agent:>6,.0f} {o.fixed:>8,.0f} {o.error:>8,.0f} {o.uncaught:>14.2%}{flag}")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="autonomy")
    ap.add_argument("--process", choices=list(BY_KEY))
    ap.add_argument("--no-report", action="store_true")
    a = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if a.process:
        detail(BY_KEY[a.process])
        return
    decisions = [decide(p) for p in PROCESSES]
    print("AUTONOMY DIAL: how much should the agent do on its own, process by process?\n")
    print(f"  {'process':40} {'pilot':>8} {'recommended':>14} {'value / year (P10–P90)':>26}   note")
    for d in decisions:
        p = d.process
        lo, mid, hi = d.saving_year
        note = []
        if d.naive_level != d.level:
            note.append(f"pilot alone says {LEVELS[d.naive_level]}; not enough evidence yet")
        if d.unlock:
            lv, n = d.unlock
            months = (n - p.pilot_n) / p.volume
            note.append(f"{LEVELS[lv]} after ~{n:,} pilot cases" + (f" ({months:.0f} months of volume)" if months >= 1 else ""))
        val = f"{L(mid)} ({L(lo)}–{L(hi)})" if d.level else "keep it human"
        print(f"  {p.name:40} {p.pilot_ok:>3}/{p.pilot_n:<4} {LEVELS[d.level]:>14} {val:>26}   {'; '.join(note)}")
    total = sum(d.saving_year[1] for d in decisions)
    hype = sum(full_auto_value(d.process) for d in decisions)
    losers = [d.process.name for d in decisions if full_auto_value(d.process) < 0]
    print(f"\n  Evidence-based plan: {L(total)} a year (median).")
    print(f"  'Full autonomy everywhere': {L(hype)} a year, and it loses money on: {', '.join(losers)}.")
    print(f"  Processes where a person still approves every case: "
          f"{sum(d.level == 2 for d in decisions)} of {len(decisions)}.")
    detail(BY_KEY["nda"])
    if not a.no_report:
        from .report import write_report
        out = write_report(decisions, ROOT / "docs" / "report.html")
        print(f"\nReport: {os.path.relpath(out)}")
