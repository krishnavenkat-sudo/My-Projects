# Rewards Economics Simulator: is the rewards program earning its cost?

> "What's the north star metric for a credit card rewards program?" Most answers name an activity metric (points redeemed, engaged members). This simulator tests that answer: it models 10,000 cardholders under four program designs, then checks which candidate metric actually moves with value across 40 random designs. The popular answers fail.

![Rewards Economics Simulator](docs/report.png)

## The problem

Rewards are one of the biggest costs in a card P&L, and one of the easiest to get wrong:

- **Richer rewards always grow spend.** That's the headline everyone celebrates, even when the extra spend costs more than it earns.
- **Much of the cost is dead weight.** Paying bonuses to customers who would have spent anyway buys nothing.
- **Breakage hides the real cost.** Unredeemed points look like savings, until an engagement push raises the redemption rate and the bill.
- **The wrong north star rewards the wrong behaviour.** Optimise "points redeemed" and the team will happily give money away.

## Why it matters

I've worked on rewards and promotions at a ~40M card issuer and on offer economics at an EV charging network. Every rewards conversation ends at the same question from finance: *what did we get for the money?* This project makes that answerable before launch.

## How it works

1. **Four customer segments**, each with its own spend, revolving balance, churn and *sensitivity to rewards*:

   | Segment | Share | Behaviour |
   |---|---|---|
   | Transactors | 35% | High spend, pay in full, moderately reward-sensitive |
   | Revolvers | 30% | Carry balances (interest income), barely move for rewards |
   | Dormant | 20% | Low spend, high churn |
   | Points hunters | 15% | Very reward-sensitive, move spend between cards |

2. **Per-customer annual model:** spend response to the reward rate (with diminishing returns), accelerators pulling category spend onto the card, milestone "stretch" behaviour, redemption probability rising with balance size (so small balances lapse as breakage), and retention better for engaged members.
3. **P&L per design:** interchange + net interest + fees − rewards actually redeemed, plus a year-2 value from customers retained.
4. **North star test:** 40 random program designs are simulated, and six candidate metrics are correlated with 2-year value.

## Results

```text
$ python -m rewards
  Program                                      Reward %       Spend  Rewards cost     Profit   vs today  2-yr value
  A. Today: 2 pts / ₹150 flat                    0.33%   ₹232.54 Cr     ₹0.43 Cr    ₹8.33 Cr     +0.0%    ₹15.67 Cr
  B. Richer flat: 4 pts / ₹150                   0.67%   ₹278.45 Cr     ₹1.39 Cr    ₹7.99 Cr     -4.1%    ₹15.14 Cr
  C. 4x on dining & groceries, 1.5x elsewhere    0.57%   ₹286.03 Cr     ₹1.12 Cr    ₹8.39 Cr     +0.7%    ₹15.87 Cr
  D. Milestone: 10,000 bonus pts at ₹2.5L        0.33%   ₹233.91 Cr     ₹1.49 Cr    ₹7.18 Cr    -13.8%    ₹13.56 Cr

   B: spend +20%, but rewards cost x3.3: a growth headline that loses money.
   C: spend +23% at lower cost than B, because rewards are aimed at spend customers can move onto the card. Best profit.
   D: spend +0.6% only. Most bonuses go to people who'd cross ₹2.5L anyway (dead-weight cost).

  By segment, design C vs today (profit)
   Transactors          -4.8 L
   Revolvers           -16.8 L
   Dormant              -0.1 L
   Points hunters      +27.3 L

NORTH STAR TEST: which metric moves with 2-year value across 40 random program designs?
   Net margin per engaged member        correlation +0.76
   Spend per ₹1 of rewards cost         correlation +0.74
   Total card spend                     correlation -0.25
   Engaged members (earn + redeem)      correlation -0.48
   Redemption rate                      correlation -0.65
   Points issued                        correlation -0.89
```

**The north star: net margin per engaged member.** It combines the customer outcome (engaged members) with the economics (margin), so it can't be gamed by giving rewards away. Engaged members stays on the dashboard as an *input* metric, and rewards cost as % of spend as a *guardrail*.

The segment view shows the next move: design C makes its money from points hunters and loses it on revolvers, who earn richer rewards without changing behaviour. That argues for a revolver-specific design, such as interest-linked benefits, rather than one program for everyone.

## Run it

Python 3.10+, nothing to install.

```bash
python -m rewards                           # four designs, segment view, north star test, docs/report.html
python -m unittest discover -s tests -t .
```

All customers, rates and elasticities are synthetic and illustrative. The structure of the answer, not the exact numbers, is the point.

## Product decisions worth talking about

- **A north star has to move with value.** Test candidates against outcomes before adopting one. "Engaged members" sounds right and fails the test here.
- **Target the behaviour you can change.** Accelerators on categories customers can move onto your card beat paying everyone more.
- **Watch for dead weight.** A milestone set above where many customers already are pays for nothing. Set thresholds just above each segment's natural spend.
- **Breakage isn't a strategy.** If profit depends on customers forgetting their points, an engagement campaign will turn that into a loss.

## What I'd build next

- Per-segment program design: a different earn structure for revolvers, hunters and dormant customers.
- Uplift modelling from a real A/B test of a rewards change, replacing assumed elasticities.
- A redemption-catalogue optimiser: same customer-perceived value at lower cost per point.

---

Part of [My-Projects](../README.md): fintech + AI builds, two a day.
