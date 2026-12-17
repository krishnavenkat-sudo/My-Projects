"""python -m tapflow"""
from __future__ import annotations

from pathlib import Path

from .flow import money_split, run_scenarios
from .report import render

ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
    results = run_scenarios()
    first = results[0]
    print(f"WHAT HAPPENS WHEN YOU TAP: {first.title}, ₹{first.amount / 100:,.0f}\n")
    t = 0
    for h in first.hops:
        t += h.ms
        print(f"  {t:>4} ms  {h.frm:>8} → {h.to:<8} {h.what}")
    print(f"\n  Result: {first.code} {first.text} in {first.total_ms} ms\n")
    print("  The ISO 8583 authorisation request the acquirer sent:")
    for k, v in first.iso.items():
        print(f"    {k:<20} {v}")
    print("\n  Issuer checks:")
    for name, ok in first.checks:
        print(f"    {'✓' if ok else '✗'} {name}")
    print(f"\n  Next day, settlement of ₹{first.amount / 100:,.2f}:")
    for who, amt in money_split(first.amount):
        print(f"    {who:<22} ₹{amt / 100:>8,.2f}")
    print("\nSIX SCENARIOS")
    for r in results:
        print(f"  {r.title:<42} {r.code:>3}  {r.text}  ({r.total_ms} ms)")
    render(results, money_split(first.amount), ROOT / "docs" / "report.html")
    print("\nReport: docs/report.html")


if __name__ == "__main__":
    main()
