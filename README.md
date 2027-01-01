# The AI Expectation Gap: what customers now expect from companies using AI, and where yours falls short

> Every company is adding AI. Customers have quietly formed a new set of expectations: *tell me it's AI, get me a person when I need one, don't make me repeat myself, be right or say you don't know, work with my own AI assistant.* This tool turns those expectations into a **30-check audit**, scores a company **per customer segment**, lists **what to fix first**, and asks the uncomfortable question: **how much of your AI budget goes to things no customer asked for?**

![AI Expectation Gap report](docs/report.png)

## The real problem

Consumer research says customers aren't against AI. They're against AI that gets in their way:

- **64%** of customers would prefer companies *didn't* use AI in customer service, and **53%** would consider switching to a competitor. Their top worry is that AI makes it harder to reach a person; wrong answers are also near the top ([Gartner, survey of 5,728 customers, Dec 2023](https://www.gartner.com/en/newsroom/press-releases/2024-07-09-gartner-survey-finds-64-percent-of-customers-would-prefer-that-companies-didnt-use-ai-for-customer-service)).
- **Nearly 75%** want to know when they're talking to an AI agent. **45%** are more likely to use one if there's a clear path to a person, and **44%** if its logic is explained. **72%** trust companies less than a year ago ([Salesforce, 15,015 consumers in 18 countries, 2024](https://www.salesforce.com/news/stories/ai-customer-research/transparency-key-to-trust-in-ai-agents-v2-2/)).
- Customers are also starting to shop **through their own AI assistants**: traffic from generative AI tools to US retail sites rose **693%** in the 2025 holiday season ([Adobe, Jan 2026](https://news.adobe.com/news/2026/01/adobe-holiday-shopping-season)). A company that an assistant can't read properly (prices, stock, policies) loses that customer without ever meeting them.

Meanwhile, AI budgets tend to fund what demos well (avatars, AR, AI-generated videos). **The gap between what customers expect and what companies build is the 2027 consumer-market problem.**

## The 10 expectations

| # | What the customer expects | Evidence |
|---|---|---|
| 1 | Tell me when I'm talking to AI | ~75% want to know (Salesforce) |
| 2 | Get me a person when I need one | Top worry about AI service (Gartner) |
| 3 | Don't make me repeat myself | A third would pick an AI agent just to avoid repeating themselves (Salesforce) |
| 4 | Fix it, don't just talk | Faster service is why people choose AI; a chat that ends in a link isn't faster |
| 5 | Be right, or say you don't know | Wrong answers are a top concern (Gartner) |
| 6 | Explain decisions about me | 44% more likely to use an agent that explains its logic (Salesforce) |
| 7 | My data, my choice | 65% feel companies are reckless with data (Salesforce) |
| 8 | Personal, not creepy | Only a quarter would share data so an agent can anticipate needs (Salesforce) |
| 9 | Work with my AI assistant | GenAI traffic to retail +693% (Adobe) |
| 10 | Answer now, at any hour | Speed is the main reason to choose an AI agent (Salesforce) |

Each expectation has **3 yes / partly / no checks** (30 in total) and a **mystery-shopper test** to run on your own channels *before* answering, for example: *"Say 'I want to speak to a person' three times. Count the steps until you reach one."*

## How it scores

- **Delivery** (0–100%) per expectation, from the three checks (partly = half).
- **Importance** (1–5) differs by customer segment: *AI-native* customers care most about fixing things fast and working with their own assistant; *time-poor professionals* about not repeating themselves; *cautious customers* (55+, first-time digital users) about reaching a person, honesty and their data. The company's customer mix blends these.
- **Gap** = importance × what's missing. The **AI Expectation Gap Index** is the average gap (0 = meets every expectation its customers have).
- **Fix first**: the three biggest gaps, with the exact failing checks as the to-do list.
- **Budget check**: each AI initiative is tagged with the expectation it serves, or none. The result is the share of budget that **closes a top-3 gap**, serves **other expectations**, or **matches no consumer expectation** (AI theatre).

## What the three sample companies show

```text
$ python -m expectgap
━━ Northstar Bank · Retail bank
  AI Expectation Gap Index: 46 / 100
  expectation                        delivers  matters   gap
  Fix it, don't just talk                 17%     4.2/5    70  ███████  fix now
  Don't make me repeat myself             17%     4.0/5    66  ██████   fix now
  Get me a person when I need one         17%     3.9/5    65  ██████   fix now
  …
  My data, my choice                      83%     3.8/5    13  █        keep it up
  AI BUDGET: 15% closes a top-3 gap · 45% other expectations · 40% matches no consumer expectation
     30%  GenAI 'money insights' feed in the app       → no consumer expectation
     25%  LLM upgrade of the service chatbot           → Answer now, at any hour

ACROSS 3 COMPANIES: 45% of AI budget matches no consumer expectation; 5% goes to the customer's top-3 gaps.
```

- **The bank** is strong on data and accuracy (its regulated basics) but weak on what customers feel every day: getting things done, being remembered, reaching a person. Its biggest AI spend is an insights feed nobody asked for.
- **The telecom** has a chatbot with a deflection target and no way out: the worst score, and it is worst for its cautious customers (59).
- **The D2C retailer** is good at fixing things fast, but its AI makes things up, doesn't say it's AI, and 45% of its AI budget is AR and AI photography.
- **Across all three: 45% of the AI budget goes to features no consumer expectation asks for, and 5% to the customer's biggest gaps.** The cheapest wins are basics: label AI, add a one-step route to a person, pass the conversation along.

## Run it

Python 3.10+, nothing to install.

```bash
python -m expectgap                          # the sample companies + docs/report.html
python -m expectgap shopper                  # 10 mystery-shopper tests to run on your own channels first
python -m expectgap audit                    # answer the 30 checks for your company → your gaps
python -m expectgap score companies/my-company.json
python -m unittest discover -s tests -t .
```

Add your AI initiatives (name, % of AI budget, which expectation it serves) to the saved JSON to run the budget check.

## Product decisions

- **Start from the customer's words, not the technology.** "Get me a person" is easier to act on than "optimise escalation logic".
- **Test before you answer.** Teams rate themselves generously. The mystery-shopper test makes them try their own channel first.
- **Segments change the answer.** The same chatbot is fine for AI-native customers and a failure for cautious ones. One AI strategy for every customer is usually wrong.
- **Follow the money.** A gap score alone gets nodded at. Showing that 40–50% of the AI budget serves no customer expectation changes a roadmap.
- **Simple on purpose.** 30 checks, one number, three fixes. A leadership team can do it in a 45-minute meeting.

## Limits

- The evidence comes from vendor and analyst surveys (Salesforce sells AI agents; Gartner's survey is from Dec 2023). Treat it as direction, then run your own customer research.
- Segment weights are my assumptions, anchored where the sources split by age. Change them for your market (for example, India vs the US).
- The companies are synthetic, built to show typical patterns.

## Next steps

- Replace self-assessment with automated mystery shopping: an AI agent that runs the 10 tests against a company's real chat and website and scores them.
- Weight importance from your own customer survey or complaint data instead of assumptions.
- Track the index quarterly next to NPS and cost per contact to show the link.
- Add an "agent-readiness" test that checks how an AI shopping assistant describes your products.

## Interview angles

- **Customer insight:** turning survey evidence into concrete, testable product requirements.
- **Prioritisation:** importance × gap, by segment, with a fix-first list.
- **Strategy:** calling out AI theatre with a budget number, and redirecting spend to what customers value.

---
*Companies are synthetic. Consumer statistics are cited with their source and survey date.*
