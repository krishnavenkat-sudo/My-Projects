"""Score a hook for one platform, and refuse any hook that says something the draft doesn't.

Every criterion is a plain, testable rule, so a creator can see *why* a hook won.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from .extract import NUMBER

# platform → ideal word range for the first line (what shows before "see more" / in the first 3 seconds)
PLATFORMS = {
    "linkedin": (8, 20),   # first ~2 lines show before "…see more"
    "x": (6, 16),
    "reel": (5, 11),       # spoken in the first 3 seconds of a video
}
WEIGHTS = {"specific": 25, "curiosity": 25, "length": 20, "clarity": 15, "fresh": 15}

CLICHES = ["excited to share", "thrilled", "game changer", "game-changer", "in today's", "fast-paced",
           "let's dive", "dive into", "deep dive", "unlock", "revolutioni", "leverage", "synergy", "delve",
           "hot take", "you won't believe", "mind-blowing", "secret sauce", "journey", "humbled",
           "hi everyone", "hello everyone", "i am happy to announce", "announce"]
JARGON = ["concentration-weighted", "decomposition", "groundedness", "pii", "idempotent", "taint", "union-find",
          "iso 8583", "arqc", "stip", "vintage", "golden test cases"]
HYPE = ["never", "always", "everyone knows", "guaranteed", "#1", "best ever", "100x", "10x", "nobody", "secret",
        "biggest", "in history", "one trick", "ever", "worst", "insane", "shocking"]
OPEN_LOOP = [(r"\?", .75), (r"^(why|how|what)\b", .7), (r"\bhere's\b", .7), (r":\s*$", .55),
             (r"\b(but|not|instead|wasn't|isn't|didn't|until|only|almost|real cause|changed)\b", .8)]
TEMPLATE_WORDS = {"here's", "what", "why", "how", "the", "most", "lessons", "first", "three", "two", "it", "its",
                  "this", "that", "my", "mine", "a", "an", "i", "i'm", "so", "one", "and", "then", "but", "is", "if",
                  "you", "your", "we", "our", "they", "he", "she", "in", "on", "at", "after", "before", "by", "for",
                  "from", "with", "when", "every", "no", "not", "do", "did", "does", "can", "stop", "imagine", "most",
                  "everyone", "nobody", "some", "all", "four", "five"}


@dataclass
class Grade:
    total: float
    parts: dict
    grounded: bool
    problems: list[str]

    def weakest_first(self) -> list[str]:
        """Criteria in the order to fix them: clichés always first, then by points lost."""
        order = sorted(self.parts, key=lambda k: self.parts[k] * WEIGHTS[k] - WEIGHTS[k])
        if self.parts["fresh"] < 1:
            order.remove("fresh")
            order.insert(0, "fresh")
        return [k for k in order if self.parts[k] < 1]


def _num(s: str) -> str:
    return s.replace(",", "").replace("₹", "").rstrip("%")


def grounding(hook: str, draft: str) -> list[str]:
    """Things the hook claims that the draft never said. Any of these and the hook is rejected."""
    low, problems = draft.lower(), []
    draft_nums = {_num(n) for n in NUMBER.findall(draft)}
    for n in NUMBER.findall(hook):
        if _num(n) not in draft_nums:
            problems.append(f"number {n} is not in the draft")
    for w in HYPE:
        if re.search(rf"(?<!\w){re.escape(w)}(?!\w)", hook.lower()) and w not in low:
            problems.append(f'"{w}" is a claim the draft does not make')
    for w in re.findall(r"[A-Za-z][\w'-]*", hook):
        if w[0].isupper() and w.lower() not in TEMPLATE_WORDS and w.lower() not in low:
            problems.append(f'name "{w}" is not in the draft')
    return problems


def grade(hook: str, draft: str, platform: str = "linkedin") -> Grade:
    low = hook.lower()
    words = hook.split()
    n = len(words)
    has_num = bool(NUMBER.search(hook))
    named = any(w[0].isupper() for w in words[1:] if w[0].isalpha() and w.lower() not in TEMPLATE_WORDS)
    specific = 1.0 if has_num and named else .8 if has_num else .45 if named else .15

    hits = [score for pat, score in OPEN_LOOP if re.search(pat, low)]
    curiosity = min(1.0, max(hits, default=.25) + (.15 if len(hits) >= 2 else 0))
    if n > 28:
        curiosity *= .6  # says everything at once: nothing left to click for

    lo, hi = PLATFORMS[platform]
    length = 1.0 if lo <= n <= hi else max(0.0, 1 - .12 * (lo - n if n < lo else n - hi))

    jargon = [j for j in JARGON if j in low]
    acronyms = sum(1 for w in words if len(w) > 1 and w.strip(".,:!?").isupper() and w.strip(".,:!?").isalpha())
    avg = sum(len(w) for w in words) / max(n, 1)
    frags = [x for x in re.split(r"(?<=[.!?])\s+", hook.strip())
             if re.match(r"(with|on|in|including|of|for|from|to|and|which|that|as)\b", x, re.I) and len(x.split()) < 8]
    clarity = max(0.0, 1 - .35 * len(jargon) - .15 * max(0, acronyms - 1) - (.2 if avg > 6.5 else 0))

    cliches = [c for c in CLICHES if c in low]
    fresh = max(0.0, 1 - .5 * len(cliches) - (.3 if hook.rstrip().endswith("!") else 0))

    parts = {"specific": specific, "curiosity": curiosity, "length": length, "clarity": clarity, "fresh": fresh}
    problems = grounding(hook, draft)
    notes = ([f'cliché "{c}"' for c in cliches] + [f'jargon "{j}"' for j in jargon]
             + [f'fragment "{x}"' for x in frags])
    total = sum(WEIGHTS[k] * v for k, v in parts.items()) * (.6 ** len(frags))  # a fragment reads as broken
    return Grade(round(total, 1), parts, not problems, problems + notes)
