"""python -m offerlab"""
from __future__ import annotations

from pathlib import Path

from .analyze import leakage, readout, what_if
from .report import render
from .simulate import simulate

ROOT = Path(__file__).resolve().parent.parent


def main() -> None:
    visits = simulate()
    r, leaks, fixes = readout(visits), leakage(visits), what_if()
    ret = r["return"]
    lo, hi = ret["ci95"]
    print("A/B TEST: did geofenced offers bring drivers back to charge?")
    print(f"  control {ret['control']:.1%}  vs  treatment {ret['treatment']:.1%}  "
          f"-> +{ret['rel_lift']:.0%} relative (95% CI +{lo * 100:.1f} to +{hi * 100:.1f} pp, p={ret['p_value']:.1e})")
    print(f"  sample needed for a 10% lift: {r['needed_per_group']:,}/group; we have "
          f"{min(r['n_control'], r['n_treatment']):,}  -> adequately powered\n")
    print("OFFER FUNNEL (treatment)")
    for s in r["funnel"]:
        print(f"  {s['step']:<20} {s['n']:>6,}   {s['of_prev']:>4.0%} of previous step")
    print(f"  => only {r['redemption_rate']:.1%} of drivers redeem: the store partners are right\n")
    print("WHERE OPENED OFFERS DIE")
    for x in leaks:
        print(f"  {x['segment']:<34} {x['share_of_opens']:>4.0%} of opens   redeem {x['redeem_seg']:>4.0%}"
              f"  vs {x['redeem_rest']:.0%} elsewhere")
    print("\nWHAT-IF (same drivers, fixes applied cumulatively)")
    for f in fixes:
        print(f"  {f['scenario']:<54} redemption {f['redemption_rate']:>5.1%}   "
              f"{f['redeem_per_100_sent']:>4.1f} per 100 pushes")
    render(r, leaks, fixes, ROOT / "docs" / "report.html")
    print("\nReport: docs/report.html")


if __name__ == "__main__":
    main()
