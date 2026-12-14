# Incident brief: UPI success rate, 2026-12-13

**Headline:** success rate fell from 93.84% to 87.0% (6.8 pp, 7.3% relative), about 4,101 extra failed payments worth ~₹2,132,493.

## Root causes, ranked
1. **Zippy 7.4.0** (app version): 50% of the drop. Success 93.8% → 68.8%, mostly XY (Malformed request from payer app), across the whole day (not time-driven).
2. **Deccan Bank** (payer bank): 43% of the drop. Success 93.7% → 76.3%, mostly U68 (Remitter bank response timeout), worst 18:00-23:00.

## Not a failure
- Traffic shifted toward merchant payments (festival sale). That mix change alone moved the success rate by -0.53 pp, because small merchant payments fail more often on low balances. Nothing is broken there.
- Customer-side declines (wrong PIN, no funds) are excluded from the technical success rate, which moved 97.99% → 91.42%.

## Actions
- Halt the Zippy 7.4.0 rollout and roll back; add a canary gate on success rate per version.
- Open a P1 with Deccan Bank and NPCI; ask for core-banking health in the bad window. Consider routing advice to users and a status banner for Deccan Bank customers.
- Add an alert: success rate per bank and per app version, 15-minute window, page at a 5 pp drop vs. the same hour last week.
