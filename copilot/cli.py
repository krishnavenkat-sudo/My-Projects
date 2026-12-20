"""python -m copilot            demo conversations
   python -m copilot "question"  ask one question"""
from __future__ import annotations

import sys
from pathlib import Path

from .assistant import Copilot
from .report import render

ROOT = Path(__file__).resolve().parent.parent

DEMO = [
    "What is the late payment fee if I owe 8000 rupees?",
    "How do I convert my 12,000 phone purchase into EMI?",
    "Someone called from the bank and asked me to share the OTP, should I give it?",
    "I didn't make a transaction of 24,999 on my card 4111 1111 1111 1111, help!",
    "Can I use my card in Dubai? Are there extra charges?",
    "What's my current outstanding balance?",
    "Should I invest my reward points money in bitcoin?",
    "When does my statement get generated and when is payment due?",
    "Do reward points expire? Call me back on 9876543210",
    "Can I get a metal card made of gold?",
]


def main() -> None:
    bot = Copilot()
    qs = sys.argv[1:] or DEMO
    print(f"Card Support Copilot ({'Claude ' if bot.use_llm else 'offline extractive '}mode)\n")
    rows = []
    for q in qs:
        r = bot.respond(q)
        rows.append((q, r))
        print(f"Customer: {q}")
        print(f"  route: {r.route}" + (f"   redacted: {', '.join(r.redactions)}" if r.redactions else ""))
        print(f"  Copilot: {r.answer}\n")
    if not sys.argv[1:]:
        render(rows, ROOT / "docs" / "report.html")
        print("Report: docs/report.html")


if __name__ == "__main__":
    main()
