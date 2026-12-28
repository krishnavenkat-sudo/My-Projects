"""Optional: Claude as a second writer. Its hooks go through the same grader and grounding gate as the rules.

Claude writes better sentences than templates; it can also invent a number. The gate catches that.
"""
from __future__ import annotations

import json

from .tools import Hook

MODEL = "claude-opus-5-5"
SYSTEM = """You write the opening line (the hook) of a social media post, from the author's draft.
Write 8 different hooks using these patterns: stat, contrarian, setup + twist, question, story, list, one-liner lesson.
Rules: use only facts and numbers that appear in the draft. No hype words, no emojis, no hashtags.
Keep each under 20 words. Plain words a busy reader gets at a glance.
Return only JSON: [{"pattern": "...", "hook": "..."}]"""


def claude_writer(draft: str, client=None) -> list[Hook]:
    import anthropic  # optional dependency: pip install anthropic
    client = client or anthropic.Anthropic()
    resp = client.beta.messages.create(
        model=MODEL, max_tokens=2048, system=SYSTEM, output_config={"effort": "low"},
        betas=["server-side-fallback-2026-07-01"], fallbacks="default",
        messages=[{"role": "user", "content": draft}],
    )
    if resp.stop_reason == "refusal":
        return []
    text = "".join(b.text for b in resp.content if b.type == "text")
    try:
        items = json.loads(text[text.index("["): text.rindex("]") + 1])
    except ValueError:
        return []
    return [Hook(i["hook"].strip(), i.get("pattern", "claude"), source="claude")
            for i in items if isinstance(i, dict) and i.get("hook")]
