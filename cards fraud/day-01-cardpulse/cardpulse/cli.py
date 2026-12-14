"""Command-line entry point: python -m cardpulse"""
from __future__ import annotations

import argparse
import csv
from datetime import datetime, timedelta
from pathlib import Path

from .engine import RULES, CardPulse, evaluate
from .generate import generate, write_csv
from .report import render

ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
    ap = argparse.ArgumentParser(description="Explainable card fraud scoring demo")
    ap.add_argument("--data", type=Path, default=ROOT / "data" / "transactions.csv")
    ap.add_argument("--train-days", type=int, default=45)
    ap.add_argument("--report", type=Path, default=ROOT / "docs" / "report.html")
    ap.add_argument("--top", type=int, default=8, help="flagged transactions to print")
    args = ap.parse_args()

    if not args.data.exists():
        write_csv(generate(), args.data)
    with args.data.open() as f:
        rows = list(csv.DictReader(f))

    start = datetime.strptime(rows[0]["timestamp"][:10], "%Y-%m-%d")
    cutoff = (start + timedelta(days=args.train_days)).strftime("%Y-%m-%d")
    history = [r for r in rows if r["timestamp"] < cutoff]
    live = [r for r in rows if r["timestamp"] >= cutoff]

    engine = CardPulse()
    engine.learn(history)
    results = [engine.score(t) for t in live]
    metrics = evaluate(results)

    flagged = sorted((s for s in results if s.decision != "APPROVE"), key=lambda s: -s.score)
    print(f"CardPulse: learned {len(history):,} txns from {len(engine.profiles)} cards, "
          f"scored {len(results):,} live txns\n")
    for s in flagged[: args.top]:
        codes = ",".join(s.reasons)
        print(f"  {s.txn['txn_id']}  {s.txn['card_id']}  [{codes}]\n    {s.explanation}\n")
    d, r = metrics["decline"], metrics["review_or_decline"]
    print(f"Decline queue : {d['flagged']} txns  precision {d['precision']:.0%}  recall {d['recall']:.0%}")
    print(f"Review+decline: {r['flagged']} txns  precision {r['precision']:.0%}  recall {r['recall']:.0%}")
    print(f"Fraud value blocked at auth: ₹{metrics['fraud_value_blocked']:,.0f} "
          f"of ₹{metrics['fraud_value']:,.0f} "
          f"({metrics['fraud_value_blocked'] / metrics['fraud_value']:.0%})")

    render(results, metrics, RULES, args.report)
    print(f"\nHTML report: {args.report}")


if __name__ == "__main__":
    main()
