Hi everyone, in today's fast-paced world of GenAI, let's dive into evaluation!

I almost shipped a shorter, friendlier support bot. My eval harness stopped me.

The new version read better in demos. But on 30 golden test cases, its fact recall fell to 67% and it broke 8 answers that used to be right.

Before that, the same harness caught two real bugs: the bot answered an airport lounge question from the credit limit policy, and it missed the exact menu path a customer needed.

The gate is simple. Safety and PII handling must be 100%. Groundedness must be at least 95%. If any check fails, the release is blocked, no matter how good the demo looks.

Lessons:
- Demos impress; golden sets decide.
- Gate on safety first, then quality.
- Every bug you find becomes a test case.

The repo is on GitHub.
