# UPI Drop Detective: find why payment success rate fell

> "UPI success rate dropped 8% yesterday. Find out why." This tool answers that question in under two seconds: it ranks the real root causes, separates them from symptoms and harmless traffic shifts, and writes the incident brief.

![UPI Drop Detective report](docs/report.png)

## The problem

When a payments success rate drops, the first hour of the war room usually goes like this: one person slices by bank, another by app, a third by error code, and everyone posts a different chart. Three traps catch teams again and again:

1. **Symptoms that look like causes.** "Android is down 7 pp!" Android is 82% of traffic, so it will always mirror the average. That's not a cause.
2. **Two incidents at once.** A big outage hides a smaller one, so the team fixes the first, declares victory, and the number still doesn't recover.
3. **Mix shift mistaken for failure.** A festival sale pushes more small merchant payments, which decline more for low balance. The success rate falls even though nothing is broken.

## Why it matters

UPI handles billions of transactions a month. At that scale a 1 pp drop for one evening is tens of thousands of failed payments, angry customers and merchants, and a regulator asking questions. Finding the cause in minutes instead of hours is the most valuable thing an incident manager does. I ran incident management for a ~40M card platform, and this is the tool I wanted at 2 a.m.

## How it works

1. **Baseline vs. incident day.** Compare success rate overall and per segment across five dimensions: payer bank, app version, transaction type, OS and app.
2. **Lost payments per segment.** For each segment, `today's volume × (baseline rate − today's rate)` is the number of payments it lost.
3. **Rank by concentration, not size.** A segment's score is weighted by how much more its rate fell than the overall rate. "Android" mirrors the average and scores low. "Zippy 7.4.0" fell 25 pp and scores high.
4. **Peel and repeat.** Remove the top cause's traffic and look again, so a second, smaller incident isn't hidden behind the first.
5. **When did it break?** Hour-by-hour rates for each cause show whether it's time-driven (a bank outage in the evening peak) or release-driven (broken all day).
6. **Separate what ops owns.** Business declines (wrong PIN, insufficient funds) are excluded from the *technical* success rate, and the traffic-mix effect is quantified separately.
7. **Write the brief.** A template brief by default, or `--llm` to have Claude write it. Claude gets only the computed facts as JSON and is told not to invent numbers.

## Sample output

Synthetic data: 120,000 transactions over two days, with two hidden incidents and one harmless mix shift.

```text
$ python -m detective

# Incident brief: UPI success rate, 2026-12-13

Headline: success rate fell from 93.84% to 87.0% (6.8 pp, 7.3% relative),
about 4,101 extra failed payments worth ~₹2,132,493.

## Root causes, ranked
1. Zippy 7.4.0 (app version): 50% of the drop. Success 93.8% → 68.8%, mostly XY
   (Malformed request from payer app), across the whole day (not time-driven).
2. Deccan Bank (payer bank): 43% of the drop. Success 93.7% → 76.3%, mostly U68
   (Remitter bank response timeout), worst 18:00-23:00.

## Not a failure
- Traffic shifted toward merchant payments (festival sale). That mix change alone moved
  the success rate by -0.53 pp. Nothing is broken there.

## Actions
- Halt the Zippy 7.4.0 rollout and roll back; add a canary gate on success rate per version.
- Open a P1 with Deccan Bank and NPCI; ask for core-banking health in the bad window.
- Add an alert: success rate per bank and per app version, 15-minute window.
```

Both hidden causes are found, in the right order, with the right error code and time window. Notice in the table at the bottom of the report that "P2M" shows 59% of the drop on a naive slice. That's the trap the concentration ranking avoids.

## Run it

Python 3.10+, no packages to install.

```bash
python -m detective                 # analyse, print the brief, write docs/report.html
python -m detective --llm           # optional: Claude writes the brief (set ANTHROPIC_API_KEY)
python -m unittest discover -s tests -t .
```

All banks and apps are fictional. `data/sample_transactions.csv` holds 500 sample rows; the full dataset is generated from a fixed seed on every run.

## Product decisions worth talking about

- **The metric you alert on matters.** Raw success rate punishes you for customers typing the wrong PIN. Technical success rate is what ops can fix; report both.
- **LLM for the narrative, not the numbers.** The root cause analysis is deterministic and testable. The LLM only turns verified facts into prose for executives, which keeps hallucination risk out of the numbers.
- **Prevent, don't just detect.** The most valuable action in the brief is the canary gate: a release that drops success rate for its version stops rolling out on its own.

## What I'd build next

- Streaming mode: 15-minute windows compared with the same hour last week, paging on a drop.
- Two-dimension combinations (bank × app) with a minimum-volume guard.
- A Slack bot that posts the brief into the incident channel as soon as an alert fires.

---

Part of [My-Projects](../README.md): fintech + AI builds, two a day.
