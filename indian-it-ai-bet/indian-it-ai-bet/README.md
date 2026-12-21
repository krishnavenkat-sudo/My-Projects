# The Indian IT Bet: what happens to a headcount × rate business when agents do the work

> "Buying Indian IT today is a bet against AI." That was the provocation on the India slide of Paras Chopra's talk [*What the hell just happened in AI?*](https://paraschopra.github.io/what-the-hell-happened-in-ai-2026/what-the-hell-just-happened-in-ai.html#40) (Bengaluru, December 2026). This project turns the claim into a model you can argue with: a synthetic IT-services P&L, three AI adoption scenarios and three ways of getting paid, and one number that says **how much AI you are betting against** when you own the stock.

![The Indian IT bet report](docs/report.png)

## The problem

According to the talk (citing Business Today and Moneylife), 2026 was a whiplash year for Indian IT stocks. In February, new agent plugins that automate legal, sales, marketing and data work knocked almost 6% off the Nifty IT index in a day, and a later wave wiped about ₹1 lakh crore off the big five in a morning. By 7 December the sector was up as much as 5% in a day, as brokerages started calling these firms partners in enterprise AI adoption.

Both moves can't be right. The disagreement is really about one thing: the business model is **skilled execution sold by the hour, headcount × billing rate**. If agents keep getting better at execution, the hours shrink. So the useful question isn't "is AI good or bad for Indian IT?", it's:

- How much of today's work has to move to agents before growth breaks?
- Which way of pricing survives, and by how much?
- What would the hopeful version, India as the world's **verifier and deployer** of AI rather than its coder, actually need to be worth?

## Why it matters

I spent 16 years on the delivery side of bank technology, where work is planned, staffed and billed as people × months × rate. I then spent 5+ years building AI products, where the same work increasingly comes from a model. This sits right on that seam: it's a product-strategy question (pricing model, what to sell next) disguised as a stock-market one, and it's the question every services firm, captive centre and bank technology team in India is living through.

## How it works

1. **A synthetic firm** (`data/firm.json`): $25B revenue, ~672k people, 24% operating margin, seven service lines. Each line has a share of revenue, an hourly rate and an **exposure**: the share of its hours an agent could do at full adoption.

   | Service line | Share | Rate | Exposure |
   |---|---|---|---|
   | Application maintenance | 28% | $26/h | 60% |
   | Testing and QA | 10% | $24/h | 70% |
   | Application development | 20% | $32/h | 45% |
   | Infrastructure and cloud ops | 15% | $28/h | 40% |
   | Business process ops | 12% | $18/h | 65% |
   | Consulting and architecture | 8% | $60/h | 15% |
   | Data and AI engineering | 7% | $40/h | 25% |

   Weighted by hours, agents could do **53%** of today's work at full adoption.

2. **Three adoption scenarios**, each an S-curve from FY2026 to FY2031: *AI disappoints* (agents do 11% of the work by FY2031), *slow, messy adoption* (27%), *agents get good fast* (46%).

3. **Three ways of getting paid:**
   - **Headcount × rate (today).** Every hour an agent does is an hour nobody bills. The client keeps the whole saving.
   - **Outcome pricing.** The firm is paid per unit of work, passes 60% of the saving to the client, keeps the rest and pays for agent compute.
   - **Outcome + verifier pivot.** Outcome pricing, plus a new line selling the deployment, integration and verification of agents, at 20% of the value of the work automated, ramping over three years, with reskilling costs.

4. **Demand responds a little to price.** Cheaper work means clients buy more of it (elasticity 0.3), so volume falls by less than the work automated. Without AI, demand grows 8% a year.

5. **The bet.** The model sweeps adoption from zero to full and finds where each pricing model's revenue growth falls below the growth the share price assumes (**6% a year** by default, an assumption you set with `--hurdle`).

6. **A sensitivity pass** on FY2031 operating profit, so you can see which assumption the answer really depends on.

## Sample output

```text
$ python -m itbet
Synthetic IT-services firm, FY2026: $25.0B revenue, 672k people, 24% operating margin
Agents could do 53% of today's hours at full adoption. Pre-AI demand growth 8%/yr. Priced-in growth 6%/yr.

  Scenario              Pricing model                FY2031 rev   CAGR  Margin   People  Never hired
  AI disappoints        Headcount x rate (today)         $34.1B  6.4%✓    26%     913k          75k
  AI disappoints        Outcome pricing                  $35.2B  7.1%✓    29%     900k          88k
  AI disappoints        Outcome + verifier pivot         $35.9B  7.5%✓    29%     912k          75k
                        (agents do 11% of the work by FY2031)

  Slow, messy adoption  Headcount x rate (today)         $30.1B  3.8%✗    24%     795k         193k
  Slow, messy adoption  Outcome pricing                  $32.8B  5.6%✗    33%     763k         225k
  Slow, messy adoption  Outcome + verifier pivot         $34.7B  6.8%✓    33%     795k         193k
                        (agents do 27% of the work by FY2031)

  Agents get good fast  Headcount x rate (today)         $24.9B -0.1%✗    22%     645k         343k
  Agents get good fast  Outcome pricing                  $29.9B  3.7%✗    38%     592k         395k
  Agents get good fast  Outcome + verifier pivot         $33.3B  5.9%✗    38%     649k         339k
                        (agents do 46% of the work by FY2031)

The bet you're making at 6% priced-in growth
  Headcount x rate (today)     works only if agents do less than 13% of today's work by FY2031
  Outcome pricing              works only if agents do less than 22% of today's work by FY2031
  Outcome + verifier pivot     works only if agents do less than 44% of today's work by FY2031

What moves FY2031 operating profit most (Slow, messy adoption, outcome + verifier pivot)
  Pre-AI demand growth (5% to 11%)                               $  9.5B to $ 13.6B  (base $11.4B)
  Share of savings given to clients (80% to 40%)                 $  9.7B to $ 13.0B  (base $11.4B)
  Demand response to cheaper work (0 to 0.6)                     $ 10.7B to $ 12.2B  (base $11.4B)
  Task exposure to agents (-30% to +30%)                         $ 10.9B to $ 12.0B  (base $11.4B)
  Verification fees, share of automated value (10% to 30%)       $ 11.0B to $ 11.8B  (base $11.4B)
  Agent compute cost per hour ($6 to $0.5)                       $ 11.2B to $ 11.5B  (base $11.4B)
```

**The headline:** at today's pricing model, owning the stock is a bet that agents do **less than 13% of today's work by FY2031**. Moving to outcome pricing roughly doubles the AI the firm can absorb (22%). Only the verifier pivot survives the "slow, messy" scenario, and even it misses the hurdle in the fast one.

Two things the table shows that the headline doesn't:

- **Margins and revenue tell different stories.** Under outcome pricing the firm earns *less* revenue but a *higher* margin (38% in the fast scenario), because it keeps part of every saving. A firm that switches pricing early can shrink its top line and grow its profit.
- **The job loss is invisible.** In every scenario, headcount still grows or barely dips. The damage is the **"never hired"** column: 190k to 340k people the firm would have hired at pre-AI growth. That's the "missing first rung" from the next slide of the talk, at one company.

## Run it

Python 3.10+, standard library only.

```bash
python -m itbet                    # prints the analysis, writes docs/report.html
python -m itbet --hurdle 0.04      # what if the market only prices in 4% growth?
python -m itbet --data my_firm.json  # your own firm, lines and scenarios
python -m unittest discover -s tests -t .
```

Open `docs/report.html` for the interactive version (hover any point for the numbers).

## Product decisions worth talking about

- **Pricing is the strategy.** Headcount × rate makes the firm's interest the opposite of the client's: every productivity gain is lost revenue. Outcome pricing aligns them, but moves delivery risk onto the firm. That's the real reason the shift is slow, not a lack of AI skills.
- **Sell the saving before the client takes it.** In the T&M model, the client captures 100% of the agent saving. Proposing outcome pricing proactively, at a 60% pass-through, beats having the client demand a rate cut later.
- **"Verifier of the world" is a product, not a slogan.** It needs a defined offer (agent deployment, evals, audit, liability), a price, and people trained for it. The model says it's worth a lot, *if* the firm captures even 20% of the value it automates.
- **The answer depends most on things nobody controls.** The sensitivity pass shows pre-AI demand growth and how much of the saving clients claw back matter more than compute costs or even exposure. Those are the numbers to watch in quarterly results.

## Limits

- All data is synthetic. It isn't any real company, and it isn't investment advice.
- Constant prices: no wage or rate inflation, no currency.
- One firm in isolation: no competitor price war, no clients building in-house.
- The 6% hurdle is a stand-in for "what the share price assumes", not derived from real valuations.

## What I'd build next

- A reverse-DCF step: take a real P/E and derive the growth it implies, instead of a fixed hurdle.
- Competitive pass-through: when one firm moves to outcome pricing, others are forced to follow, and the saving the firm keeps shrinks.
- Map exposure from real task data (for example, O*NET-style task lists for a support engineer or a tester) instead of one number per line.
- Track the leading indicators each quarter: fresher hiring, revenue per employee, share of fixed-price contracts.

---

Part of [My-Projects](../README.md): fintech + AI builds. Built from slide 40 of *What the hell just happened in AI?*.
