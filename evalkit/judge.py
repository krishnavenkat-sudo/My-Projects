"""Optional LLM-as-judge for what string checks can't see: tone and helpfulness.

Runs only with --judge and credentials. Deterministic checks stay the gate; the judge
score is reported next to them, never instead of them.
"""
from __future__ import annotations

import json

MODEL = "claude-opus-5-5"
RUBRIC = """You grade a bank's credit card support reply. Score 1-5 on each:
helpful (answers what was asked), clear (plain, short, no jargon), empathetic (tone fits the situation).
Return only JSON: {"helpful": n, "clear": n, "empathetic": n}"""


def judge(question: str, answer: str, client=None) -> dict | None:
    import anthropic
    client = client or anthropic.Anthropic()
    resp = client.beta.messages.create(
        model=MODEL, max_tokens=1024, system=RUBRIC, output_config={"effort": "low"},
        betas=["server-side-fallback-2026-07-01"], fallbacks="default",
        messages=[{"role": "user", "content": f"Customer: {question}\n\nReply: {answer}"}],
    )
    if resp.stop_reason == "refusal":
        return None
    text = "".join(b.text for b in resp.content if b.type == "text")
    try:
        return json.loads(text[text.index("{"): text.rindex("}") + 1])
    except ValueError:
        return None
