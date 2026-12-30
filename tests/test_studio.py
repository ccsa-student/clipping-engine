import http.client
import json
import sys
import threading
import time

import pytest

import accounts
import clip
import studio

PICKS = {"picks": [{"clip": "a.mp4", "start": 1, "end": 4, "says": "one", "title": "", "layout": "auto"}], "runners_up": [{"clip": "a.mp4", "start": 9, "end": 12, "says": "two"}]}


@pytest.fixture
def ask(tmp_path, monkeypatch):
    monkeypatch.setattr(studio, "RUNS", tmp_path / "runs")
    monkeypatch.setattr(studio, "UPLOADS", tmp_path / "uploads")
    monkeypatch.setattr(studio, "ENGINE", [sys.executable, "-c", "print('runs/made'); print('watch'); print('  watching a.mp4')"])
    monkeypatch.setattr(studio, "job", studio.Job())
    monkeypatch.setattr(accounts, "KEYS", tmp_path / "accounts.json")
    monkeypatch.setattr(accounts, "STATS", tmp_path / "stats.json")
    monkeypatch.setattr(accounts, "refresh", accounts.busy.discard)
    run = tmp_path / "runs" / "talk"
    (run / "04_render" / "reel").mkdir(parents=True)
    (run / "04_render" / "reel" / "tiktok.mp4").write_bytes(bytes(range(100)))
    (run / "05_post").mkdir()
    (run / "05_post" / "review.html").write_text('<script>\nconst run = {"videos": [{"name": "reel"}], "by_hand": []}\n</script>', "utf-8")
    (run / "05_post" / "check.md").write_text("pass\n", "utf-8")
    clip.write(run / "run.yaml", {"shape": "reel", "clips": [str(tmp_path / "a.mp4")]})
    clip.write(run / "02_pick" / "picks.yaml", PICKS)
    server = studio.serve(0)
    threading.Thread(target=server.serve_forever, daemon=True).start()

    def send(method, path, body=None, **headers):
        link = http.client.HTTPConnection("127.0.0.1", server.server_port)
        body = json.dumps(body) if isinstance(body, dict) else body
        link.request(method, path, body, {"X-Studio": "1", **{k.replace("_", "-"): v for k, v in headers.items()}})
        got = link.getresponse()
        data = got.read()
        return got.status, json.loads(data) if "json" in got.headers.get("Content-Type", "") else data
    yield send
    server.shutdown()


def finished(ask):
    for _ in range(100):
        if not (now := ask("GET", "/api/job")[1])["running"]:
            return now
        time.sleep(0.05)


def test_runs_are_listed_with_what_they_hold(ask):
    run, = ask("GET", "/api/runs")[1]
    assert (run["name"], run["shape"], run["check"], run["videos"][0]["name"]) == ("talk", "reel", "pass", "reel")
    assert run["picks"][0]["says"] == "one" and run["runners_up"][0]["says"] == "two"


def test_a_video_can_be_read_from_the_middle(ask):
    status, data = ask("GET", "/run/talk/04_render/reel/tiktok.mp4", Range="bytes=10-19")
    assert status == 206 and data == bytes(range(10, 20))
    assert ask("GET", "/run/talk/04_render/reel/tiktok.mp4", Range="bytes=90-")[1] == bytes(range(90, 100))


@pytest.mark.parametrize("path", ["/run/talk/../../../secret", "/run/%2e%2e/%2e%2e/secret", "/run/talk/%2e%2e/%2e%2e/%2e%2e/secret", "/..%5c..%5csecret"])
def test_nothing_outside_its_folders_is_served(ask, tmp_path, path):
    (tmp_path / "secret").write_text("x")
    assert ask("GET", path)[0] == 404


def test_other_websites_cannot_use_it(ask):
    assert ask("GET", "/api/runs", Host="evil.example")[0] == 403
    assert ask("POST", "/api/runs", {"folder": "x"}, X_Studio="")[0] == 403


def test_an_upload_starts_a_run_and_says_how_far_it_is(ask, tmp_path):
    assert ask("PUT", "/api/upload/one/My%20clip.mp4", b"video")[0] == 200
    assert (tmp_path / "uploads" / "one" / "My clip.mp4").read_bytes() == b"video"
    assert ask("POST", "/api/runs", {"upload": "one", "shape": "clips"})[0] == 200
    done = finished(ask)
    assert done["run"] == "made" and done["lines"][-1] == "  watching a.mp4" and done["failed"] is False


def test_a_folder_that_is_not_there_is_named(ask):
    status, told = ask("POST", "/api/runs", {"folder": "Z:/nowhere", "shape": "reel"})
    assert status == 400 and "Z:/nowhere" in told["error"]


def test_opening_it_twice_is_noticed():
    first = studio.serve(0)
    with pytest.raises(OSError):
        studio.serve(first.server_port)
    first.server_close()


def test_one_job_at_a_time(ask, monkeypatch, tmp_path):
    monkeypatch.setattr(studio, "ENGINE", [sys.executable, "-c", "import time; time.sleep(20)"])
    assert ask("POST", "/api/runs", {"folder": str(tmp_path), "shape": "reel"})[0] == 200
    assert ask("POST", "/api/runs", {"folder": str(tmp_path), "shape": "reel"})[0] == 409
    ask("POST", "/api/job/stop", {})
    assert finished(ask)["stopped"]


def test_changed_moments_are_written_and_made(ask, tmp_path):
    changed = [PICKS["runners_up"][0] | {"title": "Rust vs Go: who wins"}]
    assert ask("POST", "/api/runs/talk/picks", {"picks": changed, "runners_up": PICKS["picks"]})[0] == 200
    saved = clip.read(tmp_path / "runs" / "talk" / "02_pick" / "picks.yaml", typed=True)
    assert saved["picks"][0]["title"] == "Rust vs Go: who wins" and saved["runners_up"][0]["says"] == "one"
    assert finished(ask)["run"] == "talk"


INTER = (clip.ROOT / "studio" / "inter" / "Inter.ttf").read_bytes()


def test_a_font_can_be_added_and_used_for_captions(ask, tmp_path):
    assert ask("PUT", "/api/fonts/My%20Font.ttf", INTER)[0] == 200
    assert "My Font.ttf" in ask("GET", "/api/fonts")[1] and ask("GET", "/own-font/My%20Font.ttf")[1] == INTER
    asked = {"font": "My Font.ttf", "background": "#ffe14a", "titles": True}
    assert ask("POST", "/api/runs/talk/picks", PICKS | {"style": asked, "keep": True})[0] == 200
    finished(ask)
    assert ask("GET", "/api/runs")[1][0]["style"] == asked == clip.style(clip.STYLE.parent)
    clip.STYLE.unlink()


@pytest.mark.parametrize("name, said", [("x.zip", "Unpack"), ("x.ttf", "not a font")])
def test_a_file_that_is_no_font_is_not_kept(ask, name, said):
    status, told = ask("PUT", f"/api/fonts/{name}", b"nothing")
    assert status == 400 and said in told["error"] and name not in ask("GET", "/api/fonts")[1]


def test_a_style_that_cannot_be_used_changes_nothing(ask, tmp_path):
    status, told = ask("POST", "/api/runs/talk/picks", PICKS | {"style": {"font": "Gone.ttf"}})
    assert status == 400 and "Gone.ttf" in told["error"] and not (tmp_path / "runs" / "talk" / "style.yaml").exists()


def test_connecting_leaves_for_the_app_and_returns_to_analytics(ask, monkeypatch):
    status, told = ask("POST", "/api/accounts/tiktok/connect", {"id": "me", "secret": "hush"}, Host="localhost:8790")
    assert status == 200 and "redirect_uri=http%3A%2F%2F127.0.0.1%3A8790%2Fconnected%2Ftiktok" in told["go"]
    monkeypatch.setattr(accounts, "ask", lambda *_, **__: {"access_token": "a", "refresh_token": "b", "expires_in": 60})
    state = told["go"].split("state=")[1].split("&")[0]
    assert ask("GET", f"/connected/tiktok?code=x&state={state}")[0] == 302
    assert ask("GET", "/api/stats")[1]["tiktok"]["connected"]
    ask("POST", "/api/accounts/tiktok/leave", {})
    assert not ask("GET", "/api/stats")[1]["tiktok"]["connected"]


def test_a_sign_in_that_was_refused_says_so(ask):
    assert ask("GET", "/connected/shorts?error=access_denied&state=x")[0] == 302
    told = ask("GET", "/api/stats")[1]["shorts"]
    assert not told["connected"] and "not started here" in told["error"]


def test_keys_are_needed_to_connect(ask):
    assert ask("POST", "/api/accounts/shorts/connect", {"id": "me", "secret": " "})[0] == 400
    assert ask("POST", "/api/accounts/myspace/connect", {"id": "me", "secret": "x"})[0] == 404
    assert ask("GET", "/api/stats/tiktok/nope")[0] == 502
