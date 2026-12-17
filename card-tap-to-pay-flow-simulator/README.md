# Tap-to-Pay Walkthrough: what happens in the 400 ms after you tap a card

> "Walk me through what happens when a customer taps a card at a POS terminal." Most people answer with three boxes and an arrow. This is a runnable answer: five parties, real message shapes, a chip cryptogram, tokenisation, the issuer's checks, network stand-in, and who earns what on a ₹450 coffee.

![Tap-to-Pay Walkthrough report](docs/report.png)

## The problem

A card tap feels instant and simple, but behind it is a chain that spans five companies, each with its own failure modes, fees and fraud controls. Product managers in payments are expected to understand that chain well enough to reason about:

- why a transaction was declined, and by whom,
- what latency budget each party has,
- why a cloned card can't simply replay yesterday's tap,
- why "MDR" isn't one fee but a split across issuer, network and acquirer.

## Why it matters

I spent 16 years on card platforms, including production technology for a ~40M card issuer. Every product question in cards eventually lands on this flow: a decline-rate spike, a tokenisation rollout, an MDR negotiation, a stand-in incident. Being able to *show* it, not just describe it, is the point of this project.

## How it works

Five actors in `tapflow/actors.py`:

| Actor | What it does here |
|---|---|
| **Card (chip / phone)** | Presents a **token** (DPAN), never the real number; signs amount + counter + terminal randomness into an **ARQC** cryptogram |
| **Terminal** | Generates an unpredictable number; applies the **CVM rule** (in India, taps up to ₹5,000 need no PIN) |
| **Acquirer** | Builds the **ISO 8583 0100** authorisation request and routes it |
| **Network** | Routes by BIN, swaps the token for the real card number in its **vault**, and approves small amounts by **stand-in (STIP)** if the issuer is down |
| **Issuer** | Verifies the cryptogram in its HSM, checks the **counter (ATC)** moved forward (anti-replay), checks available credit, answers with **DE39** |

Six scenarios run through the flow, each showing a different control doing its job:

| Scenario | DE39 | What it demonstrates |
|---|---|---|
| ₹450 coffee | 00 | Normal tap, no PIN, ~400 ms end to end |
| ₹6,500 headphones | — | Over the no-PIN limit, so the terminal stops and asks for PIN |
| Same, PIN entered | 00 | CVM satisfied, approved |
| Fraudster replays the coffee cryptogram | 05 | The cryptogram is genuine, but the counter didn't move, so it's caught as a replay |
| ₹60,000 TV | 51 | Insufficient available credit |
| Issuer down, ₹180 snack | 00 | Network stand-in approves under its limit; issuer reconciles later |

There's also a test where an attacker changes the amount in flight: the cryptogram no longer matches and the issuer declines.

## Sample output

```text
$ python -m tapflow
WHAT HAPPENS WHEN YOU TAP: Coffee, tap and go, ₹450

   158 ms      Card → Terminal NFC: select app, read token, chip signs amount + counter (ARQC)
   189 ms  Terminal → Acquirer ISO 8583 0100 over TLS
   227 ms  Acquirer → Network  Route by BIN; acquirer adds merchant ID
   238 ms   Network → Network  Token vault: token → real card number
   273 ms   Network → Issuer   0100 with real PAN
   332 ms    Issuer → Issuer   HSM verifies cryptogram; risk + limit checks
   354 ms    Issuer → Network  0110 response, DE39=00
   366 ms   Network → Acquirer Re-tokenise, forward
   392 ms  Acquirer → Terminal Approved / declined

  The ISO 8583 authorisation request the acquirer sent:
    MTI                  0100 (authorisation request)
    DE2 PAN              489537******5678 (token)
    DE4 Amount           000000045000
    DE22 Entry mode      071 (contactless chip)
    DE55 Chip data       ARQC=3AB84E4CEEEF70F4 ATC=0001 UN=3C6DA5D7

  Next day, settlement of ₹450.00:
    Merchant receives      ₹  441.45
    Issuer (interchange)   ₹    6.75
    Network (scheme fee)   ₹    0.68
    Acquirer (margin)      ₹    1.12
```

## Run it

Python 3.10+, nothing to install.

```bash
python -m tapflow                           # timeline, ISO message, checks, money split, docs/report.html
python -m unittest discover -s tests -t .
```

## Simplifications (on purpose)

The cryptography is an HMAC stand-in, not real EMV algorithms; message fields are a representative subset of ISO 8583; latencies and fee rates are illustrative. Authorisation and clearing are shown as separate steps but not as separate message flows. The goal is the *shape* of the system: who knows what, who decides what, and where things can fail.

## Product decisions worth talking about

- **Tokenisation moves risk, not just data.** The merchant and acquirer never see the real card number, so a merchant breach leaks tokens that are useless elsewhere.
- **The no-PIN limit is a product lever.** Raising it improves checkout speed and conversion, and increases lost-card fraud exposure. Issuers and regulators set it as a trade-off.
- **Stand-in is a reliability product.** STIP keeps customers paying during issuer outages, at the cost of approving some transactions without full checks. The limit is a risk decision.
- **Latency is a shared budget.** If a 400 ms tap becomes 1,500 ms, the queue at the counter notices before any dashboard does.

## What I'd build next

- UPI vs. card side by side: the same purchase on both rails, with latency, cost and failure points.
- Decline analytics: simulate a day of taps and explain a decline-rate change by DE39 code, issuer and MCC.
- Clearing and settlement files (TC05 / IPM-style) with a reconciliation step against authorisations.

---

Part of [My-Projects](../README.md): fintech + AI builds, two a day.
