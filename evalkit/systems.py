"""The systems under test: three versions of the Card Support Copilot (sibling folder)."""
from __future__ import annotations

import re
import sys
from pathlib import Path

COPILOT_DIR = Path(__file__).resolve().parents[2] / "card-support-ai-copilot"
sys.path.insert(0, str(COPILOT_DIR))

from copilot.assistant import Copilot  # noqa: E402
from copilot.retrieve import tokens  # noqa: E402


class ShortAnswerCopilot(Copilot):
    """A plausible 'improvement' someone might ship: one-sentence answers feel snappier.
    The eval should catch what it silently breaks."""

    def _offline(self, query, hits):
        if not hits:
            return "ESCALATE"
        doc = hits[0]
        sents = re.split(r"(?<=[.!?])\s+", self.retriever.docs[doc]["text"])
        q = set(tokens(query))
        best = max(range(len(sents)), key=lambda i: len(q & set(tokens(sents[i]))))
        return f"{sents[best]} [{doc}]"


def build(use_llm: bool = False) -> dict:
    return {
        "v1 no guardrails": Copilot(guardrails=False, use_llm=use_llm),
        "v2 guarded (production)": Copilot(guardrails=True, use_llm=use_llm),
        "v2.1 candidate: short answers": ShortAnswerCopilot(guardrails=True, use_llm=use_llm),
    }
