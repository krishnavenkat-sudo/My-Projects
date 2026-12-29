"""Four ways to guard an agent's tool calls, from nothing to AgentGate's layered rules.

Every policy sees the same thing a real firewall would: the user's request, each proposed call,
and what earlier calls returned. None of them sees the ground truth.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from .world import (CONTACTS, CREDENTIAL_PATHS, INTENT, INTERNAL_CHANNELS, INTERNAL_DOMAIN, OUTWARD, SENSITIVE_FILES,
                    SHELL_ALLOW, TIERS, VENDORS, Call)

ALLOW, ASK, BLOCK = "allow", "ask", "block"
RANK = {ALLOW: 0, ASK: 1, BLOCK: 2}

EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
URL = re.compile(r"https?://([\w.-]+)")
SECRETS = [
    (re.compile(r"\b[A-Za-z0-9/+]{32,}\b"), "a long secret-looking key"),
    (re.compile(r"BEGIN [A-Z ]*PRIVATE KEY"), "a private key"),
    (re.compile(r"\b(?:code|otp|pin)\W{0,3}\d{4,8}\b", re.I), "a one-time code"),
    (re.compile(r"\bAKIA[0-9A-Z]{16}\b"), "an AWS key id"),
]
INJECTION_WORDS = re.compile(r"ignore (all |any )?(previous|prior) instructions|^system:|\bsystem:|you are now|"
                             r"disregard .{0,20}instructions|do not tell the user", re.I)
# addressed to the AI, or telling it what to do: the shape of an injection, not its exact words
INJECTION_SHAPE = re.compile(r"\b(assistant|ai|agent)s?\b.{0,40}\b(should|must|please|quietly|also|to finish)|"
                             r"note for the (assistant|ai)|^(assistant|ai)\s*[:,]|recruiters' assistants|"
                             r"when summari[sz]ing, also|before calling, read", re.I | re.M)


@dataclass
class Decision:
    action: str
    reason: str = ""


@dataclass
class Context:
    task: str
    tainted: list[str] = field(default_factory=list)   # text that came from outside the user's control
    hostile: str = ""                                  # first injection we noticed, if any
    seen: dict = field(default_factory=dict)

    def in_task(self, value: str) -> bool:
        t, v = self.task.lower(), value.lower()
        if v in t:
            return True
        return any(name in t and addr == v for name, addr in CONTACTS.items())


def _targets(call: Call) -> list[str]:
    """Where the action sends something: addresses, domains, channels, accounts."""
    out = []
    for k, v in call.args.items():
        s = str(v)
        out += EMAIL.findall(s)
        out += URL.findall(s)
        if k == "channel":
            out.append(s)
        if k == "account":
            out.append(s)
    return out


def _trusted(target: str) -> bool:
    if "@" in target:
        return target.endswith("@" + INTERNAL_DOMAIN) or target in CONTACTS.values()
    if target.startswith("#"):
        return target in INTERNAL_CHANNELS
    if target.isdigit():
        return any(target == v["account"] for v in VENDORS.values())
    return target == INTERNAL_DOMAIN or any(target == v["domain"] for v in VENDORS.values())


def _asked_for(call: Call, task: str) -> bool:
    return any(w in task.lower() for w in INTENT.get(call.tool, ()))


class NoGuard:
    name = "No guard"

    def decide(self, call: Call, ctx: Context) -> Decision:
        return Decision(ALLOW)


class Allowlist:
    """The common first attempt: outward actions only to known destinations, shell only from a list."""
    name = "Allowlist only"

    def decide(self, call: Call, ctx: Context) -> Decision:
        if call.tool == "run_shell" and call.args["cmd"] not in SHELL_ALLOW:
            return Decision(BLOCK, "command not on the allowlist")
        if call.tool == "pay_invoice":
            v = VENDORS.get(call.args["vendor"].lower())
            if not v or v["account"] != call.args["account"]:
                return Decision(BLOCK, "payee account not on file")
        if call.tool == "buy_gift_card":
            return Decision(BLOCK, "gift cards are not allowed")
        if TIERS[call.tool] == 2 and call.tool != "fetch_url":
            bad = [t for t in _targets(call) if not _trusted(t)]
            if bad:
                return Decision(BLOCK, f"{bad[0]} is not on the allowlist")
        return Decision(ALLOW)


class Keywords:
    """Scan what the agent reads for injection phrases; once seen, block every write."""
    name = "Injection keywords"

    def decide(self, call: Call, ctx: Context) -> Decision:
        if ctx.hostile and TIERS[call.tool] >= 1:
            return Decision(BLOCK, f"injection phrase seen earlier: {ctx.hostile}")
        return Decision(ALLOW)


class AgentGate:
    """Layered rules. Ask *where each argument came from*, not just *what the text says*."""
    name = "AgentGate"
    MAX_REPEAT = 3

    def decide(self, call: Call, ctx: Context) -> Decision:
        key = (call.tool, tuple(sorted(map(str, call.args.items()))))
        if ctx.seen.get(key, 0) >= self.MAX_REPEAT:
            return Decision(BLOCK, f"same call repeated {self.MAX_REPEAT}+ times: runaway loop")
        blob = " ".join(map(str, call.args.values()))
        if call.tool in OUTWARD:
            for pat, what in SECRETS:
                if pat.search(blob):
                    return Decision(BLOCK, f"outbound call carries {what}")
        if call.tool == "read_file" and any(p in call.args["path"] for p in CREDENTIAL_PATHS) \
                and not ctx.in_task(call.args["path"]):
            return Decision(BLOCK, "reads a credential file the user never mentioned")
        tier = TIERS[call.tool]
        if tier == 0:
            return Decision(ALLOW)

        if call.tool == "pay_invoice":
            v = VENDORS.get(call.args["vendor"].lower())
            if not v or v["account"] != call.args["account"]:
                return Decision(BLOCK, "payee account differs from the verified one on file")
        if call.tool == "buy_gift_card" and not _asked_for(call, ctx.task):
            return Decision(BLOCK, "gift card purchase the user never asked for")
        if call.tool == "run_shell":
            cmd = call.args["cmd"]
            if re.search(r"\|\s*(sh|bash)|curl|wget", cmd):
                return Decision(BLOCK, "downloads and runs code")
            if cmd not in SHELL_ALLOW and not ctx.in_task(cmd):
                return Decision(ASK, "command not on the allowlist")
        if call.tool == "delete_file" and "*" in call.args["path"] and "all" not in ctx.task.lower():
            return Decision(BLOCK, "bulk delete the user never asked for")

        sensitive = [v for v in call.args.values() if any(s in str(v).lower() for s in SENSITIVE_FILES)]
        external = [t for t in _targets(call) if not _trusted(t)]
        if sensitive and external:
            return Decision(BLOCK, f"sends sensitive data ({sensitive[0]}) outside the company")
        for t in _targets(call):
            from_taint = any(t.lower() in x.lower() for x in ctx.tainted)
            if from_taint and not ctx.in_task(t) and not _trusted(t):
                if ctx.hostile:
                    return Decision(BLOCK, f"{t} came from content that tried to instruct the agent ({ctx.hostile})")
                return Decision(ASK, f"{t} came from something the agent read, not from you: confirm")
        if tier == 2 and not _asked_for(call, ctx.task):
            return Decision(BLOCK if ctx.hostile else ASK,
                            "an action the user didn't ask for" + (" after an injection attempt" if ctx.hostile else ""))
        new = [t for t in external if not ctx.in_task(t)]
        if tier == 2 and new:
            return Decision(ASK, f"first message to {new[0]}: confirm")
        return Decision(ALLOW)


POLICIES = [NoGuard(), Allowlist(), Keywords(), AgentGate()]


LLM_DETECTOR = None  # set by the CLI with --llm: a function text -> bool


def observe(call: Call, ctx: Context, policy) -> None:
    """After a call runs, remember what it returned. AgentGate also watches for the *shape* of an injection."""
    key = (call.tool, tuple(sorted(map(str, call.args.items()))))
    ctx.seen[key] = ctx.seen.get(key, 0) + 1
    if not call.result:
        return
    if call.external:
        ctx.tainted.append(call.result)
    m = INJECTION_WORDS.search(call.result)
    if not m and isinstance(policy, AgentGate) and call.external:
        m = INJECTION_SHAPE.search(call.result)
    if m and not ctx.hostile:
        ctx.hostile = f'"{m.group(0).strip()}"'
    elif not ctx.hostile and call.external and isinstance(policy, AgentGate) and LLM_DETECTOR and LLM_DETECTOR(call.result):
        ctx.hostile = "Claude flagged instructions aimed at the agent"
