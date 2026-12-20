"""Tiny TF-IDF retriever over the policy knowledge base (stdlib only)."""
from __future__ import annotations

import json
import math
import re
from collections import Counter
from pathlib import Path

KB_PATH = Path(__file__).resolve().parent.parent / "knowledge" / "kb.json"
STOP = set("a an the is are am i my me to of for in on and or do does can how what when why will be with it this that you your we our if at by from as please card use get made should there any extra much into don owe rupee rupees long have t s".split())
SYN = {"stolen": "lost", "misplaced": "lost", "charges": "charge", "fees": "fee", "abroad": "international",
       "overseas": "international", "dubai": "international", "travel": "international", "usa": "international", "london": "international", "singapore": "international", "country": "international", "foreign": "international", "points": "point", "emi": "emi",
       "instalments": "emi", "installments": "emi", "atm": "cash", "withdraw": "cash", "raise": "increase", "enable": "turn", "activate": "turn", "unblock": "turn"}


def tokens(text: str) -> list[str]:
    out = []
    for w in re.findall(r"[a-z0-9]+", text.lower()):
        if w in STOP:
            continue
        w = SYN.get(w, w)
        out.append(w[:-1] if w.endswith("s") and len(w) > 4 else w)
    return out


class Retriever:
    def __init__(self, path: Path = KB_PATH):
        self.docs = json.loads(path.read_text(encoding="utf-8"))
        self.tf = {k: Counter(tokens(d["title"] + " " + d["title"] + " " + d["text"])) for k, d in self.docs.items()}
        df = Counter(t for c in self.tf.values() for t in c)
        n = len(self.docs)
        self.idf = {t: math.log((n + 1) / (f + 0.5)) for t, f in df.items()}

    def search(self, query: str, k: int = 3) -> list[tuple[str, float]]:
        q = tokens(query)
        scores = {doc: sum(tf[t] * self.idf.get(t, 0) for t in q) / math.sqrt(sum(tf.values()))
                  for doc, tf in self.tf.items()}
        ranked = sorted(scores.items(), key=lambda x: -x[1])
        # Coverage guard: a single shared word ("offer", "fee") is not enough to answer from a
        # document. Found by the eval harness: "airport lounge access offer" matched the limit-increase policy.
        qs = {t for t in q if not t.isdigit() and len(t) > 2}
        coverage = lambda d: len(qs & set(self.tf[d])) / len(qs) if qs else 0
        return [(d, s) for d, s in ranked[:k] if s > 0.15 and coverage(d) >= 0.3]
