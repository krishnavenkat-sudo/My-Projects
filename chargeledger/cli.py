"""python -m chargeledger"""
from __future__ import annotations

from pathlib import Path

from .report import render
from .simulate import run

ROOT = Path(__file__).resolve().parent.parent


def inr(paise: int) -> str:
    return f"₹{paise / 100:,.0f}"


def main() -> None:
    naive, safe = run("naive"), run("safe")
    print(f"One day at a charging network: {naive['sessions']:,} sessions, {inr(naive['billed_value'])} to collect.")
    print("Same drivers, same cards, same flaky gateway. Two ways to charge them:\n")
    rows = [
        ("Gateway calls", lambda r: f"{r['gateway_calls']:,}"),
        ("Sessions matched in reconciliation", lambda r: f"{r['recon']['matched']:,}"),
        ("Drivers charged twice (or more)", lambda r: f"{len(r['recon']['double_charged']):,}"),
        ("Refunds owed for double charges", lambda r: inr(r['recon']['refunds_due'])),
        ("Charged, but our system says failed", lambda r: f"{len(r['recon']['charged_but_we_think_failed']):,}"),
        ("Unpaid sessions (revenue leakage)", lambda r: f"{len(r['recon']['unpaid']):,}  ({inr(r['recon']['unpaid_value'])})"),
        ("Same-day retries on declined cards", lambda r: f"{r['declined_retries']:,}"),
        ("Recovered by next-day dunning", lambda r: f"{r['recovered_by_dunning']:,}"),
    ]
    print(f"  {'':<38}{'Naive retry':>18}{'Idempotent retry':>22}")
    for label, f in rows:
        print(f"  {label:<38}{f(naive):>18}{f(safe):>22}")
    print("\nNaive: every timeout-after-commit becomes a double charge, and soft declines get hammered.")
    print("Idempotent: zero double charges, declines handled by policy, uncertain outcomes looked up, not guessed.")
    render(naive, safe, ROOT / "docs" / "report.html")
    print("\nReport: docs/report.html")


if __name__ == "__main__":
    main()
