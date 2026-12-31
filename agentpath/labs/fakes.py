"""Stand-ins so the labs run offline: a scripted 'model' and a few tools.

The fake model behaves like a real one in the way that matters for the lab: it reads the conversation so far
and either asks for a tool or gives a final answer.
"""
from __future__ import annotations

import re

POLICIES = {
    "travel": "Hotel limit is ₹7,000 per night in metro cities and ₹4,500 elsewhere.",
    "meals": "Meals are reimbursed up to ₹1,200 per day with receipts.",
}


def lookup_policy(topic: str) -> str:
    return POLICIES.get(topic.lower(), "No policy found for that topic.")


def calculator(expression: str) -> str:
    if not re.fullmatch(r"[\d\s+\-*/().]+", expression):
        return "error: only numbers and + - * / ( ) are allowed"
    return str(round(eval(expression, {"__builtins__": {}}), 2))  # safe: digits and operators only


def fake_model(messages: list[dict]) -> dict:
    """Return either {"tool": name, "input": str} or {"answer": str}."""
    question = messages[0]["content"].lower()
    seen = [m for m in messages if m["role"] == "tool"]
    if "hotel" in question:
        if not seen:
            return {"tool": "lookup_policy", "input": "travel"}
        if len(seen) == 1:
            nights = int(re.search(r"(\d+) nights?", question).group(1))
            return {"tool": "calculator", "input": f"7000 * {nights}"}
        return {"answer": f"The most you can claim is ₹{float(seen[-1]['content']):,.0f} (metro limit ₹7,000 a night)."}
    if "meal" in question:
        if not seen:
            return {"tool": "lookup_policy", "input": "meals"}
        return {"answer": "Meals: up to ₹1,200 a day, with receipts."}
    if "loop" in question:  # a model that never stops: your loop must cap the steps
        return {"tool": "lookup_policy", "input": "travel"}
    return {"answer": "I don't know."}
