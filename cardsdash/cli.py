"""python -m cardsdash"""
from __future__ import annotations

from pathlib import Path

from .dashboard import FMT, render
from .metrics import book_dpd_ex_partner, headline, morning_note, status, vintage_curves
from .portfolio import simulate

ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
    months = simulate()
    cur, prev = headline(months[-1]), headline(months[-2])
    print(f"HEAD OF CARDS: month {months[-1]['month']}, {months[-1]['open_cards']:,} open cards\n")
    for name, v in cur.items():
        st = status(name, v)
        mark = {"good": "✓ on target", "warning": "! near limit", "critical": "✕ OFF TARGET", "info": ""}[st]
        print(f"  {name:<28} {FMT[name](v):>12}   (last month {FMT[name](prev[name])})  {mark}")
    print("\nMORNING NOTE")
    for n in morning_note(months):
        print(f"  • {n}")
    vc = vintage_curves(months)
    print("\nVINTAGE: 30+ DPD by months on book")
    print("  MOB   " + "  ".join(f"{m:>5}" for m in vc["QuickPay partner"]))
    for g, c in vc.items():
        print(f"  {g:<18}" + "  ".join(f"{v:>5.1%}" for v in c.values()))
    print(f"\n  Book 30+ DPD without QuickPay: {book_dpd_ex_partner(months[-1]):.2%}  vs  with: {cur['30+ DPD (% of receivables)']:.2%}")
    render(months, morning_note(months), ROOT / "docs" / "dashboard.html")
    print("\nDashboard: docs/dashboard.html")


if __name__ == "__main__":
    main()
