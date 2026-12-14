"""Turn the findings into an incident brief.

Default: a deterministic template. With ANTHROPIC_API_KEY set and --llm, Claude
rewrites the same facts as an exec-ready brief. Claude only gets the computed
numbers, never raw transactions, and is told not to invent any.
"""
from __future__ import annotations

import json
import os
import urllib.request

MODEL = "claude-sonnet-5-5"


def facts(f: dict) -> dict:
    return {
        "baseline_date": f["dates"][0], "incident_date": f["dates"][-1],
        "success_rate_baseline_pct": round(f["base_sr"] * 100, 2),
        "success_rate_incident_pct": round(f["today_sr"] * 100, 2),
        "technical_success_rate_baseline_pct": round(f["base_tech_sr"] * 100, 2),
        "technical_success_rate_incident_pct": round(f["today_tech_sr"] * 100, 2),
        "extra_failed_transactions": f["failed_extra"],
        "extra_failed_value_inr": round(f["value_at_risk"]),
        "traffic_mix_effect_pp": round(f["mix_effect_pp"], 2),
        "root_causes": [
            {"dimension": c["segment"].dimension, "segment": c["segment"].value,
             "share_of_drop_pct": round(c["segment"].share_of_drop * 100),
             "segment_sr_baseline_pct": round(c["segment"].base_sr * 100, 1),
             "segment_sr_incident_pct": round(c["segment"].today_sr * 100, 1),
             "dominant_error": f'{c["segment"].top_code} ({c["code_desc"]})',
             "worst_hours": c["hours"]}
            for c in f["causes"]],
    }


ACTIONS = {
    "payer_bank": "Open a P1 with {seg} and NPCI; ask for core-banking health in the bad window. "
                  "Consider routing advice to users and a status banner for {seg} customers.",
    "app_version": "Halt the {seg} rollout and roll back; add a canary gate on success rate per version.",
    "txn_type": "Check merchant-side acquirer and QR flows for {seg}.",
    "os": "Check OS-specific SDK or certificate changes on {seg}.",
    "payer_app": "Escalate to the {seg} app team with the error-code breakdown.",
}


def _hours(h: list[int]) -> str:
    if not h or len(h) >= 16:
        return "across the whole day (not time-driven)"
    return f"{min(h):02d}:00-{max(h) + 1:02d}:00"


def template(f: dict) -> str:
    x = facts(f)
    drop = x["success_rate_baseline_pct"] - x["success_rate_incident_pct"]
    lines = [
        f"# Incident brief: UPI success rate, {x['incident_date']}",
        "",
        f"**Headline:** success rate fell from {x['success_rate_baseline_pct']}% to "
        f"{x['success_rate_incident_pct']}% ({drop:.1f} pp, "
        f"{drop / x['success_rate_baseline_pct'] * 100:.1f}% relative), about "
        f"{x['extra_failed_transactions']:,} extra failed payments worth ~₹{x['extra_failed_value_inr']:,}.",
        "",
        "## Root causes, ranked",
    ]
    for i, c in enumerate(f["causes"], 1):
        s = c["segment"]
        when = _hours(c["hours"])
        when = when if when.startswith("across") else f"worst {when}"
        lines.append(
            f"{i}. **{s.value}** ({s.dimension.replace('_', ' ')}): {s.share_of_drop:.0%} of the drop. "
            f"Success {s.base_sr:.1%} → {s.today_sr:.1%}, mostly {s.top_code} ({c['code_desc']}), "
            f"{when}.")
    lines += [
        "",
        "## Not a failure",
        f"- Traffic shifted toward merchant payments (festival sale). That mix change alone moved "
        f"the success rate by {x['traffic_mix_effect_pp']:+.2f} pp, because small merchant payments fail "
        f"more often on low balances. Nothing is broken there.",
        f"- Customer-side declines (wrong PIN, no funds) are excluded from the technical success rate, "
        f"which moved {x['technical_success_rate_baseline_pct']}% → {x['technical_success_rate_incident_pct']}%.",
        "",
        "## Actions",
    ]
    for c in f["causes"]:
        s = c["segment"]
        lines.append("- " + ACTIONS[s.dimension].format(seg=s.value))
    lines.append("- Add an alert: success rate per bank and per app version, 15-minute window, "
                 "page at a 5 pp drop vs. the same hour last week.")
    return "\n".join(lines) + "\n"


def llm(f: dict) -> str:
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        raise RuntimeError("ANTHROPIC_API_KEY is not set")
    prompt = (
        "You are a payments incident manager. Write a concise incident brief in Markdown for the "
        "head of payments: headline, impact, ranked root causes with evidence, what is NOT a failure, "
        "and next actions with owners. Use ONLY the numbers in the JSON below; do not invent any.\n\n"
        + json.dumps(facts(f), indent=2))
    req = urllib.request.Request(
        "https://api.anthropic.com/v1/messages",
        data=json.dumps({"model": MODEL, "max_tokens": 1200,
                         "messages": [{"role": "user", "content": prompt}]}).encode(),
        headers={"x-api-key": key, "anthropic-version": "2023-06-01",
                 "content-type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        body = json.load(resp)
    return "".join(b.get("text", "") for b in body["content"])
