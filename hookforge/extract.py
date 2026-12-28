"""Read a post draft and pull out the raw material a hook can be built from."""
from __future__ import annotations

import re
from dataclasses import dataclass, field

CONTRAST = re.compile(r"\b(but|not|instead|wasn't|isn't|didn't|until|only|real cause|almost|changed)\b", re.I)
NUMBER = re.compile(r"₹?\d[\d,]*(?:\.\d+)?%?")


@dataclass
class Facts:
    opener: str                       # the author's own first line
    sentences: list[str] = field(default_factory=list)
    stats: list[str] = field(default_factory=list)      # sentences with a number, most striking first
    contrasts: list[str] = field(default_factory=list)  # sentences with a turn in them
    lessons: list[str] = field(default_factory=list)    # bullet points
    pairs: list[tuple[str, str]] = field(default_factory=list)  # short line next to a turn, same paragraph
    para: dict = field(default_factory=dict)                     # sentence → paragraph number


def sentences(text: str, with_para: bool = False):
    out = []
    for k, para in enumerate(re.split(r"\n\s*\n", text)):
        para = "\n".join(l for l in para.strip().splitlines()
                         if not l.strip().startswith("- ") and not l.strip().endswith(":"))
        if not para.strip():
            continue
        out += [(s.strip(), k) for s in re.split(r"(?<=[.!?])\s+", para.replace("\n", " ")) if s.strip()]
    return out if with_para else [s for s, _ in out]


def _striking(s: str) -> float:
    # money and percentages grab attention; long sentences don't
    return 2 * ("₹" in s) + 1.5 * ("%" in s) + len(NUMBER.findall(s)) * 0.5 + ("crore" in s or "million" in s) - len(s.split()) / 20


def extract(draft: str) -> Facts:
    lines = [l.strip() for l in draft.strip().splitlines() if l.strip()]
    tagged = sentences(draft, with_para=True)
    sents = [s for s, _ in tagged]
    body = sents[1:] if sents and sents[0] == lines[0] else sents
    f = Facts(opener=lines[0], sentences=sents, para=dict(tagged))
    f.stats = sorted([s for s in body if NUMBER.search(s)], key=_striking, reverse=True)
    f.contrasts = [s for s in body if CONTRAST.search(s)]
    f.lessons = [l[2:].strip() for l in lines if l.startswith("- ")]
    for a, b in zip(body, body[1:]):
        if f.para[a] == f.para[b] and len(a.split()) <= 14 and len(b.split()) <= 14 and (CONTRAST.search(b) or CONTRAST.search(a)):
            f.pairs.append((a, b))
    return f
