"""Prints the code of the current script. The reviewer writes it in review.md, so a later change needs a new review."""
import hashlib
from common import *
s = load(video_dir(sys.argv[1]) / "short.json")
print(hashlib.sha1(json.dumps([s["title"], [l["say"] for l in s["lines"]]], ensure_ascii=False).encode()).hexdigest()[:10])
