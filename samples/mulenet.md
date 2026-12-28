Excited to share my latest weekend project on mule account detection!

Indians lost ₹22,495 crore to cyber fraud in 2025. Most of that money did not vanish at once. It hopped through mule accounts in minutes, then sat waiting to be cashed out.

I built MuleNet to test one idea: freezing money is a race against the clock. In my simulation, 100% of the stolen money was still freezable one hour after the fraud. By the median complaint time of 22 hours, only 69% was left. After 72 hours, just 12%.

The detector does not look at one account at a time. It links accounts that share a phone and pass money along, so one alert freezes the whole ring. It caught all 13 mule accounts, including 3 that had gone quiet.

Lessons:
- Speed beats model accuracy here.
- Look for rings, not single accounts.
- Legit look-alikes, like trip organisers, need review, not a freeze.

Code and synthetic data are on GitHub.
