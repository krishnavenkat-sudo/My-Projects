"""python -m itbet [--hurdle 0.06] [--data data/firm.json] [--no-html]"""
from __future__ import annotations

import argparse
from dataclasses import replace
from pathlib import Path

from .model import MODELS, break_even_adoption, cagr, load, no_ai_headcount, run, sensitivity

ROOT = Path(__file__).resolve().parent.parent


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description="The Indian IT bet: an IT-services P&L under agent adoption")
    ap.add_argument("--data", type=Path, default=ROOT / "data" / "firm.json")
    ap.add_argument("--hurdle", type=float, help="revenue growth the share price needs, e.g. 0.06")
    ap.add_argument("--html", type=Path, default=ROOT / "docs" / "report.html")
    ap.add_argument("--no-html", action="store_true")
    args = ap.parse_args(argv)

    firm = load(args.data)
    if args.hurdle is not None:
        firm = replace(firm, priced_in_growth=args.hurdle)
    n = firm.horizon_year - firm.base_year
    y0, y1 = firm.base_year, firm.horizon_year
    gap_base = no_ai_headcount(firm, n)

    base = run(firm, firm.scenarios[0], "tm")[0]
    print(f"Synthetic IT-services firm, FY{y0}: ${base.revenue / 1000:.1f}B revenue, "
          f"{base.headcount / 1000:,.0f}k people, {base.margin:.0%} operating margin")
    print(f"Agents could do {firm.weighted_exposure:.0%} of today's hours at full adoption. "
          f"Pre-AI demand growth {firm.pre_ai_volume_growth:.0%}/yr. Priced-in growth {firm.priced_in_growth:.0%}/yr.\n")

    print(f"  {'Scenario':<22}{'Pricing model':<28}{'FY' + str(y1) + ' rev':>11}{'CAGR':>7}{'Margin':>8}"
          f"{'People':>9}{'Never hired':>13}")
    results = {}
    for scen in firm.scenarios:
        for key, label in MODELS.items():
            path = run(firm, scen, key)
            results[(scen.key, key)] = path
            end = path[-1]
            ok = "✓" if cagr(path) >= firm.priced_in_growth else "✗"
            print(f"  {scen.name:<22}{label:<28}{'$' + format(end.revenue / 1000, '.1f') + 'B':>11}"
                  f"{cagr(path):>6.1%}{ok}{end.margin:>7.0%}{end.headcount / 1000:>8.0f}k"
                  f"{(gap_base - end.headcount) / 1000:>12.0f}k")
        auto = results[(scen.key, "tm")][-1].work_automated
        print(f"  {'':<22}(agents do {auto:.0%} of the work by FY{y1})\n")

    print(f"The bet you're making at {firm.priced_in_growth:.0%} priced-in growth")
    for key, label in MODELS.items():
        be = break_even_adoption(firm, key)
        if be is None:
            print(f"  {label:<28} misses the hurdle even if AI does nothing")
        elif be >= 1:
            print(f"  {label:<28} clears the hurdle at any adoption")
        else:
            share = be * firm.weighted_exposure
            print(f"  {label:<28} works only if agents do less than {share:.0%} of today's work by FY{y1}")

    scen = firm.scenario("messy")
    print(f"\nWhat moves FY{y1} operating profit most ({scen.name}, outcome + verifier pivot)")
    for label, lo, hi, mid in sensitivity(firm, scen):
        print(f"  {label:<62} ${lo / 1000:>5.1f}B to ${hi / 1000:>5.1f}B  (base ${mid / 1000:.1f}B)")

    if not args.no_html:
        from .report import render
        render(firm, results, args.html)
        print(f"\nReport: {args.html.relative_to(ROOT) if args.html.is_relative_to(ROOT) else args.html}")
