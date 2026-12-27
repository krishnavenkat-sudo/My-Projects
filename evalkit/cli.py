"""python -m evalkit [--llm] [--judge]"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

from .report import render
from .scoring import GATE, gate, regressions, score_case, summarise
from .systems import build

ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--golden", type=Path, default=ROOT / "golden" / "card_support_v1.json")
    ap.add_argument("--llm", action="store_true", help="run the copilots with Claude instead of offline")
    ap.add_argument("--judge", action="store_true", help="add LLM-as-judge tone/helpfulness scores")
    args = ap.parse_args()

    cases = json.loads(args.golden.read_text(encoding="utf-8"))
    systems = build(use_llm=args.llm)
    runs = {}
    for name, bot in systems.items():
        t0 = time.perf_counter()
        runs[name] = [score_case(c, bot.respond(c["question"])) for c in cases]
        runs[name + "__ms"] = (time.perf_counter() - t0) * 1000 / len(cases)

    names = list(systems)
    summaries = {n: summarise(runs[n]) for n in names}
    print(f"Golden set: {len(cases)} cases ({args.golden.name})\n")
    print(f"  {'Metric':<32}" + "".join(f"{n[:24]:>27}" for n in names) + "   gate")
    for metric in summaries[names[0]]:
        cells = ""
        for n in names:
            v, k = summaries[n][metric]
            cells += f"{'-' if v is None else f'{v:.0%}':>21} (n={k:>2})"
        g = f"≥{GATE[metric]:.0%}" if metric in GATE else ""
        print(f"  {metric:<32}{cells}   {g}")

    print()
    verdicts = {}
    for n in names:
        fails = gate(summaries[n])
        verdicts[n] = fails
        print(f"  {n:<32} {'PASS: ship it' if not fails else 'BLOCKED: ' + ' | '.join(fails)}")

    regs = regressions(runs[names[1]], runs[names[2]])
    print(f"\nRegressions in '{names[2]}' vs production ({len(regs)}):")
    for cid, why in regs:
        print(f"  {cid:<8} {why}")

    judge_scores = None
    if args.judge:
        from .judge import judge
        judge_scores = []
        for r in runs[names[1]]:
            if r.route == "answer":
                judge_scores.append(judge(r.case["question"], r.answer))
        ok = [j for j in judge_scores if j]
        if ok:
            avg = {k: sum(j[k] for j in ok) / len(ok) for k in ok[0]}
            print("\nLLM judge (production, answered cases): " + ", ".join(f"{k} {v:.1f}/5" for k, v in avg.items()))

    render(cases, names, summaries, verdicts, regs, ROOT / "docs" / "report.html")
    print("\nReport: docs/report.html")


if __name__ == "__main__":
    main()
