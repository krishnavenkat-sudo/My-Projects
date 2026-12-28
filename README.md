# HookForge: an AI agent that writes the first line of your post, and refuses to make things up

> On LinkedIn, X or a reel, people decide in the first line whether to read on. Most of us waste it on *"Excited to share…"*. HookForge reads your draft, writes a dozen hooks in different patterns, grades each one for the platform, fixes the weakest part, and keeps going until it has three strong, different options. Any hook that claims a number, name or superlative your draft doesn't contain is refused.

![HookForge report](docs/report.png)

## The real problem

- **The first line is the whole funnel.** LinkedIn shows roughly the first two lines before "…see more"; a reel has about three seconds; X shows one line in a busy feed. If that line doesn't earn the click, the rest of the post is never read.
- **People default to filler.** "Thrilled to announce", "In today's fast-paced world", "Let's dive in". The four sample drafts in this repo open this way, and they score 45 to 52 out of 100.
- **AI writers fix the filler and add a new problem: invented facts.** Ask a model for a "viral hook" and you get *"90% of AI chatbots fail in production"*, a number nobody measured. For a professional, one made-up stat costs more credibility than a dull post.

So the goal isn't the *most clickable* line. It's the most clickable line that is **still true**.

## How the agent works

```text
 draft ──► READ ──► WRITE ──► GRADE ──► FIX the weakest part ──► GRADE ──► … ──► PICK 3 per platform
           facts    patterns   per        (one tool per weakness)          stop: 3 hooks ≥ 80
                    + Claude   platform                                    or 3 rounds
                       │
                       └──► FACT GATE: refuse anything the draft doesn't say
```

1. **Read.** Pull out the raw material: sentences with numbers (ranked by how striking they are: ₹, %, crore), sentences with a turn in them ("but", "not", "only", "the real cause"), short setup-and-twist pairs, and the lessons.
2. **Write.** Templates turn that material into candidates in 7 patterns: stat, stat + turn, contrarian, setup + twist, one-liner lesson, list, and a rewrite of your own opener. With `--llm`, Claude writes 8 more.
3. **Grade, per platform.** A transparent rubric, out of 100:

   | Criterion | Points | What earns them |
   |---|---|---|
   | Specific | 25 | A real number and a named thing |
   | Curiosity | 25 | An open loop: a question, a turn, "here's why", without giving everything away |
   | Length fit | 20 | LinkedIn 8–20 words, X 6–16, reel 5–11 (spoken in 3 seconds) |
   | Clarity | 15 | No jargon, no acronym soup |
   | Fresh | 15 | No clichés ("excited to share", "journey", "let's dive") |

   A sentence fragment ("With 43%.") multiplies the score by 0.6, because it reads as broken.
4. **Fact gate.** Every number in the hook must appear in the draft. Every capitalised name must appear in the draft. Hype words ("biggest", "never", "10x", "nobody", "in history") are refused unless the draft says them. A refused hook is never shown, however well it scores. *This is the same guardrail as the [support copilot](../card-support-ai-copilot)'s ungrounded-number check, applied to marketing copy.*
5. **Fix the weakest part.** For each hook under 80, the agent finds the criterion losing the most points and calls the tool for it: `drop_cliches`, `lead_with_stat`, `open_loop`, `shorten` or `plain_words`. If that tool can't help, it tries the next weakest. A fix is kept only if the new version scores higher **and** passes the gate.
6. **Pick.** The top three per platform, from different patterns and not near-duplicates, so you get real options, not three versions of one line.

Every step is logged, so you can see *why* a hook won (the report has the full agent trace).

## Sample output

```text
$ python -m hookforge samples/mulenet.md
━━ mulenet.md
  Your opener (48/100): Excited to share my latest weekend project on mule account detection!
    problems: cliché "excited to share"
  LINKEDIN
    1. (92) What if you had one hour to stop ₹22,495 crore of fraud?   [question, by simulated LLM]
    2. (91) Indians lost ₹22,495 crore to cyber fraud in 2025. Most of that money did not vanish at once. Here's the breakdown.
    3. (90) By the median complaint time of 22 hours, only 69% was left.   [contrarian]
  REEL
    1. (90) What if you had one hour to stop ₹22,495 crore of fraud?
    2. (88) By the median complaint time of 22 hours, only 69% was left.
    3. (88) After 72 hours, just 12%. Here's why.
  Refused by the fact gate:
    ✗ Banks lose ₹50,000 crore a year to mule accounts and nobody is talking about it.
      number ₹50,000 is not in the draft
    ✗ RBI called it the biggest fraud wave in history. I built a fix in a weekend.
      "biggest" is a claim the draft does not make
  Agent: 20 hooks written, 1 fix round(s).
```

Across the four sample drafts, the average LinkedIn hook score goes from **48** (the author's opener) to **90** (the agent's best), and 5 invented-fact hooks are refused.

The samples are real post drafts about projects in this portfolio. Offline, an "over-eager AI writer" is **simulated** from `samples/overeager-writer.json` so you can see the gate work without an API key. Some of its hooks are good (and win), some invent facts (and are refused).

## Run it

Python 3.10+, nothing to install.

```bash
python -m hookforge                          # all samples + docs/report.html
python -m hookforge my-post.md --platform linkedin
python -m unittest discover -s tests -t .

# optional: Claude as a second writer (same grader, same fact gate)
pip install anthropic
ant auth login        # or set ANTHROPIC_API_KEY
python -m hookforge my-post.md --llm
```

## Product decisions

- **Truth is a gate, not a weight.** A score for "groundedness" would let a brilliant fake hook outrank a good true one. A gate can't be outvoted.
- **Rules grade; models write.** Claude writes better sentences than templates. But a grader that is also an LLM can be charmed by its own style, and its scores move between runs. A rubric anyone can read keeps the agent's choices explainable and testable (7 unit tests).
- **One tool per weakness.** The agent fixes what scores worst, one change at a time, and keeps a fix only if it helps. That makes the trace readable: "curiosity was weakest → open_loop: 76 → 88".
- **Stop early.** Three hooks at 80+ per platform and it stops. More rounds means more near-duplicates, not better hooks.
- **Give options, not an answer.** The author knows their voice. Three different patterns let them choose; the score explains the trade-off.
- **Per platform.** A 20-word hook is fine on LinkedIn and too long to say in the first three seconds of a reel.

## What the rules can't do (honest limits)

- They prefer numbers. *"Everyone blamed the bank. The real cause was an app update."* is a great hook with no number, and the rubric under-scores it. That's what the Claude writer and, later, real engagement data are for.
- The gate checks numbers, names and hype words. It won't catch a new claim in plain words ("twice", "my first"), so the author still reads before posting.
- Template hooks can be clunky. They're the floor the agent improves on, not the ceiling.

## Next steps

- **Learn from real results.** Post two hooks as an A/B (or as first comment vs post), log impressions → "see more" clicks, and fit the rubric weights to that data instead of my priors.
- **Voice profile.** Learn the author's past top posts so hooks sound like them.
- **Claude as critic, not just writer.** Let Claude explain *why* a hook is weak, while the rubric and gate stay the judge.
- **Body ↔ hook check.** Make sure the post actually pays off the promise in the hook (no bait-and-switch).

## Interview angles

- **P7 / T7, AI product with guardrails:** agent design trade-offs: what the model does (write), what code does (grade, gate, stop), and why.
- **T6, evaluating AI output:** a readable rubric plus a hard gate, with tests, instead of "the model said it's good".
- **Metrics:** the first line is the top of the content funnel; the success metric is "see more" rate, and the next step says how to measure it.
- **Responsible AI:** "most clickable" vs "most clickable that is still true", made into a hard constraint.

---
*Sample drafts are about the author's own portfolio projects. The "over-eager writer" outputs are simulated.*
