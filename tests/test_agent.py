import asyncio
import json
import sys
import time

import pytest
from mcp import Client

import agent
import clip
import studio


@pytest.fixture
def use(tmp_path, monkeypatch):
    monkeypatch.setattr(studio, "RUNS", tmp_path / "runs")
    monkeypatch.setattr(studio, "ENGINE", [sys.executable, "-c", "print('runs/made'); print('watch')"])
    monkeypatch.setattr(studio, "job", studio.Job())
    monkeypatch.setattr(studio, "PORT", 18790)
    monkeypatch.setattr(studio, "RECORDS", tmp_path / "records.json")
    run = tmp_path / "runs" / "talk"
    clip.write(run / "run.yaml", {"shape": "reel", "clips": [str(tmp_path / "a.mp4")]})
    clip.write(run / "02_pick" / "picks.yaml", {"picks": [{"clip": "a.mp4", "start": 1, "end": 4, "says": "one"}], "runners_up": []})
    (run / "01_watch").mkdir()
    (run / "01_watch" / "a.mp4.txt").write_text("0:01  one two", "utf-8")
    (tmp_path / "a.mp4").write_bytes(b"x")

    def call(tool, **asked):
        async def go():
            async with Client(agent.server) as client:
                return await client.call_tool(tool, asked)
        got = asyncio.run(go())
        return got.content[0].text if got.is_error else got.structured_content or json.loads(got.content[0].text)
    yield call
    agent.stop()


def finished(use):
    for _ in range(100):
        if not (now := use("progress"))["running"]:
            return now
        time.sleep(0.05)


def test_an_agent_can_make_videos_and_follow_them(use, tmp_path):
    use("make_videos", path=str(tmp_path / "a.mp4"), shape="clips")
    assert finished(use)["run"] == "made"
    assert "Z:/nowhere" in use("make_videos", path="Z:/nowhere")


def test_an_agent_reads_what_was_said_and_picks_other_moments(use, tmp_path):
    told = use("read_videos", name="talk")
    assert told["said"] == {"a.mp4": "0:01  one two"} and told["moments"][0]["says"] == "one"
    use("choose_moments", name="talk", moments=[{"clip": "a.mp4", "start": 5, "end": 9, "title": "Better"}])
    finished(use)
    kept = clip.read(tmp_path / "runs" / "talk" / "02_pick" / "picks.yaml", typed=True)
    assert [p["title"] for p in kept["picks"]] == ["Better"] and [p["says"] for p in kept["runners_up"]] == ["one"]


def test_an_agent_can_leave_dull_parts_out_of_a_moment(use, tmp_path):
    use("choose_moments", name="talk", moments=[{"clip": "a.mp4", "start": 1, "end": 9, "without": [[3, 4.5]]}])
    finished(use)
    assert clip.read(tmp_path / "runs" / "talk" / "02_pick" / "picks.yaml", typed=True)["picks"][0]["without"] == [[3.0, 4.5]]


def test_an_agent_sets_the_caption_style(use):
    use("style_captions", name="talk", background="#ffe14a")
    finished(use)
    assert use("list_videos")["result"][0]["style"]["background"] == "#ffe14a"
    assert "not a colour" in use("style_captions", name="talk", background="yellow")


def test_an_agent_is_told_which_run_is_damaged(use, tmp_path):
    damaged = tmp_path / "runs" / "damaged"
    clip.write(damaged / "run.yaml", {"shape": "reel", "clips": ["a.mp4"]})
    clip.write(damaged / "02_pick" / "picks.yaml", ["one"])
    told = {r["name"]: r for r in use("list_videos")["result"]}
    assert "broken" not in told["talk"] and "folder" in told["damaged"]["broken"]


def test_tools_that_only_read_say_so():
    async def go():
        async with Client(agent.server) as client:
            return (await client.list_tools()).tools
    told = {t.name: t.annotations.read_only_hint for t in asyncio.run(go())}
    assert told == {"make_videos": False, "progress": True, "list_videos": True, "read_videos": True, "past_results": True, "choose_moments": False, "style_captions": False}


def test_an_agent_sees_how_earlier_clips_did_and_nothing_else_of_mine(use):
    assert use("past_results")["result"] == []
    about = {"seconds": 21.4, "score": 70, "title": "Hey", "says": "One. Two."}
    posts = [{"id": "a", "kind": "tiktok", "status": "Published", "date": "2026-12-01", "text": "Private", "views": 1200, "counted": "2026-12-09", "about": about}, {"id": "b", "kind": "news", "status": "Draft", "text": "Private"}]
    studio.RECORDS.write_text(json.dumps({"posts": posts, "deals": [{"company": "Private"}]}), "utf-8")
    assert use("past_results")["result"] == [{"app": "tiktok", "views": 1200, "went_out": "2026-12-01", "counted": "2026-12-09"} | about]
