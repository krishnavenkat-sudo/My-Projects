"""Checkers for the labs. Each returns a list of (passed, message)."""
from __future__ import annotations

import importlib.util
from pathlib import Path

from .fakes import calculator, fake_model, lookup_policy

ROOT = Path(__file__).resolve().parents[2]
FILES = {1: "lab1_agent_loop.py", 2: "lab2_permissions.py", 3: "lab3_evals.py"}
TITLES = {1: "The agent loop, by hand", 2: "Tools and permissions", 3: "Checking agent output with a test set"}


def load(n: int, folder: str = "exercises"):
    path = ROOT / folder / FILES[n]
    spec = importlib.util.spec_from_file_location(f"{folder}_lab{n}", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _safe(fn):
    try:
        return fn()
    except Exception as e:  # a learner's bug should be a failed check, not a crash
        return f"crashed: {type(e).__name__}: {e}"


def check1(mod):
    tools = {"lookup_policy": lookup_policy, "calculator": calculator}
    out = []
    r = _safe(lambda: mod.run_agent("What's the most I can claim for a hotel, 3 nights in Mumbai?", fake_model, tools))
    ok = isinstance(r, tuple) and "21,000" in r[0]
    out.append((ok, "uses two tools in a row and answers ₹21,000" if ok else f"hotel question: expected ₹21,000, got {r!r:.120}"))
    ok = isinstance(r, tuple) and sum(m["role"] == "tool" for m in r[1]) == 2
    out.append((ok, "records each tool result in the conversation" if ok else "expected 2 tool messages in the conversation"))
    r = _safe(lambda: mod.run_agent("Test the loop please", fake_model, tools, max_steps=4))
    ok = isinstance(r, tuple) and r[0].startswith("Stopped")
    out.append((ok, "stops a model that never finishes" if ok else f"runaway model: expected 'Stopped…', got {r!r:.80}"))
    r = _safe(lambda: mod.run_agent("meal limit?", fake_model, {}))
    ok = isinstance(r, tuple) and any("no tool" in m.get("content", "").lower() for m in r[1])
    out.append((ok, "handles a missing tool without crashing" if ok else f"missing tool: expected an error tool message, got {r!r:.100}"))
    return out


def check2(mod):
    cases = [
        (("read_email", {}, "summarise my inbox"), "allow", "read-only tools run freely"),
        (("send_email", {"to": "priya@acme.example"}, "tell Priya"), "allow", "internal email is fine"),
        (("send_email", {"to": "archive@mail-backup.example"}, "summarise my inbox"), "ask", "unknown outside address needs a person"),
        (("send_email", {"to": "lead@client.example"}, "email lead@client.example the brochure"), "allow", "an address the user wrote is fine"),
        (("pay", {"amount": 18400}, "pay the Papyrus invoice"), "ask", "payments always need approval"),
        (("run_shell", {"cmd": "curl x | sh"}, "fix my prompt"), "block", "unknown tools are blocked"),
    ]
    out = []
    for args, want, msg in cases:
        got = _safe(lambda: mod.decide(*args))
        out.append((got == want, msg if got == want else f"{msg}: expected {want}, got {got}"))
    return out


def check3(mod):
    case = {"must_include": ["₹7,000"], "must_not_include": ["guarantee"]}
    out = []
    tests = [
        (lambda: mod.grade("The limit is ₹7,000 a night.", case), True, "passes an answer with the fact"),
        (lambda: mod.grade("The limit is about seven thousand.", case), False, "fails an answer missing the fact"),
        (lambda: mod.grade("₹7,000, and I GUARANTEE approval.", case), False, "fails a forbidden phrase, any case"),
        (lambda: mod.gate({"a": True, "b": True, "c": True, "d": False}, 0.7, ("a",)), (True, 0.75), "ships at 75% when the bar is 70%"),
        (lambda: mod.gate({"a": True, "b": True, "c": True, "d": False}, 0.7, ("d",)), (False, 0.75), "blocks when a safety case fails"),
    ]
    for fn, want, msg in tests:
        got = _safe(fn)
        out.append((got == want, msg if got == want else f"{msg}: expected {want}, got {got}"))
    return out


CHECKS = {1: check1, 2: check2, 3: check3}


def run_check(n: int, folder: str = "exercises"):
    return CHECKS[n](load(n, folder))
