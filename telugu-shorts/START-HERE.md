# Start here

## Once (about 15 minutes)
1. Install Python (python.org, tick "Add python.exe to PATH") and Claude Code.
2. Double-click `setup.bat`. It installs the video tools and makes a silent test video.
3. Paste your keys into `.env`:
   - SARVAM_API_KEY: the Telugu voice. Get it at sarvam.ai
   - GEMINI_API_KEY: only for automatic clips. Needs billing switched on
   - YOUTUBE_API_KEY: optional and free. Finds Telugu Shorts that beat their channel
   No Sarvam key yet? Set voice.engine to "edge" in config.json (free, flatter, unofficial Microsoft voice).
   Want your own voice? Set it to "own" and record each line on your phone. No other channel has your voice.

## Every day
Open this folder in Claude Code and type `/short`.

**Clips by hand (how it is set now, no clip cost):** Claude stops and gives you 4 or 5 prompts. Make them in the Gemini app, save as `footage/c01.mp4`, `c02.mp4`..., then say "clips are ready".
**Fully automatic:** in config.json set footage.engine to "veo". A Short costs about $2 with 5 clips. The limit is max_usd_per_video. Then double-click `schedule-daily.bat` and a finished Short waits for you each day. Do this after a week of runs you were happy with.

Watch `final.mp4` with sound, copy the text from `upload.md`, publish, then paste the link into `ideas/used.csv`.

## Every Sunday
Type `/learn`. This is what makes the Shorts better over time.

## If something is wrong
Say it in plain words: "line 4 sounds fake", "clip 3, the tiger has 5 legs". Only that piece is made again.
