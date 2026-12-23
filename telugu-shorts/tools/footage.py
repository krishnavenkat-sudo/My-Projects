"""Footage station: turns the clips in short.json into video files.
  python tools/footage.py SLUG              price it and write footage/prompts.md. Spends nothing.
  python tools/footage.py SLUG --go         make the missing clips with Veo (costs money)
  python tools/footage.py SLUG --redo c02 --go
Or make them yourself in the Gemini app / Flow and save as footage/c01.mp4 (a c01.jpg picture works too)."""
import argparse, base64, http.client, json, os, time, urllib.request, urllib.error
from common import *

BASE = os.environ.get("GEMINI_BASE", "https://generativelanguage.googleapis.com/v1beta")
EXT = ("mp4", "mov", "webm", "jpg", "jpeg", "png")

def find(d, cid): return next((p for e in EXT if (p := d / "footage" / f"{cid}.{e}").exists()), None)

def prompt(s, c): return " ".join(x.strip() for x in (c["prompt"], s.get("character", ""), s.get("look", ""), "Vertical 9:16. No text, no captions, no logos.") if x.strip())

def call(url, k, body=None):
    req = urllib.request.Request(url, data=json.dumps(body).encode() if body else None,
                                 headers={"x-goog-api-key": k, "Content-Type": "application/json"})
    for i in range(5):
        try:
            with urllib.request.urlopen(req, timeout=300) as r: return r.read()
        except urllib.error.HTTPError as e:
            if body or e.code < 500 or i == 4: raise
        except (OSError, http.client.HTTPException) as e:
            if body or i == 4: die(f"Lost the connection to Google ({e}). Run the same command again; a clip already started is picked up, not paid for twice.")
        time.sleep(float(os.environ.get("POLL", 10)))

def start(s, c, cfg, k, out):
    inst = {"prompt": prompt(s, c)}
    if c.get("start_image"):
        p = out.parent.parent / c["start_image"]
        inst["image"] = {"inlineData": {"mimeType": "image/png" if p.suffix == ".png" else "image/jpeg", "data": base64.b64encode(p.read_bytes()).decode()}}
    par = {"aspectRatio": "9:16", "resolution": cfg["resolution"], "durationSeconds": c.get("seconds", 8)}
    url = f"{BASE}/models/{cfg['model']}:predictLongRunning"
    for attempt in (0, 1):
        try: op = json.loads(call(url, k, {"instances": [inst], "parameters": par}))["name"]; return op
        except urllib.error.HTTPError as e:
            msg = e.read().decode("utf-8", "replace")[:500]
            if attempt == 0 and e.code == 400 and "durationSeconds" in msg: par["durationSeconds"] = str(par["durationSeconds"]); continue
            die(f"Veo said {e.code}: {msg}")

def collect(c, op, k, out):
    for _ in range(90):
        r = json.loads(call(f"{BASE}/{op}", k))
        if r.get("done"): break
        time.sleep(float(os.environ.get("POLL", 10)))
    else: die(f"{c['id']}: Veo took over 15 minutes. Operation {op}")
    ops = out.parent / "started.json"; o = load(ops); o.pop(c["id"], None); save(ops, o)   # finished, good or bad
    if "error" in r: die(f"{c['id']}: {r['error'].get('message')}")
    g = r.get("response", {}).get("generateVideoResponse", {})
    if not g.get("generatedSamples"): die(f"{c['id']} was refused: {g.get('raiMediaFilteredReasons', 'no reason given')}. Reword its prompt.")
    tmp = out.with_suffix(".part"); tmp.write_bytes(call(g["generatedSamples"][0]["video"]["uri"], k))
    for e in EXT:
        old = out.with_suffix("." + e)
        if old.exists(): old.rename(old.with_name(f"{old.stem}.old{int(time.time())}.{e}.bak"))
    tmp.rename(out)

def main():
    a = argparse.ArgumentParser(); a.add_argument("slug"); a.add_argument("--go", action="store_true")
    a.add_argument("--redo", action="append", default=[]); a = a.parse_args()
    d = video_dir(a.slug); s = load(d / "short.json"); cfg = config()["footage"]; (d / "footage").mkdir(exist_ok=True)
    todo = [c for c in s["clips"] if c["id"] in a.redo or not find(d, c["id"])]
    rate = cfg["usd_per_second"]; running = load(d / "footage" / "started.json", {"_": 0})
    cost = sum(c.get("seconds", 8) for c in todo if c["id"] not in running) * rate
    spent = load(d / "spend.json", {"usd": 0.0})["usd"]
    md = [f"# Clips for {a.slug}", "", "Vertical 9:16, 8 seconds. Save each file in this folder under the name shown.", ""]
    for c in s["clips"]: md += [f"## {c['id']}.mp4" + ("" if c in todo else "  (have it)"), "", prompt(s, c), ""]
    write(d / "footage" / "prompts.md", "\n".join(md))
    print(f"footage: {len(s['clips'])-len(todo)} ready, {len(todo)} to make, about ${cost:.2f} (already spent ${spent:.2f}, limit ${cfg['max_usd_per_video']:.2f})")
    if todo and a.go:
        if cfg["engine"] != "veo": die("footage.engine is 'manual' in config.json. Make the clips from footage/prompts.md, or switch it to 'veo'.")
        k = key("GEMINI_API_KEY") or die("GEMINI_API_KEY is not in .env")
        if spent + cost > cfg["max_usd_per_video"] + 1e-9: die("That goes over max_usd_per_video. Ask the owner before raising it.")
        for c in todo:
            out = d / "footage" / f"{c['id']}.mp4"; ops = d / "footage" / "started.json"; o = load(ops, {"_": 0})
            print(f"  {c['id']} " + ("picked up again" if c["id"] in o else "..."))
            if c["id"] not in o:
                o[c["id"]] = start(s, c, cfg, k, out); save(ops, o)          # written down before waiting, so a crash can't lose it
                spent += c.get("seconds", 8) * rate; save(d / "spend.json", {"usd": round(spent, 3)})
            collect(c, o[c["id"]], k, out)
        todo = []
    set_status(a.slug, "footage", f"need {len(todo)}" if todo else "done")
    if todo: print("  prompts are in footage/prompts.md:", ", ".join(c["id"] for c in todo))

if __name__ == "__main__": main()
