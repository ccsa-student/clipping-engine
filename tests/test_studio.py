import http.client
import json
import os
import sys
import threading
import time

import pytest

import clip
import studio

PICKS = {"picks": [{"clip": "a.mp4", "start": 1, "end": 4, "says": "one", "title": "", "layout": "auto"}], "runners_up": [{"clip": "a.mp4", "start": 9, "end": 12, "says": "two"}]}


@pytest.fixture
def ask(tmp_path, monkeypatch):
    monkeypatch.setattr(studio, "RUNS", tmp_path / "runs")
    monkeypatch.setattr(studio, "UPLOADS", tmp_path / "uploads")
    monkeypatch.setattr(studio, "RECORDS", tmp_path / "mine" / "records.json")
    monkeypatch.setattr(clip, "PARTS", tmp_path / "parts")
    monkeypatch.setattr(studio, "ENGINE", [sys.executable, "-c", "print('runs/made'); print('watch'); print('  watching a.mp4')"])
    monkeypatch.setattr(studio, "job", studio.Job())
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


@pytest.mark.parametrize("said, failed", [("  pass", False), ("  fail: reel: too long", False), ("It stopped at render. OSError: no.", True)])
def test_a_video_that_misses_a_check_was_still_made(ask, monkeypatch, tmp_path, said, failed):
    monkeypatch.setattr(studio, "ENGINE", [sys.executable, "-c", f"print('runs/made'); print('post'); print({said!r}); raise SystemExit({int(said != '  pass')})"])
    ask("POST", "/api/runs", {"folder": str(tmp_path)})
    assert finished(ask)["failed"] is failed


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
    assert "My Font.ttf" in ask("GET", "/api/fonts")[1] and (clip.FONTS / "My Font.ttf").read_bytes() == INTER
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


@pytest.mark.parametrize("file, holds, told", [("02_pick/picks.yaml", "picks:\n- clip: a.mp4\n   start: 1\n", "picks.yaml"), ("run.yaml", "shape: reel\n", "clips"), ("02_pick/picks.yaml", "- one", "folder"),
                                               ("05_post/review.html", "const run = {", "folder")])
def test_one_damaged_run_does_not_hide_the_others(ask, tmp_path, file, holds, told):
    damaged = tmp_path / "runs" / "damaged"
    clip.write(damaged / "run.yaml", {"shape": "reel", "clips": ["a.mp4"]})
    (damaged / file).parent.mkdir(exist_ok=True)
    (damaged / file).write_text(holds, "utf-8")
    status, runs = ask("GET", "/api/runs")
    named = {r["name"]: r for r in runs}
    assert status == 200 and named["talk"]["broken"] == "" and named["talk"]["videos"]
    assert told in named["damaged"]["broken"] and named["damaged"].keys() == named["talk"].keys()


def test_something_unexpected_is_said_and_not_a_dead_line(ask, monkeypatch):
    def fails():
        raise SystemExit("the disk is gone")
    monkeypatch.setattr(studio, "runs", fails)
    status, told = ask("GET", "/api/runs")
    assert status == 500 and "the disk is gone" in told["error"]


def test_moments_changed_somewhere_else_are_not_written_over(ask, tmp_path):
    seen = ask("GET", "/api/runs")[1][0]["stamp"]
    agent = {"picks": PICKS["runners_up"], "runners_up": []}
    assert ask("POST", "/api/runs/talk/picks", agent)[0] == 200
    finished(ask)
    status, told = ask("POST", "/api/runs/talk/picks", PICKS | {"stamp": seen})
    assert status == 409 and "somewhere else" in told["error"]
    assert clip.read(tmp_path / "runs" / "talk" / "02_pick" / "picks.yaml", typed=True)["picks"][0]["says"] == "two"
    assert ask("POST", "/api/runs/talk/picks", PICKS | {"stamp": ask("GET", "/api/runs")[1][0]["stamp"]})[0] == 200


def test_a_change_from_anywhere_is_noticed(ask, tmp_path):
    before = ask("GET", "/api/now")[1]
    assert before["running"] is False and ask("GET", "/api/now")[1]["changed"] == before["changed"]
    seen = {before["changed"]}
    for touch in (lambda: clip.write(tmp_path / "runs" / "talk" / "02_pick" / "picks.yaml", PICKS | {"runners_up": []}),
                  lambda: clip.write(tmp_path / "runs" / "new" / "run.yaml", {"shape": "reel", "clips": ["b.mp4"]}),
                  lambda: later(tmp_path / "runs" / "talk" / "04_render" / "reel" / "tiktok.mp4")):
        touch()
        now = ask("GET", "/api/now")[1]["changed"]
        assert now not in seen
        seen.add(now)


def later(file):
    os.utime(file, ns=(file.stat().st_atime_ns, file.stat().st_mtime_ns + 10 ** 10))


def test_a_video_made_again_is_told_from_the_one_before(ask, tmp_path):
    before = ask("GET", "/api/runs")[1][0]["videos"][0]["made"]
    later(tmp_path / "runs" / "talk" / "04_render" / "reel" / "tiktok.mp4")
    assert ask("GET", "/api/runs")[1][0]["videos"][0]["made"] > before > 0


def test_a_video_says_which_moment_it_shows_and_whether_it_is_whole(ask, tmp_path):
    talk = tmp_path / "runs" / "talk"
    page = {"videos": [{"name": f"clip-{i}", "picks": [{"clip": "a.mp4", "says_for": [start, 9]}]} for i, start in ((1, 4.5), (2, 1), (3, 7))], "by_hand": []}
    for name in ("clip-1", "clip-2"):
        (talk / "04_render" / name).mkdir()
        (talk / "04_render" / name / "tiktok.mp4").write_bytes(b"x")
    (talk / "05_post" / "review.html").write_text(f"const run = {json.dumps(page)}\n", "utf-8")
    later(talk / "04_render" / "clip-2" / "tiktok.mp4")
    shown = ask("GET", "/api/runs")[1][0]["videos"]
    assert [(v["moment"], v["whole"]) for v in shown] == [("a.mp4 4.5", True), ("a.mp4 1.0", False), ("a.mp4 7.0", False)]


@pytest.fixture
def heard(tmp_path):
    words = [[w, 1 + i * 0.5, 1.4 + i * 0.5, 0.9] for i, w in enumerate("Somebody said this. Then that.".split())]
    note = tmp_path / "runs" / "talk" / "01_watch" / "a.mp4.json"
    note.parent.mkdir()
    note.write_text(json.dumps({"file": "a.mp4", "width": 1920, "height": 1080, "fps": 30, "duration": 20, "hdr": False, "words": words, "level": [-20] * 400, "stamp": [1, 2]}), "utf-8")


def test_what_was_said_can_be_read(ask, heard):
    status, told = ask("GET", "/api/runs/talk/said")
    assert status == 200 and [line["text"] for line in told[0]["lines"]] == ["Somebody said this.", "Then that."]


def test_a_recording_not_heard_yet_is_said_plainly(ask):
    assert ask("GET", "/api/runs/talk/said") == (400, {"error": "a.mp4 has not been heard yet"})


def test_a_change_is_seen_before_it_is_made(ask, heard, tmp_path):
    before = (tmp_path / "runs" / "talk" / "02_pick" / "picks.yaml").read_bytes()
    status, plan = ask("POST", "/api/runs/talk/plan", {"picks": [{"clip": "a.mp4", "start": 0.9, "end": 3.6, "title": "Look"}], "style": {}})
    assert status == 200 and plan["picks"][0]["says"] == "Somebody said this. Then that."
    assert ask("GET", f"/words/{plan['apps']['tiktok'][0]['words']}.png")[1][:4] == b"\x89PNG"
    assert (tmp_path / "runs" / "talk" / "02_pick" / "picks.yaml").read_bytes() == before
    assert ask("GET", "/words/gone.png")[0] == 404


def test_a_moment_that_cannot_be_shown_is_named(ask, heard):
    assert ask("POST", "/api/runs/talk/plan", {"picks": [{"clip": "a.mp4", "start": 5, "end": 3}], "style": {}}) == (400, {"error": "a.mp4 from 5 to 3 is not a moment in it"})


def test_the_crop_of_a_new_moment_is_worked_out_when_nothing_else_runs(ask, heard, monkeypatch, tmp_path):
    shot = {"at": 0.9, "layout": "full", "crops": [[10, 0, 608, 1080]], "moves": [], "faces": 1, "title": 380, "text": 1190}
    monkeypatch.setattr(clip.frame, "frames", lambda heard, picks: [[shot]])
    moment = {"clip": "a.mp4", "start": 0.9, "end": 3.6}
    assert ask("POST", "/api/runs/talk/frame", {"pick": moment})[0] == 200
    assert ask("POST", "/api/runs/talk/plan", {"picks": [moment], "style": {}})[1]["parts"][0]["crops"] == [[10, 0, 608, 1080]]
    monkeypatch.setattr(studio, "ENGINE", [sys.executable, "-c", "import time; time.sleep(3)"])
    ask("POST", "/api/runs/talk/picks", PICKS)
    assert ask("POST", "/api/runs/talk/frame", {"pick": moment})[0] == 409
    ask("POST", "/api/job/stop", {})


def test_a_crop_moved_by_hand_is_made(ask, heard, tmp_path):
    shot = {"at": 0.9, "layout": "full", "crops": [[10, 0, 608, 1080]], "moves": [], "faces": 1, "title": 380, "text": 1190}
    ask("POST", "/api/runs/talk/picks", {"picks": [{"clip": "a.mp4", "start": 0.9, "end": 3.6, "shots": [shot]}], "runners_up": []})
    finished(ask)
    run = tmp_path / "runs" / "talk"
    assert clip.read(run / "03_frame" / "frames.yaml")[0]["shots"][0]["crops"] == [[10, 0, 608, 1080]]
    assert "shots" not in clip.read(run / "02_pick" / "picks.yaml", typed=True)["picks"][0]


def test_the_step_a_long_job_is_in_is_always_told(ask, monkeypatch):
    monkeypatch.setattr(studio, "ENGINE", [sys.executable, "-c", "print('watch'); print('render'); [print('  line', i) for i in range(200)]"])
    ask("POST", "/api/runs/talk/picks", PICKS)
    lines = finished(ask)["lines"]
    assert lines[:2] == ["watch", "render"] and lines[-1] == "  line 199" and len(lines) == 82


def test_one_clip_of_several_is_planned_alone(ask, heard):
    picks = [{"clip": "a.mp4", "start": 0.9, "end": 2.5}, {"clip": "a.mp4", "start": 2.4, "end": 3.6}]
    plan = ask("POST", "/api/runs/talk/plan", {"picks": picks, "style": {}, "only": 1})[1]
    assert {p["pick"] for p in plan["parts"]} == {1} and len(plan["picks"]) == 2


def test_the_page_knows_whose_name_the_apps_show(ask, tmp_path):
    assert ask("GET", "/api/runs")[1][0]["handle"] == "yourname"
    (tmp_path / "runs" / "talk" / "05_post" / "review.html").write_text(f"const run = {json.dumps({'videos': [], 'by_hand': [], 'handle': 'someone'})}\n", "utf-8")
    assert ask("GET", "/api/runs")[1][0]["handle"] == "someone"


def test_a_browser_that_hangs_up_is_no_alarm_and_a_real_fault_is(capsys):
    server = studio.serve(0)
    for fault in (ConnectionResetError("gone"), ValueError("broken")):
        try:
            raise fault
        except Exception:
            server.handle_error(None, ("127.0.0.1", 1))
    server.server_close()
    told = capsys.readouterr().err
    assert "gone" not in told and "broken" in told


def test_a_long_recording_is_given_in_pieces_so_no_connection_stays_taken(ask, tmp_path):
    (tmp_path / "a.mp4").write_bytes(bytes(range(256)) * 20_000)
    status, first = ask("GET", "/source/talk/a.mp4", Range="bytes=0-")
    assert status == 206 and len(first) == studio.PIECE < 5_120_000
    assert ask("GET", "/source/talk/a.mp4", Range=f"bytes={5_120_000 - 3}-") == (206, bytes([253, 254, 255]))
    assert len(ask("GET", "/source/talk/a.mp4")[1]) == 5_120_000


def test_records_are_kept_in_a_file_that_can_be_read(ask):
    assert ask("GET", "/api/records") == (200, {"version": "", "records": None})
    status, first = ask("POST", "/api/records", {"version": "", "records": {"videos": [{"id": "a", "title": "Für Zoë"}]}})
    assert status == 200 and "Für Zoë" in studio.RECORDS.read_text("utf-8")
    assert ask("GET", "/api/records")[1] == {"version": first["version"], "records": {"videos": [{"id": "a", "title": "Für Zoë"}]}}
    assert [f.name for f in studio.RECORDS.parent.iterdir()] == ["records.json"]


def test_records_saved_from_an_old_state_are_refused_and_nothing_is_lost(ask):
    first = ask("POST", "/api/records", {"version": "", "records": {"name": "Ada"}})[1]["version"]
    second = ask("POST", "/api/records", {"version": first, "records": {"name": "Bea"}})[1]["version"]
    assert ask("POST", "/api/records", {"version": first, "records": {"name": "Cy"}})[0] == 409
    assert ask("GET", "/api/records")[1] == {"version": second, "records": {"name": "Bea"}}


def test_records_that_cannot_be_read_are_named_and_never_written_over(ask):
    studio.RECORDS.parent.mkdir()
    studio.RECORDS.write_text('{"videos": [', "utf-8")
    status, told = ask("GET", "/api/records")
    assert status == 500 and str(studio.RECORDS) in told["error"]
    assert ask("POST", "/api/records", {"version": "", "records": {"name": "Ada"}})[0] == 500
    assert studio.RECORDS.read_text("utf-8") == '{"videos": ['


def test_only_records_are_kept_as_records(ask):
    assert ask("POST", "/api/records", {"version": "", "records": ["a"]})[0] == 400
    assert not studio.RECORDS.exists()


@pytest.fixture
def full(ask, tmp_path):
    def file(path, size, old=False):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(bytes(size))
        for each in (path, path.parent) if old else ():
            os.utime(each, (1, 1))
        return path
    own, dropped, shared = file(tmp_path / "films" / "mine.mp4", 50), file(tmp_path / "uploads" / "talk-1" / "a.mp4", 1000), file(tmp_path / "uploads" / "both-1" / "b.mp4", 2000)
    clip.write(tmp_path / "runs" / "talk" / "run.yaml", {"shape": "reel", "clips": [str(own), str(dropped), str(shared)]})
    clip.write(tmp_path / "runs" / "second" / "run.yaml", {"shape": "reel", "clips": [str(shared)]})
    file(tmp_path / "parts" / "talk" / "piece.mp4", 300)
    file(tmp_path / "parts" / "talk" / "made.json", 2)
    file(tmp_path / "parts" / "long-gone" / "piece.mp4", 70)
    file(tmp_path / "uploads" / "nobody-1" / "c.mp4", 4000, old=True)
    file(tmp_path / "uploads" / "arriving-1" / "d.mp4", 5000)
    return tmp_path


def test_it_says_what_takes_up_how_much(ask, full):
    told = ask("GET", "/api/disk")[1]
    talk = next(r for r in told["runs"] if r["name"] == "talk")
    assert (talk["working"], talk["copies"]) == (302, 1000) and talk["videos"] > 100
    assert next(r for r in told["runs"] if r["name"] == "second")["copies"] == 0
    assert told["working"] == 372 and told["free"] > 0
    assert [(s["name"], s["files"], s["size"]) for s in told["spare"]] == [("nobody-1", ["c.mp4"], 4000)]


def test_a_deleted_run_takes_its_copies_with_it_and_nothing_else(ask, full):
    assert ask("POST", "/api/runs/talk/delete", {})[0] == 200
    left = sorted(f.relative_to(full).as_posix() for f in full.rglob("*") if f.is_file())
    assert left == ["films/mine.mp4", "parts/long-gone/piece.mp4", "runs/second/run.yaml", "uploads/arriving-1/d.mp4", "uploads/both-1/b.mp4", "uploads/nobody-1/c.mp4"]
    assert [r["name"] for r in ask("GET", "/api/runs")[1]] == ["second"]
    assert ask("POST", "/api/runs/second/delete", {})[0] == 200 and not (full / "uploads" / "both-1").exists()


def test_a_recording_a_damaged_run_may_need_is_kept(ask, full):
    (full / "runs" / "second" / "run.yaml").write_text(f"shape: reel\n clips: [{(full / 'uploads' / 'talk-1' / 'a.mp4').as_posix()}\n", "utf-8")
    ask("POST", "/api/runs/talk/delete", {})
    assert (full / "uploads" / "talk-1" / "a.mp4").exists()


def test_working_files_go_and_the_notes_that_save_work_stay(ask, full):
    assert ask("POST", "/api/disk/tidy", {})[0] == 200
    assert sorted(f.relative_to(full / "parts").as_posix() for f in (full / "parts").rglob("*")) == ["talk", "talk/made.json"]
    assert (full / "runs" / "talk" / "04_render" / "reel" / "tiktok.mp4").exists()


def test_a_recording_no_video_uses_can_be_deleted_and_no_other(ask, full):
    assert ask("POST", "/api/disk/spare", {"name": "nobody-1"})[0] == 200 and not (full / "uploads" / "nobody-1").exists()
    for name in ("both-1", "talk-1", "arriving-1", "../films", "..", ""):
        assert ask("POST", "/api/disk/spare", {"name": name})[0] == 404
    assert len(list(full.rglob("*.mp4"))) == 7


@pytest.mark.parametrize("path", ["/api/runs/talk/delete", "/api/disk/tidy", "/api/disk/spare"])
def test_nothing_is_deleted_while_a_job_runs(ask, full, monkeypatch, path):
    monkeypatch.setattr(studio, "ENGINE", [sys.executable, "-c", "import time; time.sleep(30)"])
    studio.job.start([])
    before = sorted(full.rglob("*"))
    assert ask("POST", path, {"name": "nobody-1"})[0] == 409
    studio.job.stop()
    assert sorted(full.rglob("*")) == before


@pytest.mark.parametrize("name", ["%2e%2e", "nothing", ".", "%2e%2e%2ffilms"])
def test_only_a_run_can_be_deleted(ask, full, name):
    assert ask("POST", f"/api/runs/{name}/delete", {})[0] == 404
    assert (full / "films" / "mine.mp4").exists() and (full / "runs" / "talk").exists()


def test_a_run_with_an_open_file_is_left_whole(ask, full, monkeypatch):
    monkeypatch.setattr(studio.disk, "TRIES", 1)
    monkeypatch.setattr(studio.disk.Path, "rename", lambda *_: (_ for _ in ()).throw(PermissionError("in use")))
    status, told = ask("POST", "/api/runs/talk/delete", {})
    assert status == 409 and "open" in told["error"]
    assert (full / "uploads" / "talk-1" / "a.mp4").exists() and (full / "parts" / "talk" / "piece.mp4").exists() and (full / "runs" / "talk" / "run.yaml").exists()


def test_a_crop_worked_out_for_a_deleted_run_is_forgotten(ask, full, monkeypatch):
    talk, second = full / "runs" / "talk", full / "runs" / "second"
    monkeypatch.setattr(studio.preview, "FRAMED", {"a": (talk, {}, []), "b": (second, {}, [])})
    ask("POST", "/api/runs/talk/delete", {})
    assert list(studio.preview.FRAMED) == ["b"]
