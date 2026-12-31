"""What an enterprise employee needs to know about AI agents in 2027, as five skills and 16 modules.

Resources point to free courses that exist today (checked Dec 2026). Labs are in this repo and run offline.
"""
from __future__ import annotations

from dataclasses import dataclass

SKILLS = {
    "basics": "Agent basics: what an agent is (a model, tools and a loop), what it can't do, when not to use one",
    "context": "Instructions & context: briefing an agent like a new colleague; reusable skills and files",
    "tools": "Tools & connections: how agents reach company systems (connectors, MCP) and what permissions they get",
    "trust": "Trust: checking agent output, prompt injection, approvals, data and audit",
    "redesign": "Work redesign: picking the right process, keeping a human in the loop, measuring the gain",
}
LEVELS = {0: "new", 1: "aware", 2: "practitioner", 3: "builder"}

ANTHROPIC = "https://anthropic.skilljar.com/"
HF = "https://huggingface.co/learn/agents-course/unit0/introduction"
MSFT = "https://github.com/microsoft/ai-agents-for-beginners"
OWASP = "https://genai.owasp.org/llm-top-10/"
NIST = "https://www.nist.gov/itl/ai-risk-management-framework"


@dataclass(frozen=True)
class Module:
    mid: str
    title: str
    skill: str
    level: int            # the skill level this module takes you to
    hours: float
    prereqs: tuple = ()
    resource: str = ""
    url: str = ""
    lab: int | None = None  # hands-on lab in this repo


MODULES = [
    Module("M01", "What an agent is, and isn't", "basics", 1, 1.0, (), "Anthropic Academy: AI Capabilities and Limitations", ANTHROPIC),
    Module("M02", "Delegating work to AI well", "context", 1, 1.5, (), "Anthropic Academy: AI Fluency: Framework & Foundations", ANTHROPIC),
    Module("M03", "Choosing a process worth automating", "redesign", 1, 1.0, ("M01",), "This repo: process scorecard (docs/process-scorecard.md)", ""),
    Module("M04", "Spotting risky agent behaviour", "trust", 1, 1.0, ("M01",), "OWASP Top 10 for LLM Applications (read the summaries)", OWASP),
    Module("M05", "Connectors: what an agent can reach", "tools", 1, 1.0, ("M01",), "Anthropic Academy: Claude 101", ANTHROPIC),
    Module("M06", "The agent loop, by hand", "basics", 2, 2.0, ("M01",), "Hugging Face Agents Course, Unit 1", HF, lab=1),
    Module("M07", "Writing briefs and reusable skills", "context", 2, 2.0, ("M02",), "Anthropic Academy: Introduction to agent skills", ANTHROPIC),
    Module("M08", "Tools and permissions", "tools", 2, 2.0, ("M05", "M06"), "Microsoft AI Agents for Beginners, lesson 4: Tool Use Design Pattern", MSFT, lab=2),
    Module("M09", "Connecting company systems with MCP", "tools", 3, 2.0, ("M08",), "Anthropic Academy: Introduction to Model Context Protocol", ANTHROPIC),
    Module("M10", "Checking agent output with a test set", "trust", 2, 2.0, ("M04", "M06"), "This repo: lab 3 (golden-set evals)", "", lab=3),
    Module("M11", "Approvals and human-in-the-loop design", "redesign", 2, 1.5, ("M03", "M08"), "Microsoft AI Agents for Beginners, lesson 6: Building Trustworthy AI Agents", MSFT),
    Module("M12", "Measuring the gain: time, quality, cost", "redesign", 3, 1.5, ("M11",), "This repo: ROI worksheet (docs/process-scorecard.md)", ""),
    Module("M13", "Governance: data, audit logs, policy", "trust", 3, 1.5, ("M10",), "NIST AI Risk Management Framework (overview)", NIST),
    Module("M14", "Subagents and multi-step workflows", "basics", 3, 2.0, ("M06", "M07"), "Anthropic Academy: Introduction to subagents", ANTHROPIC),
    Module("M15", "Building with an LLM API", "context", 3, 3.0, ("M07", "M08"), "Anthropic Academy: Building with the Claude API", ANTHROPIC),
    Module("M16", "Capstone: an agent for one of your own processes", "redesign", 3, 4.0, ("M10", "M11"), "Your role's capstone brief, shown with the plan", ""),
]
BY_ID = {m.mid: m for m in MODULES}


@dataclass(frozen=True)
class Role:
    name: str
    target: dict          # skill → level this role should reach
    capstone: str
    practice: str         # what "try it on your work" means for this role


ROLES = {
    "finance": Role("Finance & accounts", {"basics": 2, "context": 2, "tools": 2, "trust": 3, "redesign": 3},
                    "An invoice-matching agent: reads invoices, matches them to POs, drafts exceptions, and never pays without approval.",
                    "invoice matching, month-end variance notes"),
    "hr": Role("HR & people", {"basics": 2, "context": 2, "tools": 1, "trust": 3, "redesign": 2},
               "A policy-questions agent that answers from the handbook, cites the clause, and hands personal cases to a person.",
               "policy questions, interview scheduling, onboarding checklists"),
    "ops": Role("Operations & customer service", {"basics": 2, "context": 2, "tools": 2, "trust": 2, "redesign": 3},
                "A ticket-triage agent: classifies, drafts a reply from the knowledge base, routes urgent cases, measured on a test set.",
                "ticket triage, reply drafts, SOP lookups"),
    "sales": Role("Sales & marketing", {"basics": 2, "context": 3, "tools": 2, "trust": 2, "redesign": 2},
                  "An account-research agent: builds a one-page brief from CRM notes and public news, with sources, before every call.",
                  "account research, proposal drafts, campaign copy"),
    "pm": Role("Product & project managers", {"basics": 3, "context": 3, "tools": 2, "trust": 3, "redesign": 3},
               "A weekly-status agent: reads tickets and docs, drafts the status note and risks, and flags what it couldn't verify.",
               "status reports, PRD drafts, backlog grooming"),
    "eng": Role("Software engineers", {"basics": 3, "context": 3, "tools": 3, "trust": 3, "redesign": 2},
                "An MCP server for one internal system, with read-only tools first, an eval set, and an audit log.",
                "code review, test writing, internal tooling"),
}
