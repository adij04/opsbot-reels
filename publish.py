"""Posts the next due Reel to Instagram. Times in schedule.json are IST.
Needs env: IG_TOKEN, IG_USER_ID, PAGES_URL (e.g. https://you.github.io/opsbot-reels)."""
import json, os, sys, time, datetime, urllib.request, urllib.parse

API = os.environ.get("IG_API") or "https://graph.facebook.com"   # system-user token from Unified login
TOKEN = os.environ["IG_TOKEN"]; USER = os.environ["IG_USER_ID"]
BASE = os.environ["PAGES_URL"].rstrip("/")
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))

def call(method, path, **params):
    params["access_token"] = TOKEN
    data = urllib.parse.urlencode(params).encode()
    url = f"{API}/{path}"
    req = urllib.request.Request(url if method == "POST" else url + "?" + data.decode(), data=data if method == "POST" else None, method=method)
    try:
        with urllib.request.urlopen(req, timeout=60) as r: return json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit(f"API error {e.code} on {path}: {e.read().decode()}")

def url_ok(u):
    try:
        with urllib.request.urlopen(urllib.request.Request(u, method="HEAD"), timeout=30) as r: return r.status == 200
    except Exception: return False

schedule = json.load(open("schedule.json")); posted = json.load(open("posted.json"))
now = datetime.datetime.now(IST)
due = [p for p in schedule if p["folder"] not in posted and datetime.datetime.strptime(p["post_at"], "%Y-%m-%d %H:%M").replace(tzinfo=IST) <= now]
if not due: print("Nothing due."); sys.exit(0)
p = due[0]; f = p["folder"]
video, cover = f"{BASE}/posts/{f}/video.mp4", f"{BASE}/posts/{f}/cover.png"
if not url_ok(video): sys.exit(f"Video not reachable yet: {video} (is GitHub Pages on?)")
caption = open(f"posts/{f}/caption.txt", encoding="utf-8").read().strip()
params = dict(media_type="REELS", video_url=video, caption=caption, share_to_feed="true")
if url_ok(cover): params["cover_url"] = cover
c = call("POST", f"{USER}/media", **params)["id"]
print("Container", c)
for _ in range(30):
    s = call("GET", c, fields="status_code,status")
    print(s.get("status_code"))
    if s.get("status_code") == "FINISHED": break
    if s.get("status_code") in ("ERROR", "EXPIRED"): sys.exit(f"Processing failed: {s}")
    time.sleep(20)
else: sys.exit("Timed out waiting for Instagram to process the video")
m = call("POST", f"{USER}/media_publish", creation_id=c)
posted[f] = {"media_id": m["id"], "posted_at": now.isoformat(timespec="minutes")}
json.dump(posted, open("posted.json", "w"), indent=1)
print(f"Posted {f}: media {m['id']}")
