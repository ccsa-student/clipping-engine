import base64
import hashlib
import json
import threading
from datetime import date, datetime, timedelta
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlsplit

import pytest

import accounts

BACK = "http://127.0.0.1:8790"
ago = lambda days: (date.today() - timedelta(days)).isoformat()
report = lambda names, rows: {"columnHeaders": [{"name": n} for n in names], "rows": rows}


@pytest.fixture
def web(tmp_path, monkeypatch):
    monkeypatch.setattr(accounts, "KEYS", tmp_path / "accounts.json")
    monkeypatch.setattr(accounts, "STATS", tmp_path / "stats.json")
    answers, asked = {}, []

    class Web(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def do_GET(self):
            path, sent = urlsplit(self.path), self.rfile.read(int(self.headers.get("Content-Length", 0))).decode()
            query = {k: v[0] for k, v in parse_qs(path.query).items()}
            sent = json.loads(sent) if sent.startswith("{") else {k: v[0] for k, v in parse_qs(sent).items()}
            asked.append((path.path, query, sent, self.headers.get("Authorization")))
            told = answers[path.path]
            told = told(query, sent) if callable(told) else told
            status = 400 if "error" in told and told["error"] != {"code": "ok"} else 200
            body = json.dumps(told).encode()
            self.send_response(status)
            self.send_header("Content-Length", len(body))
            self.end_headers()
            self.wfile.write(body)
        do_POST = do_GET
    server = HTTPServer(("127.0.0.1", 0), Web)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    monkeypatch.setattr(accounts, "HOSTS", {name: f"http://127.0.0.1:{server.server_port}/{name}" for name in accounts.HOSTS})
    yield answers, asked
    server.shutdown()


def signed_in(web, app, **token):
    answers, _ = web
    answers["/google/token"] = answers["/tiktok/oauth/token/"] = {"access_token": "first", "refresh_token": "again", "expires_in": 3600} | token
    link = accounts.begin(app, {"id": "me", "secret": "hush"}, BACK)
    state = parse_qs(urlsplit(link).query)["state"][0]
    accounts.finish(app, {"state": state, "code": "abc"})
    return link


@pytest.mark.parametrize("app, name, encoded", [
    ("shorts", "client_id", lambda d: base64.urlsafe_b64encode(d.digest()).decode().rstrip("=")),
    ("tiktok", "client_key", lambda d: d.hexdigest())])
def test_signing_in_goes_to_the_app_and_comes_back_with_a_token(web, app, name, encoded):
    link = signed_in(web, app)
    query, (_, _, sent, _) = {k: v[0] for k, v in parse_qs(urlsplit(link).query).items()}, web[1][-1]
    assert query[name] == "me" and query["redirect_uri"] == sent["redirect_uri"] == f"{BACK}/connected/{app}"
    assert query["code_challenge"] == encoded(hashlib.sha256(sent["code_verifier"].encode())) and "hush" not in link
    assert sent["code"] == "abc" and sent["client_secret"] == "hush"
    assert accounts.token(app) == "first"


def test_an_answer_nobody_asked_for_is_refused(web):
    accounts.begin("shorts", {"id": "me", "secret": "hush"}, BACK)
    with pytest.raises(accounts.Failed):
        accounts.finish("shorts", {"state": "made up", "code": "abc"})
    assert web[1] == []


def test_saying_no_is_not_a_connection(web):
    state = parse_qs(urlsplit(accounts.begin("tiktok", {"id": "me", "secret": "hush"}, BACK)).query)["state"][0]
    with pytest.raises(accounts.Failed, match="access_denied"):
        accounts.finish("tiktok", {"state": state, "error": "access_denied"})
    assert not accounts.state()["tiktok"]["connected"]


def test_an_old_token_is_renewed_and_the_new_refresh_token_kept(web):
    signed_in(web, "tiktok", expires_in=1)
    web[0]["/tiktok/oauth/token/"] = {"access_token": "second", "refresh_token": "newer", "expires_in": 3600}
    assert accounts.token("tiktok") == accounts.token("tiktok") == "second"
    assert web[1][-1][2]["refresh_token"] == "again" and len(web[1]) == 2
    assert json.loads(accounts.KEYS.read_text())["tiktok"]["refresh"] == "newer"


def youtube(web):
    answers, _ = web
    answers["/youtube/channels"] = {"items": [{"snippet": {"title": "Mine"}, "contentDetails": {"relatedPlaylists": {"uploads": "UU1"}}}]}
    answers["/youtube/playlistItems"] = lambda q, _: {"items": [{"contentDetails": {"videoId": "b"}}, {"contentDetails": {"videoId": "wide"}}]} if q.get("pageToken") else {"nextPageToken": "2", "items": [{"contentDetails": {"videoId": "a"}}, {"contentDetails": {"videoId": "long"}}]}
    video = lambda id, long, w, h, views: {"id": id, "snippet": {"title": f"Video {id}", "publishedAt": f"{ago(5)}T10:00:00Z", "thumbnails": {"high": {"url": "https://i/x.jpg"}}}, "contentDetails": {"duration": long},
                                           "statistics": {"viewCount": views, "likeCount": "7", "commentCount": "2"}, "player": {"embedWidth": w, "embedHeight": h}}
    answers["/youtube/videos"] = {"items": [video("a", "PT42S", "562", "1000", "900"), video("b", "PT1M5S", "562", "1000", "300"), video("wide", "PT50S", "1000", "562", "5"), video("long", "PT1H2M", "562", "1000", "5")]}

    def told(q, _):
        if q["dimensions"] == "video":
            return report(["video", "views", "averageViewPercentage", "subscribersGained", "shares"], [["a", 880, 71.5, 12, 4]])
        if q["dimensions"] == "day":
            return report(["day", "views"], [[ago(2), 100], [ago(1), 40]])
        return report(["elapsedVideoTimeRatio", "audienceWatchRatio"], [[0.01, 1.2], [1.0, 0.4]])
    answers["/analytics/reports"] = told


def test_youtube_shows_shorts_only_with_watched_share_and_views_by_day(web):
    youtube(web)
    signed_in(web, "shorts")
    accounts.refresh("shorts")
    told = accounts.state()["shorts"]
    first, second = told["videos"]
    assert (told["account"], told["error"], first["id"], second["id"]) == ("Mine", "", "a", "b")
    assert (first["seconds"], first["views"], first["likes"], first["watched"], first["follows"], first["posted"]) == (42, 900, 7, 0.715, 12, ago(5))
    assert second["seconds"] == 65 and second["watched"] is None
    assert told["days"] == [[ago(2), 100], [ago(1), 40]]
    assert all(sent == "Bearer first" for path, _, _, sent in web[1] if not path.startswith("/google"))


def test_one_youtube_video_says_where_people_leave(web):
    youtube(web)
    signed_in(web, "shorts")
    accounts.refresh("shorts")
    assert accounts.one("shorts", "a") == {"days": [[ago(2), 100], [ago(1), 40]], "kept": [120, 40]}
    assert web[1][-1][1]["filters"] == "video==a"


def test_tiktok_reads_every_page_and_counts_days_from_what_it_saw_before(web, monkeypatch):
    video = lambda id, views, days: {"id": id, "title": f"Clip {id}", "create_time": int(datetime.fromisoformat(ago(days)).timestamp()), "duration": 30, "view_count": views, "like_count": 1, "comment_count": 0, "share_count": 2, "share_url": "https://t/x", "cover_image_url": "https://t/x.jpg"}
    pages = {None: {"videos": [video("new", 50, 1)], "cursor": 9, "has_more": True}, 9: {"videos": [video("old", 1300, 60)], "cursor": 0, "has_more": False}}
    web[0]["/tiktok/user/info/"] = {"data": {"user": {"display_name": "Mine"}}, "error": {"code": "ok"}}
    web[0]["/tiktok/video/list/"] = lambda q, sent: {"data": pages[sent.get("cursor")], "error": {"code": "ok"}}
    signed_in(web, "tiktok")
    accounts.keep(accounts.STATS, {"tiktok": {"history": {"old": {ago(3): 1000}}}})
    accounts.refresh("tiktok")
    told = accounts.state()["tiktok"]
    assert [v["id"] for v in told["videos"]] == ["old", "new"] and told["account"] == "Mine"
    assert told["days"] == [[ago(2), 100], [ago(1), 125], [ago(0), 125]]
    assert accounts.one("tiktok", "old") == {"days": [[ago(2), 100], [ago(1), 100], [ago(0), 100]], "kept": None}
    assert accounts.one("tiktok", "new") == {"days": [[ago(1), 25], [ago(0), 25]], "kept": None}


def test_instagram_takes_a_token_and_leaves_out_photos(web):
    web[0]["/instagram/v27.0/me"] = {"user_id": "1", "username": "mine"}
    media = lambda id, kind: {"id": id, "caption": "First line\nsecond", "media_type": kind, "permalink": "https://ig/x", "thumbnail_url": "https://ig/x.jpg", "timestamp": f"{ago(4)}T10:00:00+0000", "like_count": 5, "comments_count": 1}
    web[0]["/instagram/v27.0/me/media"] = lambda q, _: {"data": []} if q.get("after") else {"data": [media("r", "VIDEO"), media("p", "IMAGE"), media("early", "VIDEO")], "paging": {"cursors": {"after": "z"}, "next": "https://more"}}
    web[0]["/instagram/v27.0/r/insights"] = {"data": [{"name": n, "values": [{"value": v}]} for n, v in {"views": 700, "saved": 9, "shares": 3, "ig_reels_avg_watch_time": 8400}.items()]}
    web[0]["/instagram/v27.0/early/insights"] = {"error": {"message": "Posted before the account was professional"}}
    assert accounts.begin("reels", {"secret": "pasted"}, BACK) == ""
    accounts.refresh("reels")
    told = accounts.state()["reels"]
    reel, = told["videos"]
    assert (told["account"], reel["title"], reel["views"], reel["saves"], reel["held"], reel["watched"]) == ("mine", "First line", 700, 9, 8.4, None)


def test_what_went_wrong_is_kept_beside_the_last_numbers_and_never_shows_a_key(web):
    youtube(web)
    signed_in(web, "shorts")
    accounts.refresh("shorts")
    web[0]["/youtube/channels"] = {"error": {"message": "Quota exceeded"}}
    accounts.refresh("shorts")
    told = accounts.state()
    assert told["shorts"]["error"] == "Quota exceeded" and len(told["shorts"]["videos"]) == 2
    assert not any(word in json.dumps(told) for word in ("hush", "first", "again"))


def test_a_clip_is_measured_against_the_usual_one(web):
    accounts.keep(accounts.KEYS, {"tiktok": {}})
    accounts.keep(accounts.STATS, {"tiktok": {"videos": [{"id": str(i), "views": v} for i, v in enumerate([100, 900, 300])]}})
    assert [(v["id"], v["times"]) for v in accounts.best()] == [("1", 3.0), ("2", 1.0), ("0", 0.3)]


def test_leaving_forgets_the_keys_and_the_numbers(web):
    youtube(web)
    signed_in(web, "shorts")
    accounts.refresh("shorts")
    accounts.leave("shorts")
    assert accounts.state()["shorts"] == {"connected": False, "account": "", "at": "", "error": "", "videos": [], "days": []}
    assert "hush" not in accounts.KEYS.read_text()
