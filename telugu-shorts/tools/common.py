"""Shared helpers. Only needs Python 3.9+ and the imageio-ffmpeg package."""
import json, os, re, subprocess, sys, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VIDEOS = ROOT / "videos"
STATIONS = ["idea", "script", "review", "voice", "footage", "edit", "gate", "published"]
for s in (sys.stdout, sys.stderr):
    try: s.reconfigure(encoding="utf-8")   # Telugu on a Windows console
    except Exception: pass

def die(msg):
    print("STOP: " + msg); sys.exit(1)

def read(p): return Path(p).read_text(encoding="utf-8-sig")
def write(p, t):
    Path(p).parent.mkdir(parents=True, exist_ok=True)
    Path(p).write_text(t, encoding="utf-8", newline="\n")
def load(p, default=None):
    p = Path(p)
    if not p.exists():
        if default is not None: return default
        die(f"{p} is missing")
    try: return json.loads(read(p))
    except json.JSONDecodeError as e: die(f"{p} is not valid JSON: {e}")
def save(p, obj): write(p, json.dumps(obj, ensure_ascii=False, indent=2))

def config(): return load(ROOT / "config.json")

def key(name):
    """Keys come from the environment or .env. They are never printed."""
    if os.environ.get(name): return os.environ[name].strip()
    env = ROOT / ".env"
    if env.exists():
        for line in read(env).splitlines():
            if line.strip().startswith(name + "="):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    return ""

def video_dir(slug):
    d = VIDEOS / slug
    if not (d / "short.json").exists(): die(f"videos/{slug}/short.json does not exist")
    return d

_ff = None
def ffmpeg():
    global _ff
    if not _ff:
        try:
            import imageio_ffmpeg; _ff = imageio_ffmpeg.get_ffmpeg_exe()
        except ImportError: _ff = "ffmpeg"
    return _ff

def ff(args, cwd=None):
    """Run ffmpeg, return its log. Stops with the real error if it fails."""
    r = subprocess.run([ffmpeg(), "-hide_banner", "-nostdin", "-y"] + [str(a) for a in args],
                       cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    log = r.stderr.decode("utf-8", "replace")
    if r.returncode: die("ffmpeg failed:\n" + log[-1800:])
    return log

def probe(path):
    r = subprocess.run([ffmpeg(), "-hide_banner", "-nostdin", "-i", str(path)],
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    t = r.stderr.decode("utf-8", "replace")
    d = re.search(r"Duration: (\d+):(\d+):([\d.]+)", t)
    v = re.search(r"Stream.*Video:.*?(\d{2,5})x(\d{2,5})", t)
    return {"dur": int(d[1])*3600 + int(d[2])*60 + float(d[3]) if d else 0.0,
            "w": int(v[1]) if v else 0, "h": int(v[2]) if v else 0,
            "audio": bool(re.search(r"Stream.*Audio:", t))}

def aksharas(text):
    """Rough count of spoken Telugu syllables (latin vowels groups count too)."""
    tel = len(re.findall(r"(?<!\u0c4d)[\u0c05-\u0c39\u0c58-\u0c61]", text))
    return tel + len(re.findall(r"[aeiouAEIOU]+", text)) + 2*len(re.findall(r"\d", text))

def plain(say):
    """Text without caption marks: | splits captions, *word* is highlighted."""
    return re.sub(r"\s+", " ", say.replace("|", " ").replace("*", "")).strip()

def set_status(slug, station, word):
    f = VIDEOS / slug / "status.json"
    s = load(f, {"_": 0}); s.pop("_", None)
    if station: s[station] = word
    s["updated"] = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    save(f, s)
    rows = ["# STATUS", "", "Written by the tools. If it isn't here, it didn't happen.", "",
            "| video | " + " | ".join(STATIONS) + " | updated |", "|---" * (len(STATIONS)+2) + "|"]
    used = ROOT / "ideas" / "used.csv"
    links = [l.split(",")[1] for l in read(used).splitlines()[1:] if "youtu" in l] if used.exists() else []
    for d in sorted(VIDEOS.iterdir(), reverse=True):
        if (d / "status.json").exists():
            x = load(d / "status.json"); sj = load(d / "short.json", {"_": 0}); rv = d / "review.md"
            x["idea"] = "done" if (d / "brief.md").exists() else "-"; x["script"] = "done" if sj.get("lines") else "-"
            x["review"] = "-" if not rv.exists() else "pass" if "VERDICT: PASS" in read(rv) else "fail"
            x["published"] = "yes" if d.name in links else "-"
            rows.append(f"| {d.name} | " + " | ".join(x.get(k, "-") for k in STATIONS) + f" | {x.get('updated','')} |")
    write(ROOT / "STATUS.md", "\n".join(rows) + "\n")
