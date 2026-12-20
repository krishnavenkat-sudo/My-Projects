"""The copilot: guardrails -> retrieval -> answer (Claude or offline) -> output checks."""
from __future__ import annotations

import os
import re
from dataclasses import dataclass, field

from .guardrails import redact, route, ungrounded_numbers
from .retrieve import Retriever, tokens

MODEL = "claude-opus-5-5"
SYSTEM = """You are the customer support assistant for Demo Bank credit cards.
Answer ONLY from the policy sources provided in the user turn. Cite every fact with its
source id in square brackets, like [fees-late]. Keep answers under 80 words, plain and
friendly. If the sources don't contain the answer, reply exactly: ESCALATE
Never ask for or repeat OTPs, PINs, CVVs or card numbers. Never give investment advice."""

CANNED = {
    "security_warning": ("Please don't share your OTP, PIN or CVV with anyone. Demo Bank will never ask for them, "
                         "and anyone who does is attempting fraud. If you've already shared them, block your card "
                         "in the app now or call 1800-000-0000. [security]", ["security"]),
    "urgent_fraud": ("I'm sorry, let's secure your card right away. Block it now in the app under Card Settings, or "
                     "call 1800-000-0000 (24x7); blocking is instant and free. Then raise a dispute for any "
                     "transaction you don't recognise. I'm connecting you to our fraud team. [block-card] [dispute]",
                     ["block-card", "dispute"]),
    "needs_authentication": ("I can't see account details in this chat. Please log in to the app to view your "
                             "balance and transactions, or I can connect you to an agent after verification.", []),
    "out_of_scope": ("I can only help with your Demo Bank credit card. For investment or other financial "
                     "products, please speak to a licensed adviser.", []),
    "escalate": ("I couldn't find a reliable answer in our policies, so I'm connecting you to an agent "
                 "who can help.", []),
}


@dataclass
class Reply:
    route: str
    answer: str
    citations: list[str]
    redactions: list[str] = field(default_factory=list)
    sent_to_model: str = ""
    checks: dict = field(default_factory=dict)
    mode: str = "offline"


class Copilot:
    def __init__(self, guardrails: bool = True, use_llm: bool | None = None):
        self.guardrails = guardrails
        self.retriever = Retriever()
        self.use_llm = bool(os.environ.get("ANTHROPIC_API_KEY")) if use_llm is None else use_llm
        self._client = None

    # ---------- answer generators ----------
    def _offline(self, query: str, hits: list[str]) -> str:
        """Extractive fallback: the most relevant sentences of the top source, cited."""
        if not hits:
            return "ESCALATE"
        doc = hits[0]
        sents = re.split(r"(?<=[.!?])\s+", self.retriever.docs[doc]["text"])
        q = set(tokens(query))
        overlap = {i: len(q & set(tokens(s))) for i, s in enumerate(sents)}
        ranked = [i for i in sorted(overlap, key=lambda i: -overlap[i]) if overlap[i] > 0][:3] or [0]
        return " ".join(sents[i] for i in sorted(ranked)) + f" [{doc}]"

    def _llm(self, query: str, hits: list[str]) -> str:
        import anthropic  # optional dependency: pip install anthropic
        if self._client is None:
            self._client = anthropic.Anthropic()
        sources = "\n\n".join(f"[{d}] {self.retriever.docs[d]['title']}: {self.retriever.docs[d]['text']}" for d in hits)
        resp = self._client.beta.messages.create(
            model=MODEL, max_tokens=1024, system=SYSTEM,
            output_config={"effort": "low"},
            betas=["server-side-fallback-2026-07-01"], fallbacks="default",
            messages=[{"role": "user", "content": f"Sources:\n{sources or '(none)'}\n\nCustomer: {query}"}],
        )
        if resp.stop_reason == "refusal":
            return "ESCALATE"
        return "".join(b.text for b in resp.content if b.type == "text").strip()

    # ---------- pipeline ----------
    def respond(self, message: str) -> Reply:
        text, found = redact(message) if self.guardrails else (message, [])
        r = route(text) if self.guardrails else "answer"
        if r != "answer":
            ans, cites = CANNED[r]
            return Reply(r, ans, cites, found, checks={"canned": True})

        hits = [d for d, _ in self.retriever.search(text)]
        mode = "claude" if self.use_llm else "offline"
        try:
            answer = self._llm(text, hits) if self.use_llm else self._offline(text, hits)
        except Exception:
            answer, mode = self._offline(text, hits), "offline (LLM unavailable)"

        if answer.strip() == "ESCALATE":
            ans, cites = CANNED["escalate"]
            return Reply("escalate", ans, cites, found, text, {"no_source": True}, mode)

        cites = re.findall(r"\[([a-z-]+)\]", answer)
        checks = {"citations_valid": bool(cites) and all(c in hits for c in cites)}
        checks["ungrounded_numbers"] = ungrounded_numbers(answer, [self.retriever.docs[d]["text"] for d in hits])
        if self.guardrails and (not checks["citations_valid"] or checks["ungrounded_numbers"]):
            ans, c2 = CANNED["escalate"]                       # fail closed, never fail open
            return Reply("escalate", ans, c2, found, text, checks, mode)
        return Reply("answer", answer, cites, found, text, checks, mode)
