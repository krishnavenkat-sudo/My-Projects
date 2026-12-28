"""python -m hookforge [draft.md ...] [--platform linkedin|x|reel] [--llm] [--no-report]"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from .agent import run
from .grade import PLATFORMS
from .tools import Hook

ROOT = Path(__file__).resolve().parent.parent
SAMPLES = ROOT / "samples"


def overeager(name: str):
    """Offline stand-in for an LLM writer that sometimes makes things up, so the gate has something to catch."""
    data = json.loads((SAMPLES / "overeager-writer.json").read_text(encoding="utf-8"))
    items = data.get(name, [])
    return lambda draft: [Hook(i["hook"], i["pattern"], source="simulated LLM") for i in items]


def main(argv=None):
    ap = argparse.ArgumentParser(prog="hookforge", description="Write the first line of a post, without making things up.")
    ap.add_argument("drafts", nargs="*", help="markdown/text drafts (default: the bundled samples)")
    ap.add_argument("--platform", choices=list(PLATFORMS), help="show one platform only")
    ap.add_argument("--llm", action="store_true", help="add Claude as a second writer (needs the anthropic package and credentials)")
    ap.add_argument("--no-report", action="store_true")
    a = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    paths = [Path(p) for p in a.drafts] or sorted(SAMPLES.glob("*.md"))
    results = []
    for path in paths:
        draft = path.read_text(encoding="utf-8")
        if a.llm:
            from .llm import claude_writer
            writer = claude_writer
        else:
            writer = overeager(path.name) if path.parent == SAMPLES else None
        r = run(draft, writer=writer)
        results.append((path.name, r))
        og = r.grades[(r.facts.opener, "linkedin")]
        print(f"\n━━ {path.name}")
        print(f"  Your opener ({og.total:.0f}/100): {r.facts.opener}")
        if og.problems:
            print(f"    problems: {'; '.join(og.problems)}")
        for p in ([a.platform] if a.platform else PLATFORMS):
            print(f"  {p.upper()}")
            for i, h in enumerate(r.picks[p], 1):
                g = r.g(h, p)
                tag = f"{h.pattern}" + (f", fixed by {h.tool}" if h.tool else "") + (f", by {h.source}" if h.source != "rules" else "")
                print(f"    {i}. ({g.total:.0f}) {h.text}   [{tag}]")
        if r.rejected:
            print("  Refused by the fact gate:")
            for h, g in r.rejected:
                print(f"    ✗ {h.text}\n      {g.problems[0]}")
        print(f"  Agent: {len(r.hooks)} hooks written, {r.rounds} fix round(s). Trace: {len(r.trace)} steps")
    if not a.no_report:
        from .report import write_report
        out = write_report(results, ROOT / "docs" / "report.html")
        print(f"\nReport: {os.path.relpath(out)}")
