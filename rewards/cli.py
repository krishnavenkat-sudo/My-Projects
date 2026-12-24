"""python -m rewards"""
from __future__ import annotations

from pathlib import Path

from .model import PROGRAMS, run
from .northstar import evaluate
from .report import render

ROOT = Path(__file__).resolve().parent.parent


def cr(x: float) -> str:
    return f"₹{x / 1e7:,.2f} Cr"


def main() -> None:
    outs = [run(p) for p in PROGRAMS]
    base = outs[0]
    print("REWARDS PROGRAM DESIGNS: 10,000 synthetic cardholders, one year\n")
    print(f"  {'Program':<44}{'Reward %':>9}{'Spend':>12}{'Rewards cost':>14}{'Profit':>11}{'vs today':>11}{'2-yr value':>12}")
    for p, o in zip(PROGRAMS, outs):
        v2 = o.profit + o.year2_value
        print(f"  {p.name:<44}{p.effective_rate():>8.2%}{cr(o.spend):>13}{cr(o.rewards_cost):>13}{cr(o.profit):>12}"
              f"{(o.profit - base.profit) / base.profit:>+10.1%}{cr(v2):>13}")
    print("\n  What each design teaches")
    b, c, d = outs[1], outs[2], outs[3]
    print(f"   B: spend +{b.spend / base.spend - 1:.0%}, but rewards cost x{b.rewards_cost / base.rewards_cost:.1f}: "
          f"a growth headline that loses money.")
    print(f"   C: spend +{c.spend / base.spend - 1:.0%} at lower cost than B, because rewards are aimed at spend "
          f"customers can move onto the card. Best profit.")
    print(f"   D: spend +{d.spend / base.spend - 1:.1%} only. Most bonuses go to people who'd cross ₹2.5L anyway (dead-weight cost).")

    print("\n  By segment, design C vs today (profit)")
    for seg in c.by_segment:
        delta = c.by_segment[seg]["profit"] - base.by_segment[seg]["profit"]
        print(f"   {seg:<16} {delta / 1e5:+8.1f} L")

    print("\nNORTH STAR TEST: which metric moves with 2-year value across 40 random program designs?")
    ns = evaluate()
    for name, r in ns:
        print(f"   {name:<36} correlation {r:+.2f}")
    print("\n  -> North star: net margin per engaged member. Engaged members is an input metric, not the goal:")
    print("     on its own it rises with any richer program, including ones that lose money.")
    render(PROGRAMS, outs, ns, ROOT / "docs" / "report.html")
    print("\nReport: docs/report.html")


if __name__ == "__main__":
    main()
