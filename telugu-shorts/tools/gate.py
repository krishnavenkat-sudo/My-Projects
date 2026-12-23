"""Quality gate. Measures the video and prints a number for every check. No pass, no publish.
  python tools/gate.py SLUG --before    before the final render: script, plan, voice, clips
  python tools/gate.py SLUG --plan      before any clip is paid for: script, voice and shot plan
  python tools/gate.py SLUG             the finished final.mp4"""
import argparse, csv, difflib, hashlib, json, re
from common import *
from footage import find
from edit import plan, captions, chunks

R = []
def check(name, ok, proof, must=True): R.append((("PASS" if ok else "FAIL" if must else "nice-to-have"), name, str(proof)))

def history(slug):
    f = ROOT / "ideas" / "used.csv"
    if not f.exists(): return []
    with open(f, encoding="utf-8-sig", newline="") as h: return [r for r in csv.DictReader(h) if r["slug"] != slug]

def script_checks(slug, d, s, c):
    g = c["gate"]; say = " ".join(plain(l["say"]) for l in s["lines"]); first = plain(s["lines"][0]["say"])
    bad = [p for p in g["banned"] if re.search(p, say, re.I)]
    check("no banned phrases", not bad, bad or f"{len(g['banned'])} patterns searched")
    check("first line is short", aksharas(first) <= g["hook_max_aksharas"], f"{aksharas(first)} aksharas, max {g['hook_max_aksharas']}: {first}")
    check("title fits on a phone", 0 < len(s["title"]) <= 60, f"{len(s['title'])} characters")
    long = [k for l in s["lines"] for k in chunks(l["say"]) if aksharas(plain(k)) > g["caption_max_aksharas"]]
    check("captions are short", not long, long or f"longest allowed {g['caption_max_aksharas']} aksharas")
    h = history(slug)
    check("lead is not a repeat", s["lead"] not in [r["lead"] for r in h[-6:]], f"{s['lead']} vs last 6: {[r['lead'] for r in h[-6:]]}")
    check("format changes", not (len(h) >= 2 and all(r["format"] == s["format"] for r in h[-2:])), f"{s['format']}, last two: {[r['format'] for r in h[-2:]]}")
    near = max(((difflib.SequenceMatcher(None, r["moral"], s["moral"]).ratio(), r["slug"]) for r in h), default=(0, "-"))
    check("message is new", near[0] < .8, f"closest is {near[1]} at {near[0]:.0%}")
    rv = d / "review.md"; t = read(rv) if rv.exists() else ""
    sig = hashlib.sha1(json.dumps([s["title"], [l["say"] for l in s["lines"]]], ensure_ascii=False).encode()).hexdigest()[:10]
    check("reviewer passed this exact script", "VERDICT: PASS" in t and sig in t, f"script code {sig} " + ("found" if sig in t else "not in review.md"))

def plan_checks(d, s, c, clips=True):
    g = c["gate"]; tm = load(d / "timing.json"); shots = plan(d, s, tm)
    check("real voice", tm["engine"] != "silent", f"engine {tm['engine']}")
    check("length", g["min_seconds"] <= tm["total"] <= g["max_seconds"], f"{tm['total']:.1f}s, allowed {g['min_seconds']}-{g['max_seconds']}")
    gaps = [round(b["start"] - a["end"], 2) for a, b in zip(tm["lines"], tm["lines"][1:])]
    check("no dead air in the voice", max(gaps, default=0) <= g["max_gap"], f"longest gap {max(gaps, default=0)}s, max {g['max_gap']}")
    lg = [f"shot {x['n']}={x['dur']}s" for x in shots if x["dur"] > g["max_shot"]]
    check("shots keep moving", not lg, lg or f"longest {max(x['dur'] for x in shots)}s, max {g['max_shot']}")
    check("second shot comes early", shots[0]["dur"] <= g["first_cut"], f"first cut at {shots[0]['dur']}s, max {g['first_cut']}")
    use = {}; rep = []
    for x in shots:
        a, b = float(x.get("in", 0)), float(x.get("in", 0)) + x["dur"]
        for p, q, n in use.get(x["clip"], []):
            if min(b, q) - max(a, p) > .3: rep.append(f"shots {n} and {x['n']} show the same part of {x['clip']}")
        use.setdefault(x["clip"], []).append((a, b, x["n"]))
    check("no shot used twice", not rep, rep or f"{len(shots)} different shots")
    over = [f"shot {x['n']} ends {float(x.get('in',0))+x['dur']:.1f}s into {x['clip']}" for x in shots if float(x.get("in", 0)) + x["dur"] > {k["id"]: k.get("seconds", 8) for k in s["clips"]}.get(x["clip"], 8) + .3]
    check("shots fit inside their clips", not over, over or "yes")
    cid = {x["id"] for x in s["clips"]}
    if clips: check("every clip exists", all(find(d, i) for i in use), [i for i in use if not find(d, i)] or f"{len(use)} files")
    check("every clip is described", set(use) <= cid, sorted(set(use) - cid) or "yes")
    low = []; hs = {}
    for i in use:
        f = find(d, i)
        if not f: continue
        p = probe(f); 
        if min(p["w"], p["h"]) < 720: low.append(f"{f.name} {p['w']}x{p['h']}")
        hs.setdefault(hashlib.sha1(f.read_bytes()).hexdigest(), []).append(f.name)
    check("clips are sharp enough", not low, low or "all 720p or better")
    check("clips are different files", all(len(v) == 1 for v in hs.values()), [v for v in hs.values() if len(v) > 1] or f"{len(hs)} files")
    r = [x["id"] for x in s["clips"] if x.get("rights") not in ("own", "generated", "licensed")]
    check("rights are known", not r, r or "own / generated / licensed")
    hf = d / "voice" / "heard.json"
    if hf.exists():
        h = load(hf); fresh = h["sigs"] == load(d / "voice" / "made.json"); b = [x["id"] for x in h["lines"] if x["match"] < .75]
        check("voice says every word", fresh and not b, (b or f"lowest match {min(x['match'] for x in h['lines']):.0%}") if fresh else "voice changed after the check, run voice.py --verify")
    else: check("voice says every word", tm["engine"] != "sarvam", "not listened back" if tm["engine"] == "sarvam" else f"no automatic check for {tm['engine']}: owner must listen")

def final_checks(d, s, c):
    g = c["gate"]; f = d / "final.mp4"
    if not f.exists(): check("final.mp4 exists", False, "not rendered"); return
    newer = [p.name for p in [d / "short.json", d / "timing.json"] if p.stat().st_mtime > f.stat().st_mtime + 1]
    check("render is up to date", not newer, newer or "yes"); p = probe(f)
    check("size", (p["w"], p["h"]) == (1080, 1920), f"{p['w']}x{p['h']}")
    log = ff(["-i", f, "-vf", "blackdetect=d=0.1:pix_th=0.08,freezedetect=n=0.0008:d=1.2", "-af", "loudnorm=print_format=json", "-f", "null", "-"])
    b = re.findall(r"black_start:([\d.]+)", log); z = re.findall(r"freeze_start: ([\d.]+)", log)
    check("no black frames", not b, [f"at {x}s" for x in b] or "0 found"); check("no frozen picture", not z, [f"at {x}s" for x in z] or "0 found")
    lu = float(re.search(r'"input_i"\s*:\s*"([^"]+)"', log)[1]); tp = float(re.search(r'"input_tp"\s*:\s*"([^"]+)"', log)[1])
    check("loudness", -16 <= lu <= -12.5, f"{lu} LUFS, target -14"); check("no clipping", tp <= -0.5, f"{tp} dB peak")

def sheet(d, src):
    """One frame per shot, plus frame 1, so a pair of eyes can check the pictures."""
    pl = load(d / "work" / "plan.json"); t = [0.05] + [round((x["start"] + x["end"]) / 2, 2) for x in pl["shots"]]
    for i, x in enumerate(t): ff(["-ss", x, "-i", src, "-frames:v", "1", "-vf", "scale=270:480", d / "work" / f"f{i:02d}.jpg"])
    n = len(t); col = 5; rows = -(-n // col)
    ff(["-framerate", "1", "-start_number", "0", "-i", d / "work" / "f%02d.jpg", "-frames:v", "1", "-vf", f"trim=end_frame={n},tile={col}x{rows}:padding=6", d / "sheet.jpg"])
    print("  sheet.jpg: " + ", ".join(["frame 1"] + [f"shot {x['n']} at {y}s" for x, y in zip(pl["shots"], t[1:])]))

def main():
    a = argparse.ArgumentParser(); a.add_argument("slug"); a.add_argument("--before", action="store_true"); a.add_argument("--plan", action="store_true"); a = a.parse_args()
    d = video_dir(a.slug); s = load(d / "short.json"); c = config()
    script_checks(a.slug, d, s, c); plan_checks(d, s, c, not a.plan)
    src = d / ("preview.mp4" if a.before or a.plan else "final.mp4")
    if not (a.before or a.plan): final_checks(d, s, c)
    fails = [x for x in R if x[0] == "FAIL"]; word = "PASS" if not fails else f"FAIL ({len(fails)})"
    write(d / "gate.md", f"# Gate: {word}\n\n" + "\n".join(f"- {r} | {n} | {p}" for r, n, p in R) + "\n")
    for r, n, p in R: print(f"  {r:<13}{n}: {p}")
    if src.exists() and not a.plan: sheet(d, src)
    print("GATE:", word); set_status(a.slug, "gate", ("plan-" if a.plan else "pre-" if a.before else "") + word.lower()); sys.exit(bool(fails))

if __name__ == "__main__": main()
