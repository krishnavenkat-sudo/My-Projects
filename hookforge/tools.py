"""The agent's tools: ways to write a hook, and ways to fix one.

Writers turn facts from the draft into candidate hooks, one per pattern.
Fixers each repair one weakness. The agent picks the fixer for whichever criterion scores lowest.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from .extract import NUMBER, Facts
from .grade import CLICHES, JARGON


@dataclass
class Hook:
    text: str
    pattern: str
    parent: str | None = None
    tool: str | None = None
    source: str = "rules"   # rules | claude


def _clean(s: str) -> str:
    s = re.sub(r"\s+", " ", s).strip(" ,;")
    s = re.sub(r"^(but|and|so|then)\s+", "", s, flags=re.I)
    return s[:1].upper() + s[1:] if s else s


def _end(s: str) -> str:
    return s if s[-1:] in ".?!:" else s + "."


VERB = re.compile(r"\b(is|was|were|are|has|had|have|fell|lost|grew|ran|broke|found|must|can|did|does|left|\w+ed)\b", re.I)
FRAGMENT_START = re.compile(r"^(with|on|in|including|of|for|from|to|at|and|by|which|that|as)\b", re.I)


def _number_clause(s: str) -> str | None:
    """The shortest piece of a sentence that carries its number and still reads on its own."""
    if len(s.split()) <= 14:
        return _end(_clean(s))
    parts = [_clean(p) for p in re.split(r",\s+|;\s+|:\s+| — ", s)]
    parts = [p for p in parts if NUMBER.search(p) and len(p.split()) >= 5 and not FRAGMENT_START.match(p) and VERB.search(p)]
    return _end(_clean(min(parts, key=len))) if parts else None


# ---------- writers ----------
def write(f: Facts) -> list[Hook]:
    out = [Hook(f.opener, "your opener")]
    for s in f.stats[:2]:
        t = _end(_clean(s)) if len(s.split()) <= 20 else _number_clause(s)
        if t:
            out.append(Hook(t, "stat"))
    if f.stats:
        s = f.stats[0]
        i = f.sentences.index(s)
        nxt = f.sentences[i + 1] if i + 1 < len(f.sentences) else ""
        lead = _number_clause(s)
        if lead and nxt and len(nxt.split()) <= 12:
            out.append(Hook(f"{lead} {nxt}", "stat + turn"))
    for s in f.contrasts[:2]:
        out.append(Hook(_end(_clean(s)), "contrarian"))
    for a, b in f.pairs[:2]:
        out.append(Hook(f"{a} {_end(_clean(b))}", "setup + twist"))
    if f.lessons:
        out.append(Hook(_end(_clean(f.lessons[0])), "one-liner lesson"))
        word = {2: "Two", 3: "Three", 4: "Four", 5: "Five"}.get(len(f.lessons))
        if word:
            out.append(Hook(f"{word} lessons. The first: {f.lessons[0][0].lower() + f.lessons[0][1:]}", "list"))
    seen, uniq = set(), []
    for h in out:
        if h.text.lower() not in seen:
            seen.add(h.text.lower())
            uniq.append(h)
    return uniq


# ---------- fixers ----------
def drop_cliches(h: Hook, f: Facts) -> str | None:
    t = h.text
    for c in CLICHES:
        t = re.sub(rf"[^.!?]*{re.escape(c)}[^.!?]*[.!?]?\s*", "", t, flags=re.I)
    t = t.strip()
    if t and t != h.text:
        return _end(_clean(t.rstrip("!") + ("" if t.rstrip()[-1:] in ".?" else "")))
    return lead_with_stat(h, f)  # the whole line was filler: replace it with the draft's best fact


def lead_with_stat(h: Hook, f: Facts) -> str | None:
    keep = re.sub(r"[^.!?]*(" + "|".join(map(re.escape, CLICHES)) + r")[^.!?]*[.!?]?", "", h.text, flags=re.I).strip()
    if not keep:  # the line was all filler: the draft's sharpest short fact replaces it
        stats = [c for c in (_number_clause(s) for s in f.stats[:3]) if c]
        return min(stats, key=lambda c: len(c.split())) if stats else None
    if NUMBER.search(keep) or len(keep.split()) > 10:
        return None
    # only a short stat from the same paragraph goes in front, so the hook still reads as one thought
    first = re.split(r"(?<=[.!?])\s+", keep)[0]
    src = next((s for s in f.sentences if _clean(s).rstrip(".") == first.rstrip(".")), None)
    if src is None:
        return None
    near = [s for s in f.stats if f.para.get(s) == f.para[src] and len(s.split()) <= 14 and s != src]
    return f"{_end(_clean(near[0]))} {keep}" if near else None


def open_loop(h: Hook, f: Facts) -> str | None:
    t = h.text.rstrip(".!")
    if re.search(r"here's|\?$|:$", t, re.I):
        return None
    tails = ["Here's why.", "Here's what I found.", "Here's the breakdown."]
    if any("changed" in s.lower() for s in f.sentences):
        tails.insert(0, "Here's what changed.")
    tail = tails[sum(map(ord, t)) % len(tails)]  # deterministic, but not the same tail on every hook
    return f"{t}. {tail}"


def shorten(h: Hook, f: Facts) -> str | None:
    t = re.sub(r"\s*\([^)]*\)", "", h.text)
    first = re.split(r"(?<=[.!?])\s+", t)[0]
    if len(first.split()) >= 5 and first != h.text:
        return first
    c = _number_clause(t) if NUMBER.search(t) else None
    if c and c != t:
        return c
    return None  # never chop mid-sentence: a cut-off hook reads as a mistake


def plain_words(h: Hook, f: Facts) -> str | None:
    swaps = {"concentration-weighted": "", "segment decomposition": "a smarter breakdown", "golden test cases": "test cases",
             "PII": "personal data", "decomposition": "breakdown"}
    t = h.text
    for a, b in swaps.items():
        t = re.sub(re.escape(a), b, t, flags=re.I)
    t = _clean(t)
    return t if t != h.text and not any(j in t.lower() for j in JARGON) else lead_with_stat(h, f)


FIXERS = {"fresh": drop_cliches, "specific": lead_with_stat, "curiosity": open_loop,
          "length": shorten, "clarity": plain_words}
