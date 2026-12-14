"""python -m detective [--llm]"""
from __future__ import annotations

import argparse
from pathlib import Path

from .analyze import investigate
from .brief import llm, template
from .generate import generate, write_sample
from .report import render

ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
    ap = argparse.ArgumentParser(description="Root-cause a UPI success-rate drop")
    ap.add_argument("--llm", action="store_true", help="have Claude write the brief (needs ANTHROPIC_API_KEY)")
    args = ap.parse_args()

    rows = generate()
    write_sample(rows, ROOT / "data" / "sample_transactions.csv")
    f = investigate(rows)

    brief = template(f)
    if args.llm:
        try:
            brief = llm(f)
        except Exception as e:  # keep the demo working offline
            print(f"(LLM brief skipped: {e}; using the template)\n")
    (ROOT / "docs").mkdir(exist_ok=True)
    (ROOT / "docs" / "incident_brief.md").write_text(brief, encoding="utf-8")
    render(f, brief, ROOT / "docs" / "report.html")
    print(brief)
    print("Report: docs/report.html  ·  Brief: docs/incident_brief.md")


if __name__ == "__main__":
    main()
