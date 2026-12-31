# AgentPath: how enterprise employees learn AI agents in 2027, role by role

> Companies are rolling out AI agents faster than their people can use them safely. AgentPath gives each employee a **15-question skills check**, a **week-by-week plan** built from free courses that exist today, **three hands-on labs that run on a laptop with nothing to install**, and a capstone on their own work. It also gives L&D a **company-wide view**: which teams are short on which skill, and which sessions to run live.

![AgentPath report](docs/report.png)

## The real problem

Deloitte surveyed 501 US leaders whose companies were already piloting agentic AI (fielded April to June 2026). Their findings ([Deloitte, Aug 2026](https://www.deloitte.com/us/en/about/press-room/deloitte-survey-examines-ai-readiness-agentic-ai-success.html)):

- Only **25%** feel their **workforce** is prepared for AI agents, one of the least-prepared areas, below technology (48%) and data (42%).
- **Half** say their organisation isn't investing enough in AI-related workforce change.
- **70%** don't feel they can trust and govern agents yet, and **74%** expect nearly half of business processes to be redesigned around agents within four years.

So the gap isn't access to agents. It's people knowing **what to hand an agent, how to brief it, what it's allowed to touch, how to check it, and how to redesign the work around it**. Generic "intro to AI" courses don't close that gap, and they treat a finance analyst and a software engineer the same way.

## What employees need to learn: 5 skills

| Skill | What "practitioner" looks like |
|---|---|
| **Agent basics** | Knows an agent = a model + tools + a loop; knows when a single prompt is enough |
| **Instructions & context** | Briefs an agent like a new colleague; turns repeated work into reusable skills |
| **Tools & connections** | Knows what a connector or MCP server lets an agent reach, and which actions need approval |
| **Trust & safety** | Checks output against sources and test sets; recognises prompt injection; knows the audit trail |
| **Work redesign** | Picks the right process, keeps a person on the decisions that matter, measures time, errors and cost |

Each role has its own target. Finance and HR need **builder-level trust** (money and personal data); engineers need builder-level tools; sales needs builder-level context.

## How it works

1. **Skills check: 15 scenario questions**, 3 per skill, getting harder. Your level is your streak from the easiest question, so a lucky guess on a hard one doesn't count. Scenarios, not "rate yourself 1–5", because people overrate themselves on new tech.
2. **Plan.** Pick the modules between your level and your role's target, add any prerequisites, put the biggest gaps first, and fit them into your weekly hours (3 by default). Everyone finishes with a **capstone on a real process from their own job**.
3. **Learn from free, current material**, checked in December 2026:
   - [Anthropic Academy](https://anthropic.skilljar.com/): AI Fluency, AI Capabilities and Limitations, Claude 101, Introduction to agent skills, Introduction to subagents, Introduction to Model Context Protocol, Building with the Claude API
   - [Hugging Face Agents Course](https://huggingface.co/learn/agents-course/unit0/introduction): free, with a free certificate
   - [Microsoft AI Agents for Beginners](https://github.com/microsoft/ai-agents-for-beginners): 10 lessons, including tool use and trustworthy agents ([course overview](https://devblogs.microsoft.com/agent-framework/ai-agents-for-beginners-course-10-lessons-teaching-you-how-to-start-building-ai-agents/))
   - [OWASP Top 10 for LLM Applications](https://genai.owasp.org/llm-top-10/) and the [NIST AI Risk Management Framework](https://www.nist.gov/itl/ai-risk-management-framework) for the trust modules
4. **Do the labs.** Reading about agents isn't the same as watching one loop. Each lab is a short Python file with a `TODO` and a checker:

   | Lab | You write | The checker tests |
   |---|---|---|
   | 1. The agent loop | `run_agent()`: model → tool → result → repeat | Uses two tools in a row, stops a runaway model, survives a missing tool |
   | 2. Permissions | `decide()`: allow / ask / block for each action | Payments need approval; an unknown outside address needs a person |
   | 3. Evals | `grade()` and `gate()` | Fails answers missing facts, blocks a release when a safety case fails |

5. **Capstone, per role.** Examples: finance builds an invoice-matching agent that never pays without approval. HR builds a policy agent that cites the clause and hands personal cases to a person. Engineering builds an MCP server for one internal system, starting with read-only tools.

## Sample output

```text
$ python -m agentpath
SAMPLE LEARNER: a finance analyst who uses chatbots but has never set up an agent

YOUR PLAN · Finance & accounts · 17.5 hours over 7 weeks
  skill        now → target
  basics              aware → practitioner ·
  trust               aware → builder      ··
  redesign              new → builder      ···
  Week 1
    M03 Choosing a process worth automating (1 h): This repo: process scorecard
    M06 The agent loop, by hand (2 h): Hugging Face Agents Course, Unit 1  [lab 1: python -m agentpath check 1]
  Week 2
    M10 Checking agent output with a test set (2 h): This repo: lab 3 (golden-set evals)  [lab 3]
  …
  Week 7
    M16 Capstone: an agent for one of your own processes (4 h)

COMPANY VIEW: 180 employees took the skills check (synthetic)
  learning needed: 2,308 hours in total, median 5 weeks at 3 h/week
  biggest average gap (levels short of the role's target):
    Finance & accounts               trust     1.8
    HR & people                      trust     1.9
    Operations & customer service    redesign  1.8
  modules most people need (run these as live cohorts):
    M06 The agent loop, by hand                      99 people
    M10 Checking agent output with a test set        96 people
```

**What L&D learns from this:** the biggest gaps are **trust** in finance and HR, and **work redesign** in operations, not "how to prompt". Two modules (*the agent loop* and *checking output with a test set*) are needed by more than half the company, so those become live cohort sessions; the rest stays self-paced.

## Run it

Python 3.10+, nothing to install.

```bash
python -m agentpath                        # sample learner + company view + docs/report.html
python -m agentpath quiz --role hr         # take the skills check, get your plan
python -m agentpath plan --role eng --answers BAABABAABBABABB --hours 4
python -m agentpath check 1                # check your lab 1 (edit exercises/lab1_agent_loop.py)
python -m agentpath roles
python -m unittest discover -s tests -t .
```

Roles: `finance`, `hr`, `ops`, `sales`, `pm`, `eng`. Lab answers are in `solutions/` (no peeking).

## Product decisions

- **Role targets, not one curriculum.** HR doesn't need to build an MCP server; engineers do. A shared five-skill language still lets L&D compare teams.
- **Trust is a first-class skill.** Most AI training teaches prompting. In an enterprise, the costly mistakes are a wrong number nobody checked, an injected instruction, or a payment without approval.
- **Hands-on in the first two weeks.** The agent loop lab comes early because "agent" stays abstract until you've written one.
- **Free, external courses for content; this repo for practice and sequencing.** The courses update faster than any internal deck. The plan, labs and capstone are what make them stick at work.
- **3 hours a week by default.** That's realistic next to a day job; a plan nobody finishes is worth nothing.
- **Finish on your own work.** The capstone is the outcome the business cares about: one real process, measured before and after with the [scorecard](docs/process-scorecard.md).

## Limits

- The company data is **synthetic**. Real answers will look different, and that difference is the point of running it.
- 15 questions is a quick screen, not a certification. The capstone is the real test.
- Course content changes; the links were checked in December 2026.

## Next steps

- Re-test after 8 weeks and report skill movement per team, not course completions.
- Track capstone outcomes (hours saved, error rate) as the program's real KPI.
- Add a manager track: approving agent use cases, setting the approval rules, reading an eval report.
- Swap the scripted model in the labs for a real one behind a flag (`ant auth login` or `ANTHROPIC_API_KEY`).

## Interview angles

- **Adoption is the product.** Tools don't create value until people change how they work. This treats training as an adoption funnel with a measurable outcome.
- **Segmentation:** same skills, different targets per role, with gaps sized for prioritisation.
- **Metrics:** not "courses completed" but skill movement and capstone ROI.

---
*Company data is synthetic. Course names and links are to free public resources, checked December 2026.*
