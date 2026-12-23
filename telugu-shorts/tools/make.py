"""Everything after the script, in one command. Safe to run again: finished work is kept.
  python tools/make.py SLUG            voice + footage price + preview
  python tools/make.py SLUG --voice    only the voice, so the shots can be planned on real timings
  python tools/make.py SLUG --go       also make missing clips and render the final
  python tools/make.py SLUG --test     no voice, no clips: check timing and captions for free"""
import argparse, subprocess
from common import *
a = argparse.ArgumentParser(); a.add_argument("slug"); a.add_argument("--go", action="store_true"); a.add_argument("--test", action="store_true"); a.add_argument("--voice", action="store_true"); a = a.parse_args()
def run(*x):
    r = subprocess.run([sys.executable, str(ROOT / "tools" / x[0]), a.slug, *x[1:]]).returncode
    if r: sys.exit(r)
if a.test: run("voice.py", "--engine", "silent"); run("edit.py", "--preview"); sys.exit()
sar = config()["voice"]["engine"] == "sarvam"; veo = config()["footage"]["engine"] == "veo"
run("voice.py", *(["--verify"] if sar else []))
if a.voice: sys.exit()
run("gate.py", "--plan")                              # nothing is paid for until the plan fits the real voice
run("footage.py", *(["--go"] if a.go and veo else [])); run("edit.py", "--preview")
if a.go: run("gate.py", "--before"); run("edit.py", "--final"); run("gate.py")
else: print("Preview ready. Look at it, then run again with --go")
