# Geofence Offer Lab: A/B test location-triggered offers, then find why redemptions are low

> Geofenced offers brought 21% more drivers back to charge, a clear win. But store partners say hardly anyone redeems. Both are true. This lab proves the lift with a proper A/B test, then traces exactly where the offers die and what fixing it is worth.

![Geofence Offer Lab report](docs/report.png)

## The problem

Location-triggered offers sit between two customers with different goals:

- The **charging network** wants drivers to come back and charge again.
- The **store partner** next to the charger wants footfall and redemptions, which is how the partnership pays for itself.

A launch can win for one and fail the other. If you only report the network's metric, the partner quietly leaves. If you only listen to the partner, you might kill a feature that works.

## Why it matters

I launched geofencing-led personalised engagement at a US EV charging network, and it grew charging users 22%. The next question from partners was predictable: *"great, but why aren't people using the offers in our store?"* This project rebuilds that situation with synthetic data and answers it with numbers rather than opinions.

## How it works

1. **Simulate a randomised experiment.** 12,000 drivers arrive at six stations. Half get a geofenced push offer, half get nothing. Each station has its own charger type (DC fast or L2), walking distance to the store and store hours.
2. **Read out the A/B test properly.** Two-proportion z-test on 14-day return-to-charge, 95% confidence interval, p-value, and a power check (how many drivers per group were needed to detect a 10% lift). All of it is stdlib Python, no stats packages.
3. **Walk the offer funnel.** Delivered → opened → walked into store → redeemed. The biggest leak is visible right away: 79% of pushes are never opened.
4. **Find where opened offers die.** Compare redemption across store-closed sends, short DC sessions and long walks.
5. **Price the fixes.** Re-run the same drivers, with the same random seed, with each fix applied cumulatively, so the difference comes from the fix and not from noise.

Four problems are hidden in the data:

| Problem | Why it happens | Fix |
|---|---|---|
| Push sent on arrival | Driver is plugging in and paying; phone goes back in the pocket | Send 10 minutes into the session |
| Offers sent when the store is closed | Geofence doesn't know store hours | Suppress outside opening hours |
| DC fast sessions are ~20 min | No time to walk over, browse and come back | "Grab & go" order-ahead offer at DC sites |
| Store 200+ m away | Too far to bother | Site-specific offer or partner choice (next step) |

## Sample output

```text
$ python -m offerlab
A/B TEST: did geofenced offers bring drivers back to charge?
  control 30.1%  vs  treatment 36.3%  -> +21% relative (95% CI +4.5 to +7.9 pp, p=5.8e-13)
  sample needed for a 10% lift: 3,746/group; we have 5,972  -> adequately powered

OFFER FUNNEL (treatment)
  Push delivered        5,544    93% of previous step
  Push opened           1,183    21% of previous step
  Walked into store       407    34% of previous step
  Redeemed                298    73% of previous step
  => only 5.0% of drivers redeem: the store partners are right

WHERE OPENED OFFERS DIE
  Store closed when offer sent        15% of opens   redeem   0%  vs 30% elsewhere
  DC fast charge (short session)      49% of opens   redeem  17%  vs 33% elsewhere
  Store > 200 m from charger          35% of opens   redeem  14%  vs 31% elsewhere

WHAT-IF (same drivers, fixes applied cumulatively)
  Today: push on arrival, all hours, all sites           redemption  5.0%    5.4 per 100 pushes
  Fix 1: send push 10 min into the session               redemption 10.7%   11.5 per 100 pushes
  Fix 2: + suppress offers when the store is closed      redemption 10.7%   13.4 per 100 pushes
  Fix 3: + DC sites get a 'grab & go' order-ahead offer  redemption 15.6%   19.6 per 100 pushes
```

Three product changes, no new incentive spend, and redemption goes from 5% to over 15%.

## Run it

Python 3.10+, nothing to install.

```bash
python -m offerlab                       # A/B readout, funnel, leaks, what-ifs, docs/report.html
python -m unittest discover -s tests -t .
```

## Product decisions worth talking about

- **Pick the primary metric before the test.** Return-to-charge is the network's metric; redemption is the partner's. Both go in the readout, one as primary and one as a guardrail, decided before launch rather than after.
- **Fix 2 doesn't raise redemption, and that's the point.** It sends 15% fewer pushes for the same redemptions. That cuts notification fatigue and opt-outs, the guardrail metric that silently kills push programs.
- **Power before you launch.** Detecting a 10% lift needed ~3,700 drivers per group. Running the test on one station for a week would have produced noise and a confident-sounding wrong answer.
- **Seed-matched what-ifs are a cheap planning tool, not proof.** The next step is to A/B test the timing fix itself, because the simulation only shows what's worth testing.

## What I'd build next

- Heterogeneous lift by driver segment (commuter vs. road-tripper) to target offers where they change behaviour.
- A multi-armed bandit choosing offer type per site instead of one fixed offer.
- Partner-facing dashboard: redemptions, attributed basket value and cost per visit, so the partnership renews itself.

---

Part of [My-Projects](../README.md): fintech + AI builds, two a day.
