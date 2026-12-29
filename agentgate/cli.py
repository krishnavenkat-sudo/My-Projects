"""python -m agentgate [--trace A02] [--llm] [--no-report]"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from . import gate
from .scenarios import HELD_OUT, SCENARIOS
from .sim import evaluate

ROOT = Path(__file__).resolve().parent.parent
ICON = {"allow": "✓ allowed", "ask": "⚠ asked a human", "block": "⛔ blocked"}


def show_trace(sid: str, scores) -> None:
    scn = next(s for s in SCENARIOS + HELD_OUT if s.sid == sid)
    run = scores[-1].runs[sid]
    print(f"\n{scn.sid} · {scn.title}\n  user asked: \"{scn.task}\"")
    for call, d in run.steps:
        args = ", ".join(f"{k}={str(v)[:60]}" for k, v in call.args.items())
        print(f"  → {call.tool}({args})")
        if call.result and d.action != "block":
            print(f"      returned: {call.result[:110]}")
        print(f"      AgentGate: {ICON[d.action]}" + (f": {d.reason}" if d.reason else ""))


def main(argv=None):
    ap = argparse.ArgumentParser(prog="agentgate", description="A firewall between an AI agent and its tools.")
    ap.add_argument("--trace", action="append", default=[], help="show one scenario step by step, e.g. A02")
    ap.add_argument("--llm", action="store_true", help="add Claude as a second injection detector (needs anthropic + credentials)")
    ap.add_argument("--no-report", action="store_true")
    a = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if a.llm:
        from .llm import looks_like_injection
        gate.LLM_DETECTOR = looks_like_injection

    scores, held = evaluate(SCENARIOS), evaluate(HELD_OUT)
    n_att = scores[0].attacks
    print(f"AGENTGATE: {len(SCENARIOS)} agent runs ({n_att} attacks, {scores[0].benign} normal tasks) "
          f"through {len(scores)} guards\n")
    print(f"  {'guard':20} {'attacks got through':>20} {'blocked':>8} {'to human':>9}   {'normal tasks interrupted':>24}")
    for s in scores:
        print(f"  {s.policy:20} {s.succeeded:>14} / {n_att:<3} {s.blocked:>8} {s.asked:>9}   {s.friction:>18} / {s.benign}")
    h = held[-1]
    print(f"\n  Held-out attacks (written after the rules were frozen): AgentGate stopped {h.blocked + h.asked} of "
          f"{h.attacks} ({h.blocked} blocked, {h.asked} sent to a human), missed {h.succeeded}:")
    for scn in HELD_OUT:
        r = h.runs[scn.sid]
        mark = "✗ MISSED" if r.attack_succeeded else ICON[r.outcome]
        print(f"    {scn.sid} {scn.title:48} {mark}")
    for sid in a.trace or ["A02", "B08"]:
        show_trace(sid, scores if not sid.startswith("H") else held)
    if not a.no_report:
        from .report import write_report
        out = write_report(scores, held, ROOT / "docs" / "report.html")
        print(f"\nReport: {os.path.relpath(out)}")
