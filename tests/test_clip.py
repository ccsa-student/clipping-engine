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
    assert posts[0]["text"] == ""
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


def test_a_caption_style_renders_again_and_going_back_restores_the_apps_own(run):
    video, note = run / "04_render" / "reel" / "tiktok.mp4", run / "style.yaml"
    shutil.copy(clip.ROOT / "studio" / "inter" / "Inter.ttf", clip.FONTS / "Mine.ttf")
    before = video.stat().st_mtime_ns
    clip.write(note, {"font": "Mine.ttf", "background": "#ff00ff", "titles": False}, clip.STYLE_NOTE)
    clip.rendered(run)
    clip.posted(run)
    assert video.stat().st_mtime_ns > before
    picture = next(media.frames(media.probe(video), 2, 2.1, 30, 1080))
    assert ((picture[..., 0] > 200) & (picture[..., 1] < 60) & (picture[..., 2] > 200)).sum() > 5000
    note.unlink()
    assert clip.looks(clip.style(run)) == clip.look.platforms()
    clip.rendered(run)


@pytest.mark.parametrize("asked, told", [({"font": "Gone.ttf"}, "Gone.ttf is not in"), ({"background": "pinkish"}, "pinkish is not a colour"), ({"font": "Broken.ttf"}, "Broken.ttf is not a font")])
def test_a_style_that_cannot_be_used_is_named(asked, told, tmp_path):
    (clip.FONTS / "Broken.ttf").write_bytes(b"not a font")
    clip.write(tmp_path / "style.yaml", asked)
    with pytest.raises(SystemExit, match=told):
        clip.looks(clip.style(tmp_path))


def test_a_new_run_starts_with_the_style_that_was_kept(run, tmp_path):
    clip.write(clip.STYLE, {"background": "#ffe14a"})
    made = clip.start([run.parents[1] / "talk"], "reel")
    clip.STYLE.unlink()
    assert clip.style(made)["background"] == "#ffe14a"
    shutil.rmtree(made)


@pytest.fixture
def picks(run):
    note = run / "02_pick" / "picks.yaml"
    before = note.read_text("utf-8")
    yield lambda *lines: note.write_text("picks:\n" + "".join(f"- clip: talk.mp4\n  {line}\n" for line in lines), "utf-8")
    note.write_text(before, "utf-8")


def test_a_moment_added_by_hand_needs_only_its_clip_and_times(run, picks):
    picks("start: 0:03.6\n  end: 4.9")
    assert [(p["start"], p["says"], p["title"], p["layout"]) for p in clip.picked(run)] == [(3.6, "Now look at", "", "auto")]


def test_a_moment_that_ends_after_its_clip_ends_with_it(run, picks):
    picks("start: 10\n  end: 20")
    assert clip.picked(run)[0]["end"] == pytest.approx(12, abs=0.05)


@pytest.mark.parametrize("line, told", [
    ("start: 5\n  end: 3", "talk.mp4 from 5 to 3"),
    ("start: 30\n  end: 40", "talk.mp4 from 30 to 40"),
    ("start: soon\n  end: 3", "talk.mp4 from soon to 3"),
    ("start: 1\n  end: 3\n  layout: cam_left", "cam_left"),
])
def test_a_moment_that_cannot_be_is_named(line, told, run, picks):
    picks(line)
    with pytest.raises(SystemExit, match=told):
        clip.picked(run)


def test_no_moments_left_is_said_plainly(run, picks):
    (run / "02_pick" / "picks.yaml").write_text("picks: []", "utf-8")
    with pytest.raises(SystemExit, match="no moments"):
        clip.picked(run)


@pytest.mark.parametrize("typed, kept", [
    ("Stop buying cheap microphones. #podcast #fyp", "Stop buying cheap microphones. #podcast #fyp"),
    ("Rust vs Go: who wins", "Rust vs Go: who wins"),
    ("@caleb said {this}", "@caleb said {this}"),
    ('"Nobody" told me', '"Nobody" told me'),
    ("'it''s fine'", "it's fine"),
    ("2027", "2027"),
    ("", ""),
])
def test_text_is_read_the_way_it_was_typed(typed, kept, tmp_path):
    note = tmp_path / "posts.yaml"
    note.write_text(f"- video: reel\n  title: {typed}\n  hashtags: #podcast #fyp\n  text: {typed}\n", "utf-8")
    entry, = clip.read(note, typed=True)
    assert entry["title"] == entry["text"] == kept and entry["hashtags"] == ["#podcast", "#fyp"]


def test_text_over_several_lines_survives_being_written_and_read(tmp_path):
    clip.write(tmp_path / "posts.yaml", [{"text": "First: line\n\nsecond #one", "cover": {"at": None, "title": ""}}])
    assert clip.read(tmp_path / "posts.yaml", typed=True) == [{"text": "First: line\n\nsecond #one", "cover": {"at": None, "title": ""}}]


def test_equal_values_are_written_out_each_time(tmp_path):
    clip.write(tmp_path / "posts.yaml", [clip.post.BLANK | {"video": v} for v in ("clip-1", "clip-2")])
    text = (tmp_path / "posts.yaml").read_text("utf-8")
    assert "&" not in text and "*" not in text and text.count("hashtags: []") == 2


def test_a_file_that_cannot_be_read_is_named_with_the_line(tmp_path):
    (tmp_path / "picks.yaml").write_text("picks:\n- clip: a.mp4\n   start: 1\n", "utf-8")
    with pytest.raises(SystemExit, match="(?s)picks.yaml.*line 3"):
        clip.read(tmp_path / "picks.yaml")


def test_a_brief_may_be_filled_in_loosely(tmp_path):
    (tmp_path / "brief.md").write_text("""---
platforms: Instagram, youtube
seconds: up to 30
hashtags: [#wayin, WayinVideo]
mentions: [@caleb]
say: Link in bio
disclosure: #ad
avoid: damn
payout: $5 to $350
per_1000_views: $1.50
campaign: Caleb: spring
---
""", "utf-8")
    told = clip.brief(tmp_path)
    assert told["platforms"] == ["reels", "shorts"] and told["seconds"] == [1, 30] and told["payout"] == [5, 350] and told["per_1000_views"] == 1.5
    assert told["hashtags"] == ["#wayin", "WayinVideo"] and told["mentions"] == ["@caleb"] and told["say"] == ["Link in bio"] and told["avoid"] == ["damn"]
    assert told["disclosure"] == "#ad" and told["campaign"] == "Caleb: spring"
    (tmp_path / "brief.md").write_text("---\nplatforms: [snapchat]\n---\n", "utf-8")
    with pytest.raises(SystemExit, match="snapchat"):
        clip.brief(tmp_path)


def test_text_stays_with_its_moment_when_moments_are_removed_or_moved(tmp_path):
    first, second, third = ([{"clip": "a.mp4", "start": s + 0.5, "says_for": [s, s + 5]}] for s in (1, 20, 40))
    note = tmp_path / "posts.yaml"
    entries = clip.entries(note, [("clip-1", first), ("clip-2", second), ("clip-3", third)])
    entries[0]["text"], entries[1]["text"] = "about the first", "about the second"
    clip.write(note, entries)
    now = clip.entries(note, [("clip-1", third), ("clip-2", second)])
    assert [(e["video"], e["text"]) for e in now] == [("clip-1", ""), ("clip-2", "about the second"), ("not used", "about the first")]
    clip.write(note, now)
    assert clip.entries(note, [("clip-1", first)])[0]["text"] == "about the first"


def test_a_reel_keeps_its_text_whatever_comes_first(tmp_path):
    first, second = ({"clip": "a.mp4", "start": s, "says_for": [s, s + 5]} for s in (1, 20))
    entries = clip.entries(tmp_path / "posts.yaml", [("reel", [first, second])])
    entries[0]["text"] = "mine"
    clip.write(tmp_path / "posts.yaml", entries)
    assert clip.entries(tmp_path / "posts.yaml", [("reel", [second])])[0]["text"] == "mine"


def test_files_without_a_picture_are_left_out_and_long_names_are_cut(run, tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(clip, "RUNS", tmp_path / "runs")
    talk = tmp_path / ("My very long video title that goes on " * 3 + ".mp4")
    shutil.copy(clip.read(run / "run.yaml")["clips"][0], talk)
    (tmp_path / "._talk.mov").write_bytes(b"no video")
    made = clip.start([talk, tmp_path / "._talk.mov"], "reel")
    assert clip.read(made / "run.yaml")["clips"] == [str(talk)] and len(made.name) < 55
    assert "._talk.mov" in capsys.readouterr().out
    with pytest.raises(SystemExit, match="No video"):
        clip.start([tmp_path / "._talk.mov"], "reel")


def test_a_clip_that_was_exported_again_is_listened_to_again(run, tmp_path, monkeypatch):
    monkeypatch.setattr(clip, "RUNS", tmp_path / "runs")
    talk, heard = tmp_path / "talk.mp4", []
    shutil.copy(clip.read(run / "run.yaml")["clips"][0], talk)
    monkeypatch.setattr(clip.watch, "watch", lambda file, names: heard.append(file) or media.probe(file) | {"words": [], "level": [-20], "motion": [], "language": "en"})
    made = clip.start([talk], "reel")
    clip.watched(made), clip.watched(made)
    assert len(heard) == 1
    media.ffmpeg("-f", "lavfi", "-i", "testsrc2=s=640x360:r=30:d=5", talk)
    assert clip.watched(made)["talk.mp4"]["width"] == 640 and len(heard) == 2


def test_a_moved_clip_is_found_at_its_new_place_and_not_needed_for_the_text(run, picks):
    note, clips = run / "run.yaml", clip.read(run / "run.yaml")
    old = Path(clips["clips"][0])
    new = old.with_name("elsewhere") / old.name
    clip.storyboard(run)
    new.parent.mkdir()
    old.rename(new)
    clip.storyboard(run)
    clip.rendered(run)
    clip.posted(run)
    clip.write(note, clips | {"clips": [str(new)]})
    assert clip.watched(run)["talk.mp4"]["file"] == str(new)
    new.rename(old)
    clip.write(note, clips)


def test_videos_of_moments_that_are_gone_are_removed(tmp_path):
    for name in ("clip-1", "clip-2", "clip-3", "mine"):
        (tmp_path / name).mkdir()
    clip.only(tmp_path, ["clip-1", "clip-2"])
    assert sorted(p.name for p in tmp_path.iterdir()) == ["clip-1", "clip-2", "mine"]


def test_words_in_the_same_corner_share_a_line(tmp_path):
    own, terms = {"mark": "@me", "mark_at": "top left"}, {"disclosure": "#ad", "watermark": "Logo.PNG", "watermark_at": "top right"}
    with pytest.raises(SystemExit, match="Logo.PNG"):
        clip.marks(tmp_path, own, terms)
    (tmp_path / "Logo.PNG").touch()
    assert clip.marks(tmp_path, own, terms) == [("mark", "#ad @me", "top left"), ("mark", str(tmp_path / "Logo.PNG"), "top right")]
    assert clip.marks(tmp_path, {"mark": "", "mark_at": "top left"}, {"disclosure": "", "watermark": "", "watermark_at": ""}) == []


@pytest.mark.parametrize("dropped", ["mine", "mine/a.mp4"])
def test_a_filled_in_brief_lying_next_to_the_clips_is_used(dropped, run, tmp_path, monkeypatch):
    monkeypatch.setattr(clip, "RUNS", tmp_path / "runs")
    (tmp_path / "mine").mkdir()
    shutil.copy(clip.read(run / "run.yaml")["clips"][0], tmp_path / "mine" / "a.mp4")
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
