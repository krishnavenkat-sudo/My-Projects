"""Voice station: one audio file per line, only re-made when its text changes.
  python tools/voice.py SLUG              make what is missing, join, write timing.json
  python tools/voice.py SLUG --redo l03   make one line again
  python tools/voice.py SLUG --verify     listen back and list missing words (Sarvam only)
  python tools/voice.py SLUG --engine silent   timing test without any voice"""
import argparse, base64, difflib, hashlib, json, os, re, subprocess, sys, urllib.request, urllib.error, uuid, wave
from common import *

BASE = os.environ.get("SARVAM_BASE", "https://api.sarvam.ai")

def http(url, data, headers):
    req = urllib.request.Request(url, data=data, headers=headers)
    with urllib.request.urlopen(req, timeout=120) as r: return json.loads(r.read())

def sarvam(text, out, c):
    k = key("SARVAM_API_KEY") or die("SARVAM_API_KEY is not in .env (or set voice.engine to edge / own in config.json)")
    body = {"text": text, "model": c["model"], "speaker": c["speaker"], "pace": c["pace"],
            "temperature": c["temperature"], "speech_sample_rate": 48000}
    # Sarvam renamed this field; try the current name first, then the older one.
    for i, field in enumerate(("language_code", "target_language_code")):
        try:
            r = http(BASE + "/text-to-speech", json.dumps({**body, field: "te-IN"}).encode(),
                     {"api-subscription-key": k, "Content-Type": "application/json"})
            out.write_bytes(base64.b64decode("".join(r["audios"]))); return
        except urllib.error.HTTPError as e:
            msg = e.read().decode("utf-8", "replace")[:400]
            if e.code in (400, 422) and i == 0 and "language" in msg: continue
            die(f"Sarvam said {e.code}: {msg}")
        except urllib.error.URLError as e: die(f"Could not reach Sarvam: {e.reason}")

def edge(text, out, c):
    r = subprocess.run([sys.executable, "-m", "edge_tts", "-v", c["edge_voice"], "-t", text, "--write-media", str(out)],
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if r.returncode: die("edge-tts failed: " + r.stderr.decode("utf-8", "replace")[-300:])

def silent(text, out, c):
    ff(["-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono", "-t", f"{aksharas(text)/6.2+0.15:.2f}", out])

def main():
    a = argparse.ArgumentParser(); a.add_argument("slug"); a.add_argument("--redo", action="append", default=[])
    a.add_argument("--verify", action="store_true"); a.add_argument("--engine"); a = a.parse_args()
    d = video_dir(a.slug); s = load(d / "short.json"); c = config()["voice"]; eng = a.engine or c["engine"]
    vd = d / "voice"; vd.mkdir(exist_ok=True); man = load(vd / "made.json", {"_": 0}); man.pop("_", None)
    made = 0
    for ln in s["lines"]:
        text = ln.get("speak") or plain(ln["say"]); clean = vd / f"{ln['id']}.wav"
        own = next((p for e in ("wav", "mp3", "m4a", "ogg") if (p := vd / "own" / f"{ln['id']}.{e}").exists()), None)
        if eng == "own":
            if not own: die(f"Record {ln['id']} and save it as videos/{a.slug}/voice/own/{ln['id']}.m4a - text: {text}")
            st = own.stat(); sig = f"own{st.st_size}-{st.st_mtime_ns}"
        else:
            sig = hashlib.sha1("|".join([eng, text, c["speaker"], str(c["pace"]), str(c["temperature"]), c["model"], c["edge_voice"]]).encode()).hexdigest()
        if clean.exists() and man.get(ln["id"]) == sig and ln["id"] not in a.redo: continue
        raw = own if eng == "own" else vd / f"{ln['id']}.raw"
        if eng != "own": {"sarvam": sarvam, "edge": edge, "silent": silent}[eng](text, raw if eng != "silent" else raw.with_suffix(".s.wav"), c)
        if eng == "silent": raw = raw.with_suffix(".s.wav")
        trim = "anull" if eng == "silent" else ("silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.03:"
               "stop_periods=-1:stop_duration=0.32:stop_threshold=-45dB:stop_silence=0.26,areverse,silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.04,areverse")
        ff(["-i", raw, "-af", trim, "-ar", "48000", "-ac", "1", "-c:a", "pcm_s16le", clean])
        if eng != "own": raw.unlink()
        man[ln["id"]] = sig; save(vd / "made.json", man); made += 1
    t = 0.0; out = []; pcm = b""
    for i, ln in enumerate(s["lines"]):
        with wave.open(str(vd / f"{ln['id']}.wav")) as w: data = w.readframes(w.getnframes())
        dur = len(data) / 96000
        if dur < 0.25: die(f"{ln['id']} came out almost empty ({dur:.2f}s). Run --redo {ln['id']}")
        gap = ln.get("pause", c["gap"]) if i < len(s["lines"]) - 1 else config()["edit"]["tail"]
        out.append({"id": ln["id"], "start": round(t, 3), "end": round(t + dur, 3)})
        pcm += data + b"\0\0" * int(gap * 48000); t = len(pcm) / 96000
    with wave.open(str(d / "voice.wav"), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(48000); w.writeframes(pcm)
    save(d / "timing.json", {"engine": eng, "total": round(t, 3), "lines": out})
    print(f"voice: {made} line(s) made, {len(out)-made} kept, total {t:.1f}s, engine {eng}")
    if a.verify and eng == "sarvam": verify(d, s, vd)
    set_status(a.slug, "voice", "test" if eng == "silent" else "done")

def verify(d, s, vd):
    k = key("SARVAM_API_KEY"); rep = []
    norm = lambda x: re.sub(r"[^\u0c00-\u0c7fa-z0-9]", "", x.lower())
    for ln in s["lines"]:
        b = uuid.uuid4().hex; wav = (vd / f"{ln['id']}.wav").read_bytes(); body = b""
        for n, v in (("model", "saaras:v3"), ("mode", "transcribe"), ("language_code", "te-IN")):
            body += f'--{b}\r\nContent-Disposition: form-data; name="{n}"\r\n\r\n{v}\r\n'.encode()
        body += f'--{b}\r\nContent-Disposition: form-data; name="file"; filename="a.wav"\r\nContent-Type: audio/wav\r\n\r\n'.encode() + wav + f"\r\n--{b}--\r\n".encode()
        try: heard = http(BASE + "/speech-to-text", body, {"api-subscription-key": k, "Content-Type": f"multipart/form-data; boundary={b}"})["transcript"]
        except urllib.error.HTTPError as e: die(f"Listen-back failed {e.code}: {e.read().decode('utf-8','replace')[:300]}")
        want = plain(ln["say"]); r = difflib.SequenceMatcher(None, norm(want), norm(heard)).ratio()
        rep.append({"id": ln["id"], "match": round(r, 2), "script": want, "heard": heard})
        print(f"  {ln['id']} {r:.0%} {'OK' if r >= .75 else 'LISTEN TO THIS ONE - heard: ' + heard}")
    save(vd / "heard.json", {"sigs": load(vd / "made.json"), "lines": rep})

if __name__ == "__main__": main()
