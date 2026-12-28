import json
import os
import shutil
import subprocess
from pathlib import Path

import cv2
import numpy as np
import pytest
import yaml

import clip
from clipper import media, render

WORDS = "Did you know this actually works? It does. Now look at the second part, because it is even better than that."


@pytest.fixture(scope="module")
def run(tmp_path_factory):
    home = tmp_path_factory.mktemp("home")
    old = clip.RUNS, clip.PARTS
    clip.RUNS, clip.PARTS = home / "runs", home / "parts"
    (home / "talk").mkdir()
    media.ffmpeg("-f", "lavfi", "-i", "testsrc2=s=1280x720:r=30:d=12", "-f", "lavfi", "-i", "sine=440:r=48000:d=12", "-ac", 2, home / "talk" / "talk.mp4")
    (home / "brief.md").write_text('---\ncampaign: Test\nplatforms: [tiktok, shorts]\nseconds: [5, 20]\nhashtags: [Asked]\ndisclosure: "#ad"\n---\n', "utf-8")
    made = clip.start([home / "talk"], "reel", home / "brief.md")
    words = [[w, 0.5 + i * 0.4, 0.88 + i * 0.4, 0.9] for i, w in enumerate(WORDS.split())]
    watched = media.probe(home / "talk" / "talk.mp4") | {"language": "en", "words": words, "level": [-20] * 240, "motion": []}
    (made / "01_watch").mkdir()
    (made / "01_watch" / "talk.mp4.json").write_text(json.dumps(watched), "utf-8")
    clip.rendered(made)
    clip.posted(made)
    yield made
    clip.RUNS, clip.PARTS = old


def test_a_run_leaves_every_file_a_creator_needs(run):
    assert sorted(p.name for p in (run / "04_render" / "reel").iterdir()) == ["captions.srt", "clean.mp4", "cutlist.edl", "shorts.mp4", "tiktok.mp4"]
    assert sorted(p.name for p in (run / "05_post" / "reel").iterdir()) == ["post.md", "shorts-cover.jpg", "tiktok-cover.jpg"]
    assert (run / "05_post" / "check.md").read_text("utf-8").splitlines()[0] == "pass"
    assert "#ad Did you know this actually works?\n\n#Asked" in (run / "05_post" / "reel" / "post.md").read_text("utf-8")
    assert "__RUN__" not in (run / "05_post" / "review.html").read_text("utf-8")


def test_the_storyboard_shows_every_shot_above_the_picture_it_was_cut_from(run, capfd):
    clip.storyboard(run)
    assert capfd.readouterr().err == ""
    board = cv2.imread(str(run / "03_frame" / "storyboard.jpg"))
    x, y, w, h = clip.framed(run)[0][0]["crops"][0]
    assert board.shape == (844, 2160, 3)
    assert (board[640 + round((y + h / 2) * 360 / 1280), round(x * 360 / 1280)] > 180).all()


def test_both_storyboard_pictures_are_from_the_same_moment(run):
    talk = clip.watched(run)["talk.mp4"]
    tile = render.still(talk, {"layout": "fit", "crops": [[0, 0, 1280, 720]], "moves": []}, 3.12)[656:1264]
    strip = clip.outlined(talk, {"crops": [], "moves": []}, 3.12)[:202]
    assert np.abs(cv2.resize(tile, (360, 202), interpolation=cv2.INTER_AREA).astype(int) - strip).mean() < 4


def test_changing_the_post_text_does_not_render_again(run):
    video, note = run / "04_render" / "reel" / "tiktok.mp4", run / "05_post" / "posts.yaml"
    before = video.stat().st_mtime_ns
    posts = yaml.safe_load(note.read_text("utf-8"))
    posts[0]["text"] = "My own words"
    clip.write(note, posts)
    clip.rendered(run)
    clip.posted(run)
    assert video.stat().st_mtime_ns == before
    assert "#ad My own words" in (run / "05_post" / "reel" / "post.md").read_text("utf-8")


def test_changing_the_words_on_screen_renders_again(run):
    video, note = run / "04_render" / "reel" / "tiktok.mp4", run / "02_pick" / "picks.yaml"
    before = video.stat().st_mtime_ns
    picks = yaml.safe_load(note.read_text("utf-8"))
    picks["picks"][0]["title"] = "It works"
    clip.write(note, picks)
    clip.rendered(run)
    assert video.stat().st_mtime_ns > before


def test_a_moment_added_by_hand_needs_only_its_clip_and_times(run):
    note = run / "02_pick" / "picks.yaml"
    before = note.read_text("utf-8")
    clip.write(note, {"picks": [{"clip": "talk.mp4", "start": 3.6, "end": 4.9}]})
    assert [(p["says"], p["title"], p["layout"]) for p in clip.picked(run)] == [("Now look at", "", "auto")]
    note.write_text(before, "utf-8")


def test_words_in_the_same_corner_share_a_line():
    marks = clip.marks(Path("runs/a"), {"mark": "@me", "mark_at": "top left"}, {"disclosure": "#ad", "watermark": "logo.png", "watermark_at": "top right"})
    assert marks == [("mark", "#ad @me", "top left"), ("mark", str(Path("runs/a/logo.png")), "top right")]
    assert clip.marks(Path("runs/a"), {"mark": "", "mark_at": "top left"}, {"disclosure": "", "watermark": "", "watermark_at": ""}) == []


@pytest.mark.parametrize("dropped", ["mine", "mine/a.mp4"])
def test_a_filled_in_brief_lying_next_to_the_clips_is_used(dropped, tmp_path, monkeypatch):
    monkeypatch.setattr(clip, "RUNS", tmp_path / "runs")
    (tmp_path / "mine").mkdir()
    (tmp_path / "mine" / "a.mp4").touch()
    (tmp_path / "mine" / "logo.png").touch()
    (tmp_path / "mine" / "brief.md").write_text("---\nplatforms: [reels]\nwatermark: logo.png\n---\n", "utf-8")
    made = clip.start([tmp_path / dropped], "clips")
    assert clip.brief(made)["platforms"] == ["reels"] and (made / "logo.png").exists()


def test_the_tool_finds_its_own_packages_whichever_python_starts_it():
    bare = [shutil.which("python", path=os.pathsep.join(p for p in os.environ["PATH"].split(os.pathsep) if ".clipping-engine" not in p)), "-I"]
    if subprocess.run([*bare, "-c", "import cv2"], capture_output=True).returncode == 0:
        pytest.skip("this python has the packages already")
    told = subprocess.run([*bare, clip.__file__, "--help"], capture_output=True, text=True)
    assert "Clips in, vertical videos out." in told.stdout


def test_a_second_run_with_the_same_name_gets_its_own_folder(run):
    source = clip.read(run / "run.yaml")["clips"][0]
    names = [clip.start([Path(source)], "clips").name for _ in range(2)]
    assert names[0].endswith("-talk-v2") and names[1].endswith("-talk-v3")
