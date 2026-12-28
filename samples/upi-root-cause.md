UPI root cause analysis using concentration-weighted segment decomposition.

UPI success rate dropped and the first dashboard pointed at Android users. But Android was just the biggest segment, not the cause.

Everyone blamed the bank. The real cause was an app update.

I built a root-cause finder that weights each segment by how concentrated the failures are, then peels off the top cause and searches again. It found two: the Zippy 7.4.0 app release, with 50% of the extra failures, and one bank's 6 pm to 11 pm window, with 43%.

Lessons:
- Big segments look guilty. Check concentration.
- Peel off one cause before hunting the next.
- Write a brief a CXO can read in 30 seconds.
