# ChargeLedger: payment retries that never double-charge

> Payment APIs time out. Sometimes the card was already charged when the timeout hits. Retry naively and you charge the driver twice; don't retry and you lose the revenue. ChargeLedger shows the safe pattern: idempotency keys, smart retries and end-of-day reconciliation, side by side with the naive one on the same day of traffic.

![ChargeLedger report](docs/report.png)

## The problem

When an EV driver unplugs, the network captures the payment. In the real world the gateway call fails in five ways, and each needs different handling:

| What happened | Example | Right move |
|---|---|---|
| Timeout **after** the charge went through | Response lost on the way back | Retry with the **same idempotency key**; the gateway replays the original result |
| Timeout before processing | Request lost | Retry with the same key, with backoff |
| Gateway unavailable | HTTP 503 | Retry with exponential backoff and jitter |
| Soft decline | Insufficient funds | **Don't hammer it.** Park it and retry next day (dunning) |
| Hard decline | Card closed or stolen | Never retry; ask the driver for another card |

The first row is what makes payments hard. From the client's side, a timeout after commit looks exactly like a timeout before commit.

## Why it matters

- **Double charges** are the fastest way to lose a customer's trust, and each becomes a support ticket, a refund and sometimes a chargeback.
- **Unpaid sessions** are pure revenue leakage. The electricity is gone either way.
- **Hammering declined cards** gets you flagged: card networks charge fees for excessive retries on declined transactions.

I've owned payment integrations for a US EV charging network and production reliability for a ~40M card platform. This is the class of bug that never shows up in a demo and always shows up in month-end reconciliation.

## How it works

1. **A deliberately flaky gateway** (`gateway.py`) charges real (simulated) money and fails in all five ways above, from a fixed random seed. Amounts are integer paise, never floats.
2. **Two clients** charge the same 4,000 sessions:
   - *Naive*: retry on any error, no idempotency key.
   - *Safe*: one idempotency key per session (`session-S01234`), retry only retryable errors with exponential backoff and jitter, park soft declines for a next-day dunning run with a new key, never retry hard declines.
3. **Resolve, don't guess.** When the safe client gives up with an unknown outcome, it looks the key up at the gateway before marking anything failed.
4. **End-of-day reconciliation** (`reconcile.py`) compares our ledger with the gateway's settlement file and classifies every break: double charged (refund it), charged but marked failed (fix the ledger) and unpaid (re-attempt or collect).

## Sample output

```text
$ python -m chargeledger
One day at a charging network: 4,000 sessions, ₹3,244,797 to collect.
Same drivers, same cards, same flaky gateway. Two ways to charge them:

                                               Naive retry      Idempotent retry
  Gateway calls                                      4,964                 4,687
  Sessions matched in reconciliation                 3,659                 3,895
  Drivers charged twice (or more)                      151                     0
  Refunds owed for double charges                 ₹133,157                    ₹0
  Charged, but our system says failed                    1                     0
  Unpaid sessions (revenue leakage)        189  (₹152,946)        105  (₹82,400)
  Same-day retries on declined cards                   367                     0
  Recovered by next-day dunning                          0                    79
```

The safe flow makes **fewer** gateway calls, charges nobody twice, and collects more, because next-day dunning recovers soft declines that same-day hammering never would.

## Run it

Python 3.10+, nothing to install.

```bash
python -m chargeledger                      # side-by-side comparison + docs/report.html
python -m unittest discover -s tests -t .   # includes a gateway that loses EVERY response
```

The key test: a gateway that charges the card and then loses every single response. With the idempotency key, the card is charged exactly once across all retries. Without it, every retry is another charge.

## Product decisions worth talking about

- **Idempotency is a product requirement, not an engineering detail.** "A driver is never charged twice for one session" belongs in the PRD with an owner and a metric.
- **The key's scope is a design decision.** One key per session for the original attempt, a *new* key for the next-day dunning attempt, because that is a genuinely new payment intent.
- **Reconciliation is the safety net, not the plan.** It catches what slips through, but if it finds double charges every day, the retry design is broken.
- **Retry policy is also a cost and compliance policy.** Backoff protects the gateway during an outage; not retrying declines protects you from network fees.

## What I'd build next

- Pre-authorisation at plug-in with capture at unplug, the common EV charging pattern, including partial captures and releasing unused holds.
- Webhook handling with deduplication by event ID and out-of-order delivery.
- A reconciliation dashboard for finance: breaks by type, ageing and auto-resolution rate.

---

Part of [My-Projects](../README.md): fintech + AI builds, two a day.
