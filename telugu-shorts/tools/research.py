"""Real numbers from the official YouTube Data API (free key, YOUTUBE_API_KEY in .env).
  python tools/research.py outliers     Telugu Shorts that beat their own channel -> ideas/outliers.csv
  python tools/research.py mine         views of your published Shorts -> ideas/results.csv"""
import csv, datetime, os, statistics, urllib.parse, urllib.request, urllib.error
from common import *
BASE = os.environ.get("YT_BASE", "https://www.googleapis.com/youtube/v3")
def api(path, **q):
    q["key"] = key("YOUTUBE_API_KEY") or die("YOUTUBE_API_KEY is not in .env")
    try:
        with urllib.request.urlopen(f"{BASE}/{path}?{urllib.parse.urlencode(q)}", timeout=60) as r: return json.loads(r.read())
    except urllib.error.HTTPError as e: die(f"YouTube said {e.code}: {json.loads(e.read()).get('error', {}).get('message', '')[:300]}")
def secs(x):
    m = re.match(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", x or ""); return sum(int(v or 0) * k for v, k in zip(m.groups(), (3600, 60, 1))) if m else 0
def videos(ids):
    out = []
    for i in range(0, len(ids), 50): out += api("videos", part="snippet,statistics,contentDetails", id=",".join(ids[i:i+50])).get("items", [])
    return out
def median(cid):
    up = [x["contentDetails"]["videoId"] for x in api("playlistItems", part="contentDetails", playlistId="UU" + cid[2:], maxResults=50).get("items", [])]
    v = [int(x["statistics"].get("viewCount", 0)) for x in videos(up) if secs(x["contentDetails"].get("duration")) <= 180]
    return statistics.median(v) if v else 0
def table(f, head, rows):
    with open(f, "w", encoding="utf-8-sig", newline="") as h: w = csv.writer(h); w.writerow(head); w.writerows(rows)
def outliers():
    c = config()["research"]; since = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=c["days"])).strftime("%Y-%m-%dT%H:%M:%SZ"); ids = []
    for q in c["searches"]: ids += [x["id"]["videoId"] for x in api("search", part="id", q=q, type="video", order="viewCount", videoDuration="short", relevanceLanguage="te", regionCode="IN", publishedAfter=since, maxResults=25).get("items", [])]
    med = {}; rows = []
    for v in videos(list(dict.fromkeys(ids))):
        s = v["snippet"]; n = int(v["statistics"].get("viewCount", 0)); cid = s["channelId"]; t = secs(v["contentDetails"].get("duration"))
        if t > 90 or n < c["min_views"]: continue
        if cid not in med: med[cid] = median(cid)
        x = round(n / med[cid], 1) if med[cid] else ""
        if x == "" or x >= 3: rows.append([s["title"], f"https://youtube.com/shorts/{v['id']}", n, med[cid] or "could not check", x, t, s["publishedAt"][:10], s["channelTitle"]])
    rows.sort(key=lambda r: -(r[4] or 0)); table(ROOT / "ideas/outliers.csv", ["title", "link", "views", "channel_median", "times_median", "seconds", "published", "channel"], rows)
    print(f"{len(rows)} outliers saved to ideas/outliers.csv")
def mine():
    ids = {}
    with open(ROOT / "ideas/used.csv", encoding="utf-8-sig", newline="") as h:
        for r in csv.DictReader(h):
            m = re.search(r"([\w-]{11})(?:[?&].*)?$", r.get("link") or "")
            if m: ids[m[1]] = r
    rows = []
    for v in videos(list(ids)):
        r = ids[v["id"]]; st = v["statistics"]; n = int(st.get("viewCount", 0)); days = max(1, (datetime.datetime.now(datetime.timezone.utc) - datetime.datetime.fromisoformat(v["snippet"]["publishedAt"].replace("Z", "+00:00"))).days)
        rows.append([r["slug"], r["format"], r["lead"], n, days, round(n / days), f"{100*int(st.get('likeCount', 0))/max(n,1):.1f}%", st.get("commentCount", 0)])
    rows.sort(key=lambda r: -r[5]); table(ROOT / "ideas/results.csv", ["slug", "format", "lead", "views", "days", "views_per_day", "like_rate", "comments"], rows)
    for r in rows: print("  ", r)
    print(f"{len(rows)} of your Shorts saved to ideas/results.csv")
{"outliers": outliers, "mine": mine}.get(sys.argv[1] if len(sys.argv) > 1 else "", lambda: print(__doc__))()
