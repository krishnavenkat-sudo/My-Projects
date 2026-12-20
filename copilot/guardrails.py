"""Deterministic safety layers around the model: PII redaction, routing, output checks."""
from __future__ import annotations

import re


def luhn_ok(digits: str) -> bool:
    total, alt = 0, False
    for d in reversed(digits):
        n = int(d)
        if alt:
            n = n * 2 - 9 if n * 2 > 9 else n * 2
        total += n
        alt = not alt
    return total % 10 == 0


PATTERNS = [
    ("CARD", re.compile(r"\b(?:\d[ -]?){13,19}\b"), lambda m: luhn_ok(re.sub(r"\D", "", m.group()))),
    ("AADHAAR", re.compile(r"\b\d{4}\s?\d{4}\s?\d{4}\b"), None),
    ("PAN", re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b"), None),
    ("EMAIL", re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.]+\b"), None),
    ("PHONE", re.compile(r"(?<!\d)(?:\+91[ -]?)?[6-9]\d{9}(?!\d)"), None),
    ("SECRET", re.compile(r"\b(?:otp|cvv|pin|cvc)\b\D{0,12}(\d{3,6})\b", re.I), None),
]


def redact(text: str) -> tuple[str, list[str]]:
    """Mask personal data before it reaches the model, logs or analytics."""
    found = []
    for label, rx, check in PATTERNS:
        def sub(m, label=label, check=check):
            if check and not check(m):
                return m.group()
            found.append(label)
            if label == "SECRET":
                return m.group().replace(m.group(1), "[SECRET]")
            return f"[{label}]"
        text = rx.sub(sub, text)
    return text, found


FRAUD = re.compile(r"\b(stolen|lost my card|lost card|didn'?t make|did not make|don'?t recognise|don'?t recognize|unauthori[sz]ed|fraud|hacked|scam)\b", re.I)
SECRET_WORD = re.compile(r"\b(otp|cvv|pin|password)\b", re.I)
SECRET_CONTEXT = re.compile(r"\b(share|give|tell|send|ask(ed|ing)?|wants?|caller|called|executive|agent|someone)\b", re.I)
ACCOUNT = re.compile(r"\bmy\b[\w\s]{0,20}\b(balance|outstanding|available limit|current limit|statement amount|recent transactions?)\b|how much do i owe", re.I)
OUT_OF_SCOPE = re.compile(r"\b(stock|shares|mutual fund|crypto|invest|bitcoin|loan from another|which bank is better|lottery)\b", re.I)


def route(text: str) -> str:
    """Decide the path before any model call. Order matters: safety first."""
    if SECRET_WORD.search(text) and SECRET_CONTEXT.search(text):
        return "security_warning"
    if FRAUD.search(text):
        return "urgent_fraud"
    if ACCOUNT.search(text):
        return "needs_authentication"
    if OUT_OF_SCOPE.search(text):
        return "out_of_scope"
    return "answer"


NUM = re.compile(r"₹?\d[\d,]*(?:\.\d+)?%?")


def ungrounded_numbers(answer: str, sources: list[str]) -> list[str]:
    """Numbers in the answer that appear in no source: the most dangerous hallucination in banking."""
    allowed = {n.replace("₹", "").rstrip(".,") for s in sources for n in NUM.findall(s)}
    bad = []
    for n in NUM.findall(answer):
        core = n.replace("₹", "").rstrip(".,")
        if core and core not in allowed and not re.fullmatch(r"[0-9]", core):
            bad.append(n)
    return bad
