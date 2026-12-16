"""A/B readout + redemption leakage diagnosis + what-if fixes."""
from __future__ import annotations

from .simulate import Visit, simulate
from .stats import sample_size, two_prop

FUNNEL = [("delivered", "Push delivered"), ("opened", "Push opened"),
          ("entered_store", "Walked into store"), ("redeemed", "Redeemed")]


def readout(visits: list[Visit]) -> dict:
    c = [v for v in visits if v.group == "control"]
    t = [v for v in visits if v.group == "treatment"]
    ret = two_prop(sum(v.returned_14d for v in c), len(c), sum(v.returned_14d for v in t), len(t))
    funnel = []
    prev = len(t)
    for attr, label in FUNNEL:
        n = sum(getattr(v, attr) for v in t)
        funnel.append({"step": label, "n": n, "of_prev": n / prev if prev else 0, "of_sent": n / len(t)})
        prev = n
    return {"n_control": len(c), "n_treatment": len(t), "return": ret, "funnel": funnel,
            "redemption_rate": sum(v.redeemed for v in t) / len(t),
            "needed_per_group": sample_size(ret["control"], 0.10)}


def leakage(visits: list[Visit]) -> list[dict]:
    """Where opened offers die: compare redemption among drivers who opened the push."""
    opened = [v for v in visits if v.group == "treatment" and v.opened]
    base = sum(v.redeemed for v in opened) / len(opened)
    cuts = [
        ("Store closed when offer sent", lambda v: not v.store_open),
        ("DC fast charge (short session)", lambda v: v.charger == "DC"),
        ("Store > 200 m from charger", lambda v: v.walk_m > 200),
    ]
    out = []
    for label, f in cuts:
        seg = [v for v in opened if f(v)]
        rest = [v for v in opened if not f(v)]
        if not seg:
            continue
        r_seg = sum(v.redeemed for v in seg) / len(seg)
        r_rest = sum(v.redeemed for v in rest) / len(rest)
        out.append({"segment": label, "share_of_opens": len(seg) / len(opened),
                    "redeem_seg": r_seg, "redeem_rest": r_rest, "overall": base})
    return out


def what_if(n: int = 12_000, seed: int = 22) -> list[dict]:
    """Re-run the experiment with each fix applied, holding the random seed fixed."""
    base = readout(simulate(n, seed))
    scenarios = [("Today: push on arrival, all hours, all sites", None)]
    scenarios += [("Fix 1: send push 10 min into the session", "timing"),
                  ("Fix 2: + suppress offers when the store is closed", "hours"),
                  ("Fix 3: + DC sites get a 'grab & go' order-ahead offer", "dc")]
    rows = []
    for label, fix in scenarios:
        vs = simulate(n, seed, push_timing="mid_session" if fix else "on_arrival")
        if fix in ("hours", "dc"):
            for v in vs:   # suppressed offers are not sent at all
                if v.group == "treatment" and not v.store_open:
                    v.delivered = v.opened = v.entered_store = v.redeemed = False
        if fix == "dc":
            import random
            rng = random.Random(seed)
            for v in vs:   # order-ahead: no walk-and-browse needed
                if v.group == "treatment" and v.charger == "DC" and v.opened and v.store_open and not v.redeemed:
                    v.redeemed = rng.random() < 0.30
        r = readout(vs)
        sent = sum(v.delivered for v in vs if v.group == "treatment")
        rows.append({"scenario": label, "redemption_rate": r["redemption_rate"],
                     "redeem_per_100_sent": 100 * sum(v.redeemed for v in vs if v.group == "treatment") / max(sent, 1),
                     "pushes_sent": sent})
    rows[0]["baseline"] = base["redemption_rate"]
    return rows
