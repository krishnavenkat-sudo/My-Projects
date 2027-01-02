# Autonomy Dial: how much should an AI agent do on its own, process by process?

> Every enterprise is asking "which processes should we give to AI agents?" The better question is **"how much autonomy should the agent get in each one?"** Autonomy Dial works out the cost per case at five levels, from *human only* to *full autonomy*, **including the errors nobody catches**. It then recommends the level your pilot evidence can actually support, and tells you how many more pilot cases would unlock the next one.

![Autonomy Dial report](docs/report.png)

## The real problem

- Gartner predicts **over 40% of agentic AI projects will be cancelled by the end of 2027** because of rising costs, unclear business value or weak risk controls. It also expects **15% of day-to-day work decisions** to be made autonomously by agents by 2028 ([Gartner, June 2025](https://www.gartner.com/en/newsroom/press-releases/2025-06-25-gartner-predicts-over-40-percent-of-agentic-ai-projects-will-be-canceled-by-end-of-2027)).
- Among US companies already piloting agents, only **15%** have scaled them; **70%** don't feel they can trust and govern agents yet, and **67%** say integration is too costly ([Deloitte, Aug 2026](https://www.deloitte.com/us/en/about/press-room/deloitte-survey-examines-ai-readiness-agentic-ai-success.html)).

Projects fail in two opposite ways. Some go **too autonomous too soon**: a 95%-accurate agent sounds great until the 5% are NDA clauses that cost ₹2 lakh each. Others **never leave the pilot**, because nobody can say when the evidence is good enough. Both come from treating autonomy as yes/no instead of a dial.

## The dial

| Level | Who does what | What it costs |
|---|---|---|
| 0 Human only | A person does the work | Wages + the person's own mistakes |
| 1 Assist | The agent drafts; the person does the work ~35% faster | Less wage time + agent runs + platform |
| 2 Approve each | The agent does the work; a person reviews every case | Review time (~¼ of the work) + fixing the errors caught |
| 3 Spot-check | A person reviews what the agent flags as unsure, plus a 10% random sample | Less review, but more errors get through |
| 4 Full autonomy | Nobody checks before it counts | Agent + platform + **every error** |

**Cost per case = people time + agent runs + platform cost + (chance an error gets through × what one error costs).**
A level is only allowed if errors getting through stay within a **risk cap**: the human error rate for regulated processes, 1.5× for the rest.

## Autonomy is earned with evidence

A pilot of 200 cases with 198 right doesn't prove 99% accuracy. Autonomy Dial treats accuracy as **uncertain** (a Beta distribution from the pilot's right and wrong counts), runs **4,000 simulations**, and recommends the cheapest level that:

- stays within the risk cap in **at least 90%** of simulations, and
- saves money compared with human only in **at least 80%**.

If the pilot *looks* good enough for more, it says how many pilot cases at the same accuracy would unlock the next level, and how many months of real volume that takes.

## Results: nine enterprise processes (synthetic)

```text
$ python -m autonomy
  process                                     pilot    recommended     value / year (P10–P90)
  Invoice matching (accounts payable)      388/400    Approve each  ₹1.5 cr (₹1.4 cr–₹1.5 cr)
  Customer email triage and reply          470/500      Spot-check  ₹1.1 cr (₹97.1L–₹1.1 cr)
  KYC document check                       291/300    Approve each  ₹2.1 cr (₹1.8 cr–₹2.4 cr)
  IT helpdesk: access and password resets  198/200      Spot-check  ₹60.7L   pilot alone says Full autonomy;
                                                                             Full autonomy after ~1,500 pilot cases
  Sales account research briefs             74/80       Spot-check  ₹66.4L   pilot alone says Full autonomy
  NDA clause review                         57/60     Approve each  ₹1.8 cr
  Expense report audit                     582/600    Approve each  ₹1.4 cr
  Marketing copy localisation               48/50       Spot-check  ₹44.7L
  Board-pack preparation                     7/8        Human only  keep it human   (Approve each needs ~5,000
                                                                             pilot cases = 499 months of volume)

  Evidence-based plan: ₹9.6 cr a year (median).
  'Full autonomy everywhere': −₹2.9 cr a year, and it loses money on: KYC document check, NDA clause review, Board-pack preparation.
```

What this shows:

1. **"Full autonomy everywhere" loses ₹2.9 crore a year; the dial makes ₹9.6 crore.** The difference is entirely the cost of errors nobody catches.
2. **A person approving each case is often the best answer.** In 4 of 9 processes it's the cheapest safe level. The agent still does ~75% of the work, and the reviewer catches what matters.
3. **High accuracy isn't enough when errors are expensive.** NDA review at 95% accuracy: full autonomy costs ₹10,415 per NDA against ₹5,875 for a lawyer alone; approve-each costs ₹1,968.
4. **Small pilots hold autonomy back, correctly.** IT resets look ready for full autonomy at 198/200, but the evidence isn't there until ~1,500 cases. That's a pilot plan with a clear exit criterion, not an open-ended pilot.
5. **Low-volume work may never pay back.** Board packs (10 a month) can't cover the platform cost and will never produce enough evidence. Keep them human.

## Run it

Python 3.10+, nothing to install.

```bash
python -m autonomy                     # all processes + docs/report.html
python -m autonomy --process nda       # cost at every level for one process
python -m unittest discover -s tests -t .
```

Edit `autonomy/processes.py` with your own volumes, minutes per case, wage rates, error costs, agent cost per run and pilot results.

## Product decisions

- **Count the error cost, always.** Most agent business cases count hours saved and ignore the errors that get through. A cost model without an error term will always say "go fully autonomous".
- **A dial, not a switch.** Five levels let most processes capture most of the value with a person still on the decisions that matter.
- **Autonomy is earned with evidence, not granted by a demo.** The 90% / 80% confidence rule turns "is the pilot good enough?" into a number, and into an exit criterion for the pilot.
- **The risk cap comes from the business, not from the model.** Regulated work may not let more errors through than people do today.
- **Show the downside.** The "full autonomy everywhere" bar is there to stop that conversation early.

## Limits and assumptions

- Review speed (¼ of the work), reviewer catch rate (90%) and the agent's ability to flag its own errors (60%) are assumptions. Measure them in your pilot; they move the answer.
- Errors are treated as independent and equal in cost. Real errors cluster (one bad template breaks many cases).
- All processes, costs and pilot results are synthetic.

## Next steps

- Use real pilot logs to measure review time, catch rate and the agent's self-flagging instead of assuming them.
- Re-run monthly: as the case count grows, the dial moves up on its own when the evidence allows.
- Add drift: if live accuracy drops, the dial moves back down automatically.
- Add an error-severity mix (most errors are small, a few are very expensive).

## Interview angles

- **Business case:** unit economics per case, with the error cost most teams forget.
- **Risk and governance:** a risk cap set by the business, and autonomy earned with statistical evidence.
- **Product strategy:** why "human approves each case" is often the best v1, and what unlocks v2.

---
*All processes, costs and pilot results are synthetic, in ₹.*
