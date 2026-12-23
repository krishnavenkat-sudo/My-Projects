"""Edit station: short.json + timing.json + footage -> video.
  python tools/edit.py SLUG --preview    small fast version, grey cards where a clip is missing
  python tools/edit.py SLUG --final      1080x1920, needs every clip"""
import argparse, json, re, textwrap
from common import *
from footage import find

FPS = 30

def plan(d, s, tm):
    """Work out when every shot starts and ends. A shot starts 'at' a line: "l03" or "l03+0.5" (half way in)."""
    T = {l["id"]: l for l in tm["lines"]}; shots = []
    for i, sh in enumerate(s["shots"]):
        lid, _, off = sh["at"].partition("+")
        if lid not in T: die(f"shot {i+1} starts at {lid}, which is not a line")
        t = T[lid]["start"] + float(off or 0) * (T[lid]["end"] - T[lid]["start"])
        shots.append({**sh, "n": i + 1, "start": 0.0 if i == 0 else round(t * FPS) / FPS})
    for i, sh in enumerate(shots):
        sh["end"] = shots[i+1]["start"] if i + 1 < len(shots) else round(tm["total"] * FPS) / FPS
        sh["dur"] = round(sh["end"] - sh["start"], 3)
        if sh["dur"] <= 0.2: die(f"shot {sh['n']} is {sh['dur']}s long. Check the order of 'at' in short.json")
    return shots

def chunks(say):
    """Caption pieces. | sets them by hand, otherwise 3 words at a time."""
    if "|" in say: return [c.strip() for c in say.split("|") if c.strip()]
    w = say.split(); n = max(1, round(len(w) / 3)); k, r = divmod(len(w), n); out = []; i = 0
    for j in range(n): step = k + (j < r); out.append(" ".join(w[i:i+step])); i += step
    return out

def captions(s, tm):
    out = []; T = {l["id"]: l for l in tm["lines"]}
    for ln in s["lines"]:
        t = T[ln["id"]]; cs = chunks(ln["say"]); w = [max(1, aksharas(plain(c))) for c in cs]; at = t["start"]
        for c, x in zip(cs, w):
            e = at + (t["end"] - t["start"]) * x / sum(w)
            out.append({"text": c, "start": at, "end": e, "line": ln["id"], "big": bool(ln.get("big"))}); at = e
    for a, b in zip(out, out[1:]):               # hold through short pauses so text never flickers
        if b["start"] - a["end"] < 0.7: a["end"] = b["start"]
    out[-1]["end"] = tm["total"]
    return out

def ass(s, tm, cfg):
    ts = lambda t: f"{int(t//3600)}:{int(t%3600//60):02d}:{t%60:05.2f}"
    st = lambda n, size, mv: f"Style: {n},{cfg['font']},{size},&H00FFFFFF,&H00FFFFFF,&H00000000,&H90000000,0,0,0,0,100,100,0,0,1,7,3,2,90,90,{mv},1"
    L = ["[Script Info]", "ScriptType: v4.00+", "PlayResX: 1080", "PlayResY: 1920", "WrapStyle: 0", "ScaledBorderAndShadow: yes", "",
         "[V4+ Styles]", "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
         st("Cap", cfg["caption_size"], cfg["caption_from_bottom"]), st("Big", int(cfg["caption_size"] * 1.25), cfg["caption_from_bottom"]), "",
         "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
    for i, c in enumerate(captions(s, tm)):
        t = re.sub(r"\*([^*]+)\*", r"{\\c&H00E6FF&}\1{\\c&HFFFFFF&}", c["text"].replace("{", "").replace("}", ""))
        pop = "" if i == 0 else r"{\fscx82\fscy82\t(0,90,\fscx100\fscy100)}"      # first caption is there on frame 1
        L.append(f"Dialogue: 0,{ts(c['start'] if i else 0)},{ts(c['end'])},{'Big' if c['big'] else 'Cap'},,0,0,0,,{pop}{t}")
    return "\n".join(L) + "\n"

def segment(d, sh, W, H, out, final, cfg):
    n = round(sh["dur"] * FPS); clip = find(d, sh["clip"]); m = sh.get("motion", "in"); z = float(sh.get("zoom", 1.0))
    amt = cfg["push"]
    zoom = {"in": f"{z}*(1+{amt}*on/{n})", "out": f"{z}*(1+{amt}*(1-on/{n}))", "none": f"{z}"}[m]
    x, y = float(sh.get("x", .5)), float(sh.get("y", .5)); up = 1.5 if final else 1
    w2, h2 = int(W*up)//2*2, int(H*up)//2*2
    zp = f"zoompan=z='{zoom}':x='(iw-iw/zoom)*{x}':y='(ih-ih/zoom)*{y}':s={W}x{H}:fps={FPS}"
    enc = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "16" if final else "26", "-pix_fmt", "yuv420p", "-r", FPS, "-frames:v", n, "-an", out]
    if not clip:
        if final: die(f"clip {sh['clip']} is missing. Run tools/footage.py")
        col = ["0x26323a", "0x3a2e26", "0x2a3a2c", "0x33283a"][sh["n"] % 4]
        note = textwrap.wrap(sh.get("shows", sh["clip"]), 26)[:6]
        a = "[Script Info]\nPlayResX: 1080\nPlayResY: 1920\n[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, Alignment, MarginL, MarginR, MarginV\nStyle: D,Anek Telugu ExtraBold,54,&H00B8C4C8,8,80,80,420\n[Events]\nFormat: Layer, Start, End, Style, Text\n" \
            f"Dialogue: 0,0:00:00.00,0:01:00.00,D,{{\\fs110}}SHOT {sh['n']}{{\\fs54}}\\N{sh['clip']} from {sh.get('in',0)}s\\N\\N" + "\\N".join(note)
        write(d / "work" / "card.ass", a)
        ff(["-f", "lavfi", "-i", f"color=c={col}:s={W}x{H}:r={FPS}:d={sh['dur']+.2}", "-vf", "ass=work/card.ass:fontsdir=work/fonts"] + enc, cwd=d); return None
    cover = f"scale={w2}:{h2}:force_original_aspect_ratio=increase:flags=bicubic,crop={w2}:{h2},setsar=1"
    if clip.suffix.lower() in (".jpg", ".jpeg", ".png"):
        ff(["-loop", "1", "-framerate", FPS, "-i", clip, "-vf", f"{cover},{zp.replace('zoompan=', 'zoompan=d=1:')}"] + enc); return None
    p = probe(clip); t0 = float(sh.get("in", 0)); have = p["dur"] - t0
    if have <= 0.3: die(f"shot {sh['n']} starts {t0}s into {sh['clip']}, which is only {p['dur']:.1f}s long")
    slow = max(1.0, (sh["dur"] + 0.05) / have)
    if slow > 1.6: die(f"shot {sh['n']} needs {sh['dur']:.1f}s but {sh['clip']} has {have:.1f}s left. Split the shot or change 'in'")
    ff(["-ss", t0, "-i", clip, "-vf", f"setpts={slow:.4f}*(PTS-STARTPTS),fps={FPS},{cover},{zp.replace('zoompan=', 'zoompan=d=1:')},tpad=stop_mode=clone:stop_duration=0.3"] + enc)
    return clip if p["audio"] else None

def main():
    a = argparse.ArgumentParser(); a.add_argument("slug"); a.add_argument("--final", action="store_true"); a.add_argument("--preview", action="store_true"); a = a.parse_args()
    d = video_dir(a.slug); s = load(d / "short.json"); cfg = config()["edit"]; tm = load(d / "timing.json")
    if [l["id"] for l in tm["lines"]] != [l["id"] for l in s["lines"]]: die("the lines changed since the voice was made. Run tools/voice.py first")
    if a.final and tm["engine"] == "silent": die("this has no real voice yet, only the silent timing test")
    W, H = (1080, 1920) if a.final else (540, 960)
    wk = d / "work"; (wk / "fonts").mkdir(parents=True, exist_ok=True)
    for f in (ROOT / "assets/fonts").glob("*.ttf"): (wk / "fonts" / f.name).write_bytes(f.read_bytes())
    shots = plan(d, s, tm); amb = []
    for sh in shots:
        n = sh["n"]; src = segment(d, sh, W, H, wk / f"s{n:02d}.mp4", a.final, cfg)
        A = ["-ss", sh.get("in", 0), "-i", src] if src else ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"]
        ff(A + ["-vn", "-af", f"aresample=48000,apad,atrim=0:{sh['dur']},afade=t=in:d=0.08,afade=t=out:st={max(0,sh['dur']-.12):.3f}:d=0.12", "-ac", "2", "-c:a", "pcm_s16le", wk / f"a{n:02d}.wav"])
    write(wk / "v.txt", "".join(f"file 's{x['n']:02d}.mp4'\n" for x in shots)); write(wk / "a.txt", "".join(f"file 'a{x['n']:02d}.wav'\n" for x in shots))
    write(wk / "cap.ass", ass(s, tm, cfg)); total = shots[-1]["end"]
    # sound: voice in front, music ducks under it, natural sound of the clips low, a soft hit on key lines
    songs = sorted(p for p in (ROOT / "assets/music").iterdir() if p.suffix.lower() in (".mp3", ".wav", ".m4a"))
    pick = next((p for p in songs if p.name == s.get("music")), None) or next((p for p in songs if p.stem == "default"), songs[0] if songs else None)
    if s.get("music") and (not pick or pick.name != s["music"]): die(f"assets/music/{s['music']} does not exist")
    hits = [next(l["start"] for l in tm["lines"] if l["id"] == x["id"]) for x in s["lines"] if x.get("hit")]
    I = ["-i", d / "voice.wav", "-f", "concat", "-safe", "0", "-i", wk / "a.txt"]
    I += ["-stream_loop", "-1", "-i", pick] if pick else ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"]
    for _ in hits: I += ["-i", ROOT / "assets/sfx/hit.wav"]
    fc = [f"[0:a]pan=stereo|c0=c0|c1=c0,highpass=f=70,acompressor=threshold=0.12:ratio=3:attack=8:release=120:makeup=1.6,apad,atrim=0:{total},asplit[v][k]",
          f"[1:a]volume={cfg['clip_sound']},apad,atrim=0:{total}[am]",
          f"[2:a]aresample=48000,aformat=channel_layouts=stereo,atrim=0:{total},volume={cfg['music']},afade=t=out:st={total-.7:.2f}:d=0.7[m0]",
          "[m0][k]sidechaincompress=threshold=0.03:ratio=5:attack=20:release=350[m]"]
    for i, h in enumerate(hits): fc.append(f"[{3+i}:a]aresample=48000,aformat=channel_layouts=stereo,adelay={int(h*1000)}:all=1,volume={cfg['hit']}[h{i}]")
    fc.append("[v][am][m]" + "".join(f"[h{i}]" for i in range(len(hits))) + f"amix=inputs={3+len(hits)}:normalize=0:duration=first,atrim=0:{total}[o]")
    ff(I + ["-filter_complex", ";".join(fc), "-map", "[o]", "-c:a", "pcm_f32le", "-ar", "48000", wk / "mix.wav"])
    log = ff(["-i", wk / "mix.wav", "-af", "loudnorm=print_format=json", "-f", "null", "-"])
    lufs = float(re.search(r'"input_i"\s*:\s*"([-\d.inf]+)"', log)[1]); gain = 0 if lufs < -60 else max(-20, min(24, -14 - lufs))
    out = d / ("final.mp4" if a.final else "preview.mp4")
    ff(["-f", "concat", "-safe", "0", "-i", "work/v.txt", "-i", "work/mix.wav", "-vf", "ass=work/cap.ass:fontsdir=work/fonts",
        "-af", f"volume={gain:.2f}dB,alimiter=limit=0.79:level=false:attack=3:release=60", "-c:v", "libx264", "-preset", "medium" if a.final else "veryfast", "-crf", "18" if a.final else "27",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-t", total, "-movflags", "+faststart", out.name], cwd=d)
    save(wk / "plan.json", {"final": a.final, "total": total, "captions": captions(s, tm),
         "shots": [{k: x.get(k) for k in ("n", "clip", "in", "start", "end", "dur", "motion", "shows")} | {"missing": not find(d, x["clip"])} for x in shots]})
    miss = sum(1 for x in shots if not find(d, x["clip"]))
    print(f"edit: videos/{a.slug}/{out.name}, {total:.1f}s, {len(shots)} shots, {miss} still a grey card")
    set_status(a.slug, "edit", "final" if a.final else "preview")

if __name__ == "__main__": main()
