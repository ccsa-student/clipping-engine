import base64
import hashlib
import json
import re
import secrets
import statistics
import threading
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

HOME = Path.home() / ".clipping-engine"
KEYS, STATS = HOME / "accounts.json", HOME / "stats.json"
APPS = ["tiktok", "reels", "shorts"]
HOSTS = {"google": "https://oauth2.googleapis.com", "youtube": "https://youtube.googleapis.com/youtube/v3", "analytics": "https://youtubeanalytics.googleapis.com/v2",
         "tiktok": "https://open.tiktokapis.com/v2", "instagram": "https://graph.instagram.com"}
SIGN_IN = {"shorts": ("https://accounts.google.com/o/oauth2/v2/auth", "client_id", "https://www.googleapis.com/auth/youtube.readonly https://www.googleapis.com/auth/yt-analytics.readonly"),
           "tiktok": ("https://www.tiktok.com/v2/auth/authorize/", "client_key", "user.info.basic,video.list")}
TOKENS = {"shorts": ("google", "token"), "tiktok": ("tiktok", "oauth/token/")}
IG = "v27.0"
NOTHING = {"account": "", "at": "", "error": "", "videos": [], "days": []}
waiting, busy, lock = {}, set(), threading.RLock()


class Failed(Exception):
    pass


def kept(file):
    return json.loads(file.read_text("utf-8")) if file.exists() else {}


def keep(file, data):
    file.parent.mkdir(parents=True, exist_ok=True)
    fresh = file.with_suffix(".new")
    fresh.touch(0o600)
    fresh.write_text(json.dumps(data, ensure_ascii=False), "utf-8")
    fresh.replace(file)


def ask(host, path, query=None, token="", form=None, body=None):
    data = urlencode(form).encode() if form else json.dumps(body).encode() if body else None
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    if body:
        headers["Content-Type"] = "application/json"
    try:
        with urlopen(Request(f"{HOSTS[host]}/{path}" + (f"?{urlencode(query)}" if query else ""), data, headers), timeout=30) as got:
            told = json.load(got)
    except HTTPError as e:
        try:
            told = {"error": e.code} | json.loads(e.read())
        except ValueError:
            raise Failed(f"The app answered with error {e.code}") from None
    except (URLError, TimeoutError):
        raise Failed("The app could not be reached. Is this computer online?") from None
    wrong = told.get("error")
    if wrong and not (isinstance(wrong, dict) and wrong.get("code") == "ok"):
        raise Failed(told.get("error_description") or (wrong.get("message") or wrong.get("code") if isinstance(wrong, dict) else str(wrong)))
    return told


def changed(app, **new):
    with lock:
        keys = kept(KEYS)
        keys[app] = keys.get(app, {}) | new
        keep(KEYS, keys)


def begin(app, asked, back):
    if app == "reels":
        changed(app, token=asked["secret"].strip(), renew=time.time() + 2 * 86400)
        return ""
    page, name, scope = SIGN_IN[app]
    state, verifier, home = secrets.token_urlsafe(24), secrets.token_urlsafe(48), f"{back}/connected/{app}"
    waiting[state] = {"app": app, "id": asked["id"].strip(), "secret": asked["secret"].strip(), "verifier": verifier, "home": home}
    digest = hashlib.sha256(verifier.encode())
    challenge = digest.hexdigest() if app == "tiktok" else base64.urlsafe_b64encode(digest.digest()).decode().rstrip("=")
    return f"{page}?" + urlencode({name: asked["id"].strip(), "response_type": "code", "scope": scope, "redirect_uri": home, "state": state, "code_challenge": challenge, "code_challenge_method": "S256"}
                                  | ({"access_type": "offline", "prompt": "consent"} if app == "shorts" else {}))


def traded(app, keys, **form):
    host, path = TOKENS[app]
    told = ask(host, path, form={SIGN_IN[app][1]: keys["id"], "client_secret": keys["secret"]} | form)
    changed(app, id=keys["id"], secret=keys["secret"], token=told["access_token"], refresh=told.get("refresh_token") or keys["refresh"], renew=time.time() + told["expires_in"] - 60)
    return told["access_token"]


def finish(app, query):
    keys = waiting.pop(query.get("state"), None)
    if not keys or keys["app"] != app:
        raise Failed("That sign-in was not started here. Try connecting again.")
    if "code" not in query:
        raise Failed(query.get("error_description") or query.get("error") or "The app sent no answer")
    traded(app, keys, grant_type="authorization_code", code=query["code"], redirect_uri=keys["home"], code_verifier=keys["verifier"])


def token(app):
    with lock:
        keys = kept(KEYS)[app]
        if time.time() < keys["renew"]:
            return keys["token"]
        if app != "reels":
            return traded(app, keys, grant_type="refresh_token", refresh_token=keys["refresh"])
        told = ask("instagram", "refresh_access_token", {"grant_type": "ig_refresh_token", "access_token": keys["token"]})
        changed(app, token=told["access_token"], renew=time.time() + 7 * 86400)
        return told["access_token"]


def long(text):
    days, hours, minutes, seconds = (int(n or 0) for n in re.fullmatch(r"P(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?)?", text).groups())
    return ((days * 24 + hours) * 60 + minutes) * 60 + seconds


def report(key, dimension, metrics, videos, since, **more):
    told = ask("analytics", "reports", {"ids": "channel==MINE", "startDate": since, "endDate": date.today().isoformat(), "dimensions": dimension, "metrics": metrics, "filters": f"video=={','.join(videos)}"} | more, key)
    return told.get("rows") or []


def shorts(key):
    mine = ask("youtube", "channels", {"part": "snippet,contentDetails", "mine": "true"}, key).get("items")
    if not mine:
        raise Failed("This Google account has no YouTube channel")
    ids, page = [], {}
    for _ in range(4):
        got = ask("youtube", "playlistItems", {"part": "contentDetails", "maxResults": 50, "playlistId": mine[0]["contentDetails"]["relatedPlaylists"]["uploads"]} | page, key)
        ids += [i["contentDetails"]["videoId"] for i in got["items"]]
        if not (page := {"pageToken": got["nextPageToken"]} if got.get("nextPageToken") else {}):
            break
    found = []
    for i in range(0, len(ids), 50):
        for v in ask("youtube", "videos", {"part": "snippet,contentDetails,statistics,player", "id": ",".join(ids[i:i + 50]), "maxWidth": 1000, "maxHeight": 1000}, key)["items"]:
            told, count, shape = v["snippet"], v["statistics"], v["player"]
            if 0 < (seconds := long(v["contentDetails"].get("duration", "PT0S"))) <= 180 and int(shape.get("embedWidth", 0)) <= int(shape.get("embedHeight", 0)):
                picture = told["thumbnails"].get("high") or next(iter(told["thumbnails"].values()), {"url": ""})
                found.append({"id": v["id"], "title": told["title"], "posted": told["publishedAt"][:10], "seconds": seconds, "link": f"https://www.youtube.com/shorts/{v['id']}", "picture": picture["url"],
                              "views": int(count.get("viewCount", 0)), "likes": int(count.get("likeCount", 0)), "comments": int(count.get("commentCount", 0))})
    names = [v["id"] for v in found]
    if not names:
        return mine[0]["snippet"]["title"], [], []
    more = {r[0]: r[2:] for r in report(key, "video", "views,averageViewPercentage,subscribersGained,shares", names, min(v["posted"] for v in found), sort="-views", maxResults=200)}
    for v in found:
        watched, follows, shares = more.get(v["id"], (None, None, None))
        v |= {"watched": watched and round(watched / 100, 4), "follows": follows, "shares": shares}
    return mine[0]["snippet"]["title"], found, report(key, "day", "views", names, (date.today() - timedelta(180)).isoformat(), sort="day")


def tiktok(key):
    name = ask("tiktok", "user/info/", {"fields": "display_name"}, key)["data"]["user"]["display_name"]
    found, page = [], {}
    for _ in range(10):
        got = ask("tiktok", "video/list/", {"fields": "id,title,video_description,create_time,duration,cover_image_url,share_url,view_count,like_count,comment_count,share_count"}, key, body={"max_count": 20} | page)["data"]
        found += [{"id": v["id"], "title": v.get("title") or v.get("video_description") or "No title", "posted": datetime.fromtimestamp(v["create_time"]).date().isoformat(), "seconds": v["duration"], "link": v["share_url"],
                   "picture": v["cover_image_url"], "views": v["view_count"], "likes": v["like_count"], "comments": v["comment_count"], "shares": v["share_count"], "watched": None} for v in got["videos"]]
        if not got["has_more"]:
            break
        page = {"cursor": got["cursor"]}
    return name, found, None


def reels(key):
    name, media, page = ask("instagram", f"{IG}/me", {"fields": "user_id,username", "access_token": key})["username"], [], {}
    for _ in range(4):
        got = ask("instagram", f"{IG}/me/media", {"fields": "id,caption,media_type,permalink,thumbnail_url,timestamp,like_count,comments_count", "limit": 50, "access_token": key} | page)
        media += [m for m in got["data"] if m["media_type"] == "VIDEO"]
        if not got.get("paging", {}).get("next"):
            break
        page = {"after": got["paging"]["cursors"]["after"]}

    def counted(m):
        try:
            told = ask("instagram", f"{IG}/{m['id']}/insights", {"metric": "views,shares,saved,ig_reels_avg_watch_time", "access_token": key})["data"]
        except Failed as e:
            return e
        n = {t["name"]: t["values"][0]["value"] for t in told}
        return {"id": m["id"], "title": (m.get("caption") or "No text").splitlines()[0], "posted": m["timestamp"][:10], "seconds": None, "link": m["permalink"], "picture": m.get("thumbnail_url", ""), "views": n.get("views", 0),
                "likes": m.get("like_count"), "comments": m.get("comments_count"), "shares": n.get("shares"), "saves": n.get("saved"), "held": n["ig_reels_avg_watch_time"] / 1000 if "ig_reels_avg_watch_time" in n else None, "watched": None}
    with ThreadPoolExecutor(6) as pool:
        told = list(pool.map(counted, media))
    if told and all(isinstance(t, Failed) for t in told):
        raise told[0]
    return name, [t for t in told if not isinstance(t, Failed)], None


def first_day(history):
    return min((day for seen in history.values() for day in seen), default="")


def gained(history, posted, first):
    days = Counter()
    for name, seen in history.items():
        points = [(date.fromisoformat(day), views) for day, views in sorted(seen.items())]
        if posted.get(name, "") >= first:
            points.insert(0, (date.fromisoformat(posted[name]) - timedelta(1), 0))
        for (a, before), (b, after) in zip(points, points[1:]):
            for i in range((b - a).days):
                days[(a + timedelta(i + 1)).isoformat()] += max(after - before, 0) / (b - a).days
    return [[day, round(views)] for day, views in sorted(days.items())]


def refresh(app):
    busy.add(app)
    try:
        account, videos, days = {"shorts": shorts, "tiktok": tiktok, "reels": reels}[app](token(app))
        new = {"account": account, "videos": videos, "error": ""}
    except Failed as e:
        videos, days, new = [], None, {"error": str(e)}
    except (KeyError, TypeError, ValueError, IndexError) as e:
        videos, days, new = [], None, {"error": f"The app answered in a way this does not know ({type(e).__name__} {e})"}
    with lock:
        if app in kept(KEYS):
            stats = kept(STATS)
            mine = stats.get(app, {})
            history = mine.get("history", {})
            for v in videos:
                history.setdefault(v["id"], {})[date.today().isoformat()] = v["views"]
            if not new["error"]:
                new |= {"at": datetime.now().isoformat(timespec="minutes"), "days": days if days is not None else gained(history, {v["id"]: v["posted"] for v in videos}, first_day(history))}
            keep(STATS, stats | {app: mine | new | {"history": history}})
    busy.discard(app)


def state():
    keys, stats, told = kept(KEYS), kept(STATS), {}
    for app in APPS:
        mine = stats.get(app, {})
        videos = sorted(mine.get("videos", []), key=lambda v: -v["views"])
        usual = statistics.median(v["views"] for v in videos) if len(videos) > 2 else 0
        told[app] = {"connected": app in keys} | {k: mine.get(k, v) for k, v in NOTHING.items()} | {"videos": [v | {"app": app, "times": round(v["views"] / usual, 1) if usual else None} for v in videos]}
        if app in busy:
            told[app]["busy"] = True
    return told


def best(app="", count=5):
    return sorted((v for name, told in state().items() if app in ("", name) for v in told["videos"]), key=lambda v: -v["views"])[:count]


def one(app, name):
    mine = kept(STATS).get(app, {})
    posted = next((v["posted"] for v in mine.get("videos", []) if v["id"] == name), None)
    if not posted:
        raise Failed("That video is not among the ones this has read")
    if app != "shorts":
        return {"days": gained({name: mine["history"][name]}, {name: posted}, first_day(mine["history"])), "kept": None}
    key = token(app)
    left = report(key, "elapsedVideoTimeRatio", "audienceWatchRatio", [name], posted)
    return {"days": report(key, "day", "views", [name], posted, sort="day"), "kept": [round(r[1] * 100) for r in left] or None}


def said(app, wrong):
    with lock:
        stats = kept(STATS)
        keep(STATS, stats | {app: stats.get(app, {}) | {"error": wrong}})


def leave(app):
    with lock:
        for file in (KEYS, STATS):
            keep(file, {k: v for k, v in kept(file).items() if k != app})


def stay_fresh(hours=6):
    while True:
        for app in kept(KEYS):
            refresh(app)
        time.sleep(hours * 3600)
