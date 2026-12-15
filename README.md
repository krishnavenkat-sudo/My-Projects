# PM Interview Daily Coach

A small web app that turns a 6-week interview plan for **senior PM, Director of Product and Director of Delivery** roles into a daily coach. It opens itself every morning and evening, shows exactly what to **learn** and what to **practise** today, and drills you question by question: **you answer first, then it shows the model answer and what you missed.**

![Today view](docs/today.png)

## Why I built it

A 6-week plan with 100+ questions sits in a document and gets ignored by week two. What actually works is a coach: it tells you what to do *right now*, makes you answer before showing the answer, and brings back the questions you fumbled. This app is that coach, and it runs offline with no setup.

## What it does

| Feature | How it works |
|---|---|
| **Today, by time of day** | Picks today's date from the plan (11 Dec 2026 to 21 Jan 2027), splits it into blocks (weekday: 45 min learn before work, 75 min practise in the evening; weekend: 3 h deep study, 2 h mock, 1 h review) and highlights the block for the current time. After the plan ends it switches to the interview-season rhythm. |
| **Extra detail every day** | Each day adds plain-language "learn" notes (e.g. availability maths, A/B test traps, RAG pipeline, GxP basics), study links and a coach's tip. |
| **Practise: answer first, then get corrected** | 1) structure hint if you're stuck, 2) you type or speak your answer (🎤 dictation in Chrome) with a timer, 3) the coach checks your answer against the key points of the model answer and shows what's missing, 4) the full model answer, 5) score yourself and save. |
| **Optional AI feedback** | Add your own Claude API key in Settings and the coach also tells you, in writing, which sentences were wrong or weak, what you missed, and a stronger version of your answer. Without a key, the offline key-point check still works. |
| **Every question has a model answer** | 157 questions: behavioral, resume deep-dive, STAR stories, product sense, metrics, strategy, estimation, technical, case studies, closing and offer, plus the AI PM track. |
| **Director roles track** | 38 director-level questions: 15 for Director of Delivery (operating model, delivery metrics, migrations and cutovers, turnarounds, incidents, availability, vendors, budgets, agile at scale, modernisation, scaling teams), 15 for Director of Product (strategy and vision, OKRs, portfolio prioritisation, growth and monetisation, AI strategy, building a product org, executive influence, build/buy/partner), and 8 both panels ask (career story, cross-country leadership, people decisions, board communication, first 90 days). A Delivery and a Product question appear every day. |
| **AI PM technical depth track** | 24 questions a typical AI PM is expected to handle: ML foundations, precision and recall, drift, LLMs, RAG, embeddings, agents, cost and latency, evals, hallucination, prompt injection, A/B testing AI, explainable credit decisions, bias testing, privacy (DPDP Act), model risk management, build vs buy, AI PRDs, AI UX, ROI. One drill appears every day. |
| **Tracker** | Every saved answer is logged with Date, Question, Round, Score and What to fix. Anything scored 3 or less comes back as "re-answer due" within 3 days. Export to CSV. |
| **Domain checklist, 6-week calendar, searchable library** | Tick off payments and AI concepts, see progress per day, search every script. |
| **Reminders** | Browser notifications at your morning and evening times while the page is open, plus a Windows scheduled task that opens it for you (below). |

![Practise view](docs/practise.png)

## Run it

No install, no build. Download the folder and double-click `index.html` (Chrome or Edge).

To preview any day: add `?date=2026-12-20&hour=19` to the address.

### Make it pop up every day (Windows)

1. Open the `windows` folder.
2. Double-click **`install-daily-popup.bat`**.

That's it. The coach now opens in its own window at **7:00**, at **19:00**, and when you log in. To change the times, right-click the `.bat` file → Edit, and change `MORNING` and `EVENING`. To remove it, double-click `uninstall-daily-popup.bat`.

### Or open it from GitHub Pages

In the repository: **Settings → Pages → Deploy from a branch → `main` / root → Save**. After a minute the coach is at
`https://<your-username>.github.io/<repo>/pm-interview-daily-coach/`. Bookmark it, or pass that address to the Windows installer:
`powershell -ExecutionPolicy Bypass -File windows\install-daily-popup.ps1 -Url "https://..."`.
Microphone dictation works best from the GitHub Pages address.

## How it's built

```
index.html          page shell
styles.css          styling
app.js              everything else: daily plan, practice drill, answer check, tracker, reminders
data/plan-data.js   the prep plan and all answer scripts, extracted from the original document
data/ai-pm-track.js the AI PM depth questions, model answers and key points
data/director-track.js Director of Delivery / Director of Product questions, model answers and key points
data/daily-extras.js extra learning notes, study links and tips for each of the 42 days
windows/            scheduled-task installer and uninstaller
```

- Plain HTML, CSS and JavaScript. No framework, no server, works from `file://`.
- Progress is saved in the browser's `localStorage`. Settings → Export progress moves it to another browser.
- **Answer check (offline):** each model answer is broken into key points (labelled steps, list items or paragraphs). Your answer is matched against each point's keywords, so you see covered / partly covered / missing. It's deliberately simple and transparent, and you can override any tick.
- **AI feedback (optional):** a single call to the Claude Messages API, straight from the browser with your own key, asking for JSON with a score, wrong or weak sentences, missing points and a stronger answer. The key is stored only in your browser.

## What I'd build next

- Spaced repetition across all 157 questions, not just the ones scored 3 or less.
- Voice-first mode: the coach reads the question aloud and listens, like a real phone screen.
- Company mode: one click to build a prep pack for a specific interview tomorrow.
