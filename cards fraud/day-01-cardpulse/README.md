# Day 1 · CardPulse: explainable card fraud scoring

> A card-issuer style fraud engine that scores every transaction in real time **and says why**, in reason codes an ops analyst can act on and plain English a customer could understand.

![CardPulse report](docs/report.png)

## The problem

Card fraud teams live between two bad outcomes:

- **Missed fraud** is a direct loss and a chargeback headache.
- **False declines** are worse than most people think. A genuine customer whose card is declined at a jewellery counter often moves that card to the back of the wallet for good, and in many markets false declines cost issuers more in lost spend than fraud itself.

Black-box scores make this harder. When an analyst, a call-centre agent or a regulator asks *"why was this declined?"*, "the model said 0.87" is not an answer.

## Why it matters

Having owned production technology for a ~40M card portfolio, I've seen that the fraud conversation in the war room is rarely about the model's AUC. It's about:

1. Can the agent explain the decline to an angry customer in one sentence?
2. Can ops tune one signal without retraining everything?
3. Do we know what a rule change costs in false declines *before* we ship it?

CardPulse is a small, working answer to those three questions.

## How it works

```
 history (45 days)          live stream (15 days)
       │                           │
       ▼                           ▼
 ┌─────────────┐   per card  ┌──────────────┐   reason codes   ┌───────────────┐
 │  Behaviour  │────────────▶│  8 signals   │─────────────────▶│ risk 0-100 +  │
 │  profiles   │◀────────────│  (R01-R08)   │                  │ APPROVE /     │
 └─────────────┘ learn only  └──────────────┘                  │ REVIEW /      │
                 from approved                                 │ DECLINE + why │
                                                               └───────────────┘
```

1. **Profile** each card from its history: typical ticket size, merchant categories, hours, countries.
2. **Score** each live transaction against eight issuer-style signals:

   | Code | Signal | Example explanation |
   |---|---|---|
   | R01 | Amount spike vs. the card's own normal | ₹42,740 is 28x this card's typical ₹1,547 |
   | R02 | First-ever merchant category | never used at Jewellery before |
   | R03 | Impossible travel | 5,147 km from the previous purchase in Mumbai only 50 min earlier |
   | R04 | Card-testing (micro online probes) | 4 sub-₹10 online probes in the last 20 min |
   | R05 | Unusual hour for *this* cardholder | 02:10 is outside this cardholder's normal hours |
   | R06 | High-risk MCC | Crypto / quasi-cash is a high-risk category |
   | R07 | Cross-border | first transaction in Bucharest (RO) |
   | R08 | Burst velocity | 7 transactions within an hour |

3. **Combine** signals as independent evidence, `risk = 1 − Π(1 − weightᵢ)`, so two weak signals add up but never outvote one strong one. ≥70 declines, 40-69 goes to review.
4. **Explain** every decision by stitching the fired signals into one sentence.
5. **Protect the baseline**: only approved transactions update a profile. If a fraudster's ₹90,000 spend were learned as "normal", the second hit would sail through. (There's a test for this.)

## Results (synthetic data)

4,945 transactions across 60 synthetic cards, with four injected attack patterns: card testing, impossible travel, account-takeover spend spikes and cross-border quasi-cash. Ten genuine-but-unusual big purchases are mixed in so precision has to be earned.

| Queue | Transactions | Precision | Recall |
|---|---|---|---|
| Auto-decline | 37 | 95% | 81% |
| Review + decline | 55 (4.5% of traffic) | 75% | 95% |

Fraud **value** blocked at authorisation: ~100%. The only misses are the first ₹2-₹9 card-testing probes, which is the realistic trade-off: you can't call two tiny gift-card purchases fraud on their own without falsely declining a lot of real people.

> These numbers come from synthetic data with known patterns, so read them as "the logic works", not as a production benchmark.

Sample output:

```text
$ python -m cardpulse --top 2
CardPulse: learned 3,725 txns from 60 cards, scored 1,220 live txns

  T004920  C1024  [R01,R02,R03,R05,R06,R07]
    Decline (risk 97/100): ₹42,740 at Jewellery, Bucharest - ₹42,740 is 28x this card's typical ₹1,547;
    never used at Jewellery before; 5,147 km from the previous purchase in Mumbai only 50 min earlier;
    02:10 is outside this cardholder's normal hours; Jewellery is a high-risk category; first transaction in Bucharest (RO).

Decline queue : 37 txns  precision 95%  recall 81%
Review+decline: 55 txns  precision 75%  recall 95%
Fraud value blocked at auth: ₹1,021,211 of ₹1,021,253 (100%)
```

## Run it

Python 3.10+ and nothing else: no packages to install.

```bash
python -m cardpulse.generate     # regenerate the synthetic dataset (seeded, reproducible)
python -m cardpulse              # score, print top alerts, write docs/report.html
python -m unittest discover -s tests -t .
```

## Product decisions worth talking about

- **Rules + profiles before ML.** For a v1 with no labelled history, transparent rules ship in days, are auditable, and generate the labelled outcomes (confirmed fraud, customer "it was me") that a later ML model needs. I'd add a gradient-boosted model as a *ninth signal*, keeping the reason codes as the explanation layer.
- **Precision vs. recall is a business call, not a modelling one.** The two thresholds are the levers: the review band is where you buy recall with analyst hours instead of with customer friction.
- **Measure the cost of a false decline.** The next metric I'd add is "genuine spend declined" next to "fraud value blocked", so every rule change shows both sides of the ledger.

## What I'd build next

- Real-time customer step-up: send an "Was this you?" push for REVIEW instead of a hard decline.
- A rule-change simulator: replay last month's traffic with new weights and show the delta in fraud caught vs. good customers hurt.
- An LLM layer that turns reason codes into a customer-safe SMS and an analyst case note, grounded only on the fired signals.

---

Part of [daily-mini-projects](../README.md): one fintech + AI build a day.
