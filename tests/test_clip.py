import json
import os
import shutil
import subprocess
import sys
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
    assert sorted(p.name for p in (run / "04_render" / "reel").iterdir()) == ["captions.srt", "clean.mp4", "cutlist.edl", "premiere.otio", "resolve.otio", "shorts.mp4", "tiktok.mp4"]
    assert sorted(p.name for p in (run / "05_post" / "reel").iterdir()) == ["post.md", "shorts-cover.jpg", "tiktok-cover.jpg"]
    assert (run / "05_post" / "check.md").read_text("utf-8").splitlines()[0] == "pass"
    assert "#ad Did you know this actually works?\n\n#Asked" in (run / "05_post" / "reel" / "post.md").read_text("utf-8")
    page = (run / "05_post" / "review.html").read_text("utf-8")
    assert "__RUN__" not in page and "__FACES__" not in page and "const face = " in page and "export " not in page


def test_each_editor_gets_the_path_to_the_clips_in_its_own_form(run):
    talk = Path(clip.read(run / "run.yaml")["clips"][0])
    for editor, link in (("premiere", talk.as_uri()), ("resolve", talk.as_posix())):
        cuts = json.loads((run / "04_render" / "reel" / f"{editor}.otio").read_text("utf-8"))["tracks"]["children"][0]["children"]
        assert {c["media_references"]["DEFAULT_MEDIA"]["target_url"] for c in cuts} == {link}


def test_a_video_from_before_gets_the_new_files_without_being_rendered_again(run):
    video, lists = run / "04_render" / "reel" / "tiktok.mp4", run / "04_render" / "reel" / "resolve.otio"
    before = video.stat().st_mtime_ns
    lists.unlink()
    clip.rendered(run)
    assert lists.exists() and video.stat().st_mtime_ns == before


def places(run):
    return [json.loads((run / "04_render" / "reel" / f"{editor}.otio").read_text("utf-8"))["tracks"]["children"][0]["children"][0]
            ["media_references"]["DEFAULT_MEDIA"]["target_url"] for editor in ("premiere", "resolve")]


def test_the_cut_lists_follow_a_clip_to_its_new_place(run, tmp_path):
    note, video = run / "run.yaml", run / "04_render" / "reel" / "tiktok.mp4"
    clips, before = clip.read(note), video.stat().st_mtime_ns
    new = Path(shutil.copy2(clips["clips"][0], tmp_path))
    clip.write(note, clips | {"clips": [str(new)]})
    clip.rendered(run)
    moved = places(run)
    new.unlink()
    clip.rendered(run)
    assert places(run) == moved == [new.as_uri(), new.as_posix()]
    clip.write(note, clips)
    clip.rendered(run)
    assert places(run) != moved and video.stat().st_mtime_ns == before


def test_a_clip_named_from_where_the_program_was_started_is_found_by_the_editors_too(run, monkeypatch):
    note, clips = run / "run.yaml", clip.read(run / "run.yaml")
    talk = Path(clips["clips"][0])
    monkeypatch.chdir(talk.parent)
    clip.write(note, clips | {"clips": [talk.name]})
    clip.rendered(run)
    clip.write(note, clips)
    assert places(run) == [talk.as_uri(), talk.as_posix()]


def test_a_cameras_timecode_reaches_every_cut_list(tmp_path):
    media.ffmpeg("-f", "lavfi", "-i", "testsrc2=s=320x180:r=30:d=4", "-timecode", "10:15:20:00", tmp_path / "cam.mov")
    parts = [{"clip": "cam.mov", "from": 1, "frames": 60, "at": 0}]
    clip.listed(tmp_path, "reel", parts, 30, {"cam.mov": media.probe(tmp_path / "cam.mov")})
    assert "10:15:21:00 10:15:23:00" in (tmp_path / "cutlist.edl").read_text("utf-8")
    for editor in ("premiere", "resolve"):
        shown = json.loads((tmp_path / f"{editor}.otio").read_text("utf-8"))["tracks"]["children"][0]["children"][0]
        assert shown["source_range"]["start_time"]["value"] == ((10 * 60 + 15) * 60 + 21) * 30


@pytest.fixture
def told(run, monkeypatch, capsys):
    def tell(*more):
        monkeypatch.setattr(sys, "argv", ["clip.py", str(run), *more])
        try:
            clip.main()
        except SystemExit as end:
            return end.code, capsys.readouterr().out
        return 0, capsys.readouterr().out
    return tell


def test_a_failed_check_ends_in_a_failure_after_the_page_is_open(run, told, monkeypatch):
    opened, note = [], run / "brief.md"
    monkeypatch.setattr(clip.webbrowser, "open", opened.append)
    before = note.read_text("utf-8")
    note.write_text(before.replace("disclosure:", "say: [a word nobody wrote]\ndisclosure:"), "utf-8")
    code, out = told("--open")
    note.write_text(before, "utf-8")
    assert code == 1 and "fail:" in out and len(opened) == 1
    assert told()[0] == 0


def test_something_unexpected_is_said_in_a_sentence_and_kept_for_whoever_mends_it(run, told, monkeypatch):
    def broken(run):
        raise RuntimeError("first line\nthe disk is full\n")
    with monkeypatch.context() as now:
        now.setattr(clip, "storyboard", broken)
        code, out = told()
    assert code == f"It stopped at frame. RuntimeError: the disk is full. The details are in {run / 'error.txt'}"
    assert "Traceback" in (run / "error.txt").read_text("utf-8") and "in broken" in (run / "error.txt").read_text("utf-8")
    assert told()[0] == 0 and not (run / "error.txt").exists()


def test_a_reason_that_cannot_be_kept_is_still_said_in_a_sentence(run, told, monkeypatch):
    def broken(run):
        (run / "error.txt").mkdir()
        raise OSError("No space left on device")
    with monkeypatch.context() as now:
        now.setattr(clip, "storyboard", broken)
        code, out = told()
    (run / "error.txt").rmdir()
    assert code == "It stopped at frame. OSError: No space left on device."


def test_something_unexpected_before_the_first_stage_is_said_in_a_sentence_too(run, told, monkeypatch, tmp_path, capsys):
    def broken(*asked):
        raise RuntimeError("no luck")
    with monkeypatch.context() as now:
        now.setattr(clip, "marks", broken)
        assert told()[0] == f"It stopped at the start. RuntimeError: no luck. The details are in {run / 'error.txt'}"
        now.setattr(clip, "start", broken)
        now.setattr(sys, "argv", ["clip.py", str(tmp_path)])
        with pytest.raises(SystemExit, match=r"^It stopped at the start\. RuntimeError: no luck\.$"):
            clip.main()


def test_a_missing_ffmpeg_is_said_before_anything_starts(told, monkeypatch):
    monkeypatch.setenv("PATH", "")
    code, out = told()
    assert code.startswith("ffmpeg is missing. Install it") and out == ""


def test_the_reason_a_run_stopped_goes_with_the_next_start_even_if_that_stops_as_well(run, told):
    note = run / "brief.md"
    before = note.read_text("utf-8")
    (run / "error.txt").write_text("old", "utf-8")
    note.write_text(before.replace("[tiktok, shorts]", "[myspace]"), "utf-8")
    code, out = told()
    note.write_text(before, "utf-8")
    assert "myspace" in code and not (run / "error.txt").exists()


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


def test_a_caption_style_renders_again_and_going_back_restores_the_apps_own(run, capsys):
    video, note = run / "04_render" / "reel" / "tiktok.mp4", run / "style.yaml"
    shutil.copy(clip.ROOT / "studio" / "inter" / "Inter.ttf", clip.FONTS / "Mine.ttf")
    before = video.stat().st_mtime_ns
    clip.write(note, {"font": "Mine.ttf", "background": "#ff00ff", "titles": False}, clip.STYLE_NOTE)
    clip.rendered(run)
    said = [line.strip() for line in capsys.readouterr().out.splitlines()]
    assert said[0] == "rendering reel, 1 of 1" and said[-1] == "rendering reel, 1 of 1, 100%"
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


@pytest.mark.parametrize("typed, meant", [("true", True), ("Yes", True), ("false", False), ("no", False), ("", False)])
def test_the_font_goes_on_titles_only_when_asked(tmp_path, typed, meant):
    (tmp_path / "style.yaml").write_text(f"font: Mine.ttf\ntitles: {typed}\n", "utf-8")
    assert clip.style(tmp_path) == {"font": "Mine.ttf", "background": "", "titles": meant}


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


def test_a_note_behind_a_time_is_not_part_of_it(run, picks):
    picks("start: 0:03.6 # after the question\n  end: 4.9 # here")
    assert clip.picked(run)[0]["says"] == "Now look at"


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


def test_a_moment_can_be_given_by_its_first_and_last_words(run, picks):
    picks("start: now look at\n  end: Second part")
    p, = clip.picked(run)
    assert p["says"] == "Now look at the second part," and (p["start"], p["end"]) == (3.69, 6.09)


def test_a_moment_can_start_at_a_time_and_end_on_words(run, picks):
    picks("start: 0:03.6\n  end: the")
    assert clip.picked(run)[0]["says"] == "Now look at the"


@pytest.mark.parametrize("line, told", [
    ("start: it\n  end: 8", "it is said at 0:02, 0:06 in talk.mp4"),
    ("start: now look at\n  end: Did you know", "talk.mp4 from now look at to Did you know"),
    ("start: never said\n  end: 8", "talk.mp4 from never said to 8"),
])
def test_words_that_do_not_name_one_place_are_told(line, told, run, picks):
    picks(line)
    with pytest.raises(SystemExit, match=told):
        clip.picked(run)


@pytest.mark.parametrize("typed, left_out", [
    ("[[2.1, 2.9]]", [[2.1, 2.9]]),
    ("[0:02.1-0:02.9]", [[2.1, 2.9]]),
    ("[[2.5, 2.9], [2.1, 2.6], [40, 50]]", [[2.1, 2.9]]),
    ("[[0, 1]]", [[0.4, 1]]),
    ("[]", []),
    ("", []),
])
def test_parts_can_be_left_out_of_a_moment(typed, left_out, run, picks):
    picks(f"start: 0.4\n  end: 4.9\n  without: {typed}")
    p, = clip.picked(run)
    assert p["without"] == left_out
    assert ("works" in p["says"]) == (left_out != [[2.1, 2.9]])


@pytest.mark.parametrize("typed, told", [("[[0, 12]]", "leaves nothing"), ("[soon]", "soon"), ("[[3, 2]]", "3, 2 is not"), ("5", "5")])
def test_leaving_out_what_cannot_be_is_said_plainly(typed, told, run, picks):
    picks(f"start: 0.4\n  end: 4.9\n  without: {typed}")
    with pytest.raises(SystemExit, match=told):
        clip.picked(run)


def test_the_choice_is_printed_as_long_as_it_will_be(run, picks, capsys):
    picks("start: 0.4\n  end: 4.9\n  without: [[2.1, 2.9]]")
    clip.chosen(run)
    assert "1. 3.7 s" in capsys.readouterr().out


def test_a_moment_goes_by_the_same_name_after_its_start_was_moved():
    before, after = {"clip": "a.mp4", "says_for": [12.0, 16.0]}, {"clip": "a.mp4", "says_for": [10, 16], "id": 12}
    assert clip.moment("clip-1", [before]) == clip.moment("clip-1", [after]) == "a.mp4 12.0"
    assert clip.moment("clip-1", [after | {"id": 0}]) == "a.mp4 0.0"


def test_the_choice_is_printed_with_its_lengths_and_what_the_brief_asks(run, picks, capsys):
    picks("start: 0.4\n  end: 2.9", "start: now look at\n  end: better than that")
    clip.chosen(run)
    told = capsys.readouterr().out
    assert "1. 2.5 s, 4 to 11 is usual  talk.mp4 0:00  Did you know this actually works?\n" in told and "2. 5.4 s  talk.mp4 0:03  Now look at the second part, because it is even better than that.\n" in told
    assert "7.9 s in all, the brief asks for 5 to 20" in told


def test_the_choice_is_printed_with_its_titles(run, picks, capsys):
    picks('start: 0.4\n  end: 2.9\n  title: "It works: really"')
    clip.chosen(run)
    assert "talk.mp4 0:00  [It works: really]  Did you know" in capsys.readouterr().out


def test_a_moment_much_longer_than_its_shape_wants_is_named(run, picks, monkeypatch, capsys):
    picks("start: 0.4\n  end: 2.9", "start: now look at\n  end: better than that")
    monkeypatch.setitem(clip.pick.guide(), "reel", clip.pick.guide()["reel"] | {"moment": [2, 4]})
    clip.chosen(run)
    told = capsys.readouterr().out
    assert "1. 2.5 s  talk.mp4" in told and "2. 5.4 s, 2 to 4 is usual  talk.mp4" in told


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


def test_a_file_saved_in_an_old_encoding_is_named(tmp_path):
    (tmp_path / "brief.md").write_text("---\ncampaign: Café\n---\n", "latin-1")
    (tmp_path / "picks.yaml").write_text("picks: [Café]\n", "latin-1")
    with pytest.raises(SystemExit, match="brief.md.*UTF-8"):
        clip.terms_in(tmp_path / "brief.md")
    with pytest.raises(SystemExit, match="picks.yaml.*UTF-8"):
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


def test_a_brief_is_read_whole_whatever_is_in_its_link_and_however_its_settings_are_spelled(tmp_path):
    (tmp_path / "brief.md").write_text("""---
link: https://example.com/spring---caleb
Disclosure: #ad
HASHTAGS: Asked
Per 1000 views: 0,50
seconds: 0:15 to 1:00
payout: $5 to $1,000
---
Text below, with --- in it. Unknown: words
""", "utf-8")
    told = clip.brief(tmp_path)
    assert told["link"] == "https://example.com/spring---caleb" and told["disclosure"] == "#ad" and told["hashtags"] == ["Asked"]
    assert told["per_1000_views"] == 0.5 and told["seconds"] == [15, 60] and told["payout"] == [5, 1000]


def test_a_list_in_a_brief_may_have_a_line_for_each_and_hold_any_word(tmp_path):
    (tmp_path / "brief.md").write_text("""---
avoid:
  - no
  - 2027
  -
  - damn # and what comes from it
hashtags:
  - Asked
  - #podcast
mentions:
- @caleb
by_hand:
  - Put #ad first: always,
    even in a reply
  - "Read: it"
say: [no, 9.90]
---
""", "utf-8")
    told = clip.brief(tmp_path)
    assert told["avoid"] == ["no", "2027", "damn"] and told["hashtags"] == ["Asked", "#podcast"] and told["mentions"] == ["@caleb"]
    assert told["by_hand"] == ["Put #ad first: always, even in a reply", "Read: it"] and told["say"] == ["no", "9.90"]


def test_a_list_in_a_brief_may_stand_on_the_next_line_or_behind_a_quoted_name(tmp_path):
    (tmp_path / "brief.md").write_text("---\navoid:\n  damn, hell\n\"hashtags\": podcast\n---\n", "utf-8")
    told = clip.brief(tmp_path)
    assert told["avoid"] == ["damn", "hell"] and told["hashtags"] == ["podcast"]


def test_a_list_that_was_left_blank_does_not_take_the_next_entry(tmp_path):
    (tmp_path / "posts.yaml").write_text("- video: clip-1\n  hashtags:\n- video: clip-2\n  hashtags:\n  - #two\n  text: x\n", "utf-8")
    assert clip.read(tmp_path / "posts.yaml", typed=True) == [{"video": "clip-1", "hashtags": None}, {"video": "clip-2", "hashtags": ["#two"], "text": "x"}]


@pytest.mark.parametrize("text", ["# My campaign\n\n---\ncampaign: Test\n---\nmore\n", "---\ncampaign: Test\n", "```yaml\n---\ncampaign: Test\n---\n```\n", "---\r\ncampaign: Test\r\n---\r\n"])
def test_the_settings_are_found_whatever_stands_around_them(text, tmp_path):
    (tmp_path / "brief.md").write_bytes(text.encode())
    assert clip.brief(tmp_path)["campaign"] == "Test"


def test_a_mistake_in_a_brief_is_named_with_its_line(tmp_path):
    (tmp_path / "brief.md").write_text("# Mine\n---\ncampaign: Test\npayout: [5, 6\n---\n", "utf-8")
    with pytest.raises(SystemExit, match="(?s)brief.md.*line 4"):
        clip.brief(tmp_path)


@pytest.mark.parametrize("typed, kept", [("Top Right", "top right"), ("bottom-left", "bottom left")])
def test_a_corner_is_read_however_it_is_written(typed, kept, tmp_path):
    (tmp_path / "brief.md").write_text(f"---\nwatermark_at: {typed}\n---\n", "utf-8")
    assert clip.brief(tmp_path)["watermark_at"] == kept


@pytest.mark.parametrize("typed, kept", [("15-60", [15, 60]), ("max 60", [1, 60]), ("30s", [1, 30]), ("[7, 60]", [7, 60]), ("between 15 and 45 seconds", [15, 45])])
def test_the_length_is_read_however_it_is_written(typed, kept, tmp_path):
    (tmp_path / "brief.md").write_text(f"---\nseconds: {typed}\n---\n", "utf-8")
    assert clip.brief(tmp_path)["seconds"] == kept


WRONG = [("---\ndisclosuer: '#ad'\n---\n", "brief.md: disclosuer is not one of campaign"), ("disclosure: '#ad'\n", "brief.md has no settings.*---"),
         ("---\npaid\n---\n", "brief.md has no settings.*---"),
         *((f"---\nseconds: {s}\n---\n", "brief.md: seconds is") for s in ("60 to 7", "at least 30", "30s+", "up to 1 minute", "one minute", "over 60")),
         ("---\nwatermark_at: upper right\n---\n", "brief.md: watermark_at is upper right.*top left"), ("---\nhashtags: [Asked]\nhashtags: []\n---\n", "brief.md: hashtags is in it twice"),
         (None, "brief.md is not there")]


@pytest.mark.parametrize("text, told", WRONG)
def test_a_brief_that_cannot_be_followed_is_refused_and_leaves_no_run_behind(text, told, run, tmp_path, monkeypatch):
    monkeypatch.setattr(clip, "RUNS", tmp_path / "runs")
    if text:
        (tmp_path / "brief.md").write_text(text, "utf-8")
    with pytest.raises(SystemExit, match=told):
        clip.start([Path(clip.read(run / "run.yaml")["clips"][0])], "reel", tmp_path / "brief.md")
    assert not (tmp_path / "runs").exists()


def test_what_a_run_is_held_to_is_told_the_way_it_was_understood(tmp_path):
    (tmp_path / "brief.md").write_text("---\nseconds: up to 30\nhashtags: [Asked, this]\ndisclosure: '#ad'\nper_1000_views: 1.5\nby_hand: [Read it]\n---\n", "utf-8")
    assert clip.understood(clip.brief(tmp_path)) == ["seconds: 1, 30", "hashtags: Asked, this", "disclosure: #ad", "per_1000_views: 1.5"]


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


def test_signals_beside_a_clip_steer_the_choice(two, tmp_path):
    (two / "02_pick" / "picks.yaml").unlink()
    (tmp_path / "b.signals.csv").write_text("time,end,source\n1,3,twitch\n", "utf-8")
    assert [(p["clip"], "marked by twitch" in p["why"]) for p in clip.picked(two)] == [("b.mp4", True), ("a.mp4", False)]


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


@pytest.fixture
def two(tmp_path, monkeypatch):
    return pair(tmp_path, monkeypatch)


def pair(tmp_path, monkeypatch):
    monkeypatch.setattr(clip, "RUNS", tmp_path / "runs")
    monkeypatch.setattr(clip.watch, "watch", lambda file, names: media.probe(file) | {"words": [], "level": [-20] * 80, "motion": [], "language": "en"})
    for name, picture in (("a.mp4", "testsrc2"), ("b.mp4", "testsrc")):
        media.ffmpeg("-f", "lavfi", "-i", f"{picture}=s=640x360:r=30:d=4", tmp_path / name)
    made = clip.start([tmp_path / "a.mp4", tmp_path / "b.mp4"], "clips")
    clip.write(made / "02_pick" / "picks.yaml", {"picks": [{"clip": name, "start": 0, "end": 3} for name in ("a.mp4", "b.mp4")]})
    clip.framed(made)
    note = made / "03_frame" / "frames.yaml"
    by_hand = clip.read(note)
    for f in by_hand:
        f["shots"][0]["crops"][0][0] = 11
    clip.write(note, by_hand)
    return made


def lefts(made):
    return [shots[0]["crops"][0][0] for shots in clip.framed(made)]


@pytest.fixture(scope="module")
def finished(tmp_path_factory):
    home = tmp_path_factory.mktemp("finished")
    with pytest.MonkeyPatch.context() as patch:
        made = pair(home, patch)
        patch.setattr(clip, "PARTS", home / "parts")
        (made / "brief.md").write_text("---\nplatforms: [tiktok, shorts]\n---\n", "utf-8")
        clip.rendered(made)
        clip.posted(made)
    return home, made.name


@pytest.fixture
def made(finished, tmp_path, monkeypatch):
    home, name = finished
    for folder in ("runs", "parts"):
        shutil.copytree(home / folder, tmp_path / folder)
        monkeypatch.setattr(clip, folder.upper(), tmp_path / folder)
    return tmp_path / "runs" / name


def noticed(monkeypatch, where, name):
    real, calls = getattr(where, name), []
    monkeypatch.setattr(where, name, lambda *asked, **more: calls.append(asked) or real(*asked, **more))
    return calls


def edit(run, change):
    note = run / "02_pick" / "picks.yaml"
    picks = clip.read(note, typed=True)["picks"]
    clip.write(note, {"picks": change(picks)})


def seen(run):
    return {f"{f.parent.name}/{f.stem}": f.read_bytes() for f in (run / "04_render").glob("*/*.mp4")}


def titled(title):
    return lambda picks: [picks[0] | {"title": title}, *picks[1:]]


def test_videos_that_change_places_are_moved_and_not_made_again(made, monkeypatch):
    before, page = seen(made), (made / "05_post" / "review.html").stat().st_mtime_ns
    work = noticed(monkeypatch, clip.render, "video")
    edit(made, lambda picks: picks[::-1])
    clip.rendered(made)
    after, swap = seen(made), {"clip-1": "clip-2", "clip-2": "clip-1"}
    assert not work and len(before) == 6 and before["clip-1/tiktok"] != before["clip-2/tiktok"]
    assert after == {f"{swap[name.split('/')[0]]}/{name.split('/')[1]}": data for name, data in before.items()}
    assert min(f.stat().st_mtime_ns for f in (made / "04_render").glob("*/*.mp4")) > page
    assert "b.mp4" in (made / "04_render" / "clip-1" / "cutlist.edl").read_text("utf-8")


def test_a_move_that_was_stopped_halfway_ends_up_right_the_next_time(made, monkeypatch):
    before, real, copies = seen(made), shutil.copyfile, []

    def stops(*asked):
        copies.append(asked)
        if len(copies) == 8:
            raise KeyboardInterrupt
        return real(*asked)
    edit(made, lambda picks: picks[::-1])
    monkeypatch.setattr(clip.shutil, "copyfile", stops)
    with pytest.raises(KeyboardInterrupt):
        clip.rendered(made)
    monkeypatch.setattr(clip.shutil, "copyfile", real)
    clip.rendered(made)
    after = seen(made)
    assert [after[f"clip-1/{app}"] for app in ("clean", "shorts", "tiktok")] == [before[f"clip-2/{app}"] for app in ("clean", "shorts", "tiktok")]


def test_the_same_moment_twice_is_made_once(made, monkeypatch):
    work = noticed(monkeypatch, clip.render, "video")
    edit(made, lambda picks: [picks[0], picks[0]])
    clip.rendered(made)
    after = seen(made)
    assert not work and after["clip-1/tiktok"] == after["clip-2/tiktok"]


def test_new_words_leave_the_version_without_words_alone(made, monkeypatch, capsys):
    before = seen(made)
    work, cuts = noticed(monkeypatch, clip.render, "video"), noticed(monkeypatch, clip.render, "part")
    edit(made, titled("New words"))
    capsys.readouterr()
    clip.rendered(made)
    after = seen(made)
    assert [sorted(asked[3]) for asked in work] == [["shorts", "tiktok"]] and not cuts
    assert sorted(name for name in after if after[name] != before[name]) == ["clip-1/shorts", "clip-1/tiktok"]
    assert capsys.readouterr().out.splitlines()[0].strip() == "rendering clip-1, 1 of 1"


def test_a_moment_that_moves_up_and_gets_a_title_keeps_its_cut_pieces(made, monkeypatch):
    cuts = noticed(monkeypatch, clip.render, "part")
    edit(made, lambda picks: titled("Now first")(picks[1:]))
    clip.rendered(made)
    assert not cuts and sorted(f.name for f in (made / "04_render").iterdir()) == ["clip-1"]


def test_an_app_the_brief_no_longer_asks_for_goes_and_the_others_stay(made, monkeypatch):
    work = noticed(monkeypatch, clip.render, "video")
    (made / "brief.md").write_text("---\nplatforms: [tiktok]\n---\n", "utf-8")
    clip.rendered(made)
    assert not work and sorted(seen(made)) == ["clip-1/clean", "clip-1/tiktok", "clip-2/clean", "clip-2/tiktok"]


def test_working_files_that_nothing_needs_any_more_go(made):
    cache = clip.PARTS / made.name
    (cache / "clip-1").mkdir()
    (cache / "clip-1" / "old.mp4").write_bytes(b"from before")
    before = set(cache.glob("*.mp4"))
    edit(made, lambda picks: [picks[0] | {"end": 2}, *picks[1:]])
    clip.rendered(made)
    after = set(cache.glob("*.mp4"))
    assert not (cache / "clip-1").exists() and len(before) == len(after) == 2 and len(before & after) == 1


def test_a_finished_video_is_measured_once_wherever_it_goes(made, monkeypatch):
    def report():
        return sorted((made / "05_post" / "check.md").read_text("utf-8").splitlines())
    before = report()
    measured, looked = noticed(monkeypatch, clip.proof, "measured"), noticed(monkeypatch, clip.cover, "sharpest")
    clip.posted(made)
    edit(made, lambda picks: picks[::-1])
    clip.rendered(made)
    clip.posted(made)
    assert not measured and not looked and report() == before
    edit(made, titled("New words"))
    clip.rendered(made)
    clip.posted(made)
    assert len(measured) == 2 and not looked


def test_a_broken_note_about_what_was_made_only_costs_time(made, monkeypatch):
    for note in (clip.PARTS / made.name).glob("*.json"):
        note.write_text("{", "utf-8")
    work = noticed(monkeypatch, clip.render, "video")
    clip.rendered(made)
    assert len(work) == 2 and clip.posted(made) is not None


def test_a_clip_that_was_exported_again_is_framed_again_and_the_others_keep_their_crops(two, tmp_path):
    assert lefts(two) == [11, 11]
    media.ffmpeg("-f", "lavfi", "-i", "testsrc2=s=1280x720:r=30:d=4", tmp_path / "b.mp4")
    a, b = lefts(two)
    assert a == 11 and b != 11


def test_listening_again_to_a_clip_that_did_not_change_keeps_its_crops(two):
    for file in (two / "01_watch").iterdir():
        file.unlink()
    assert lefts(two) == [11, 11]


def test_crops_from_before_clips_were_remembered_are_kept_until_their_clip_changes(two, tmp_path):
    note = two / "03_frame" / "frames.yaml"
    old = [{"pick": f["pick"], "shots": f["shots"]} for f in clip.read(note)]
    clip.write(note, old)
    assert lefts(two) == [11, 11]
    clip.write(note, old)
    media.ffmpeg("-f", "lavfi", "-i", "testsrc2=s=1280x720:r=30:d=4", tmp_path / "b.mp4")
    a, b = lefts(two)
    assert a == 11 and b != 11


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


def test_an_install_that_was_stopped_halfway_is_asked_for_again(tmp_path):
    own = tmp_path / ".clipping-engine" / "venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    own.parent.mkdir(parents=True)
    shutil.copy(sys.executable, own)
    told = subprocess.run([sys.executable, "-I", clip.__file__, "--help"], capture_output=True, text=True, env=os.environ | {"HOME": str(tmp_path), "USERPROFILE": str(tmp_path)})
    assert told.returncode == 1 and told.stderr.strip() == "Run setup/install.py first."


def test_an_install_whose_python_is_gone_is_asked_for_again(tmp_path):
    (tmp_path / ".clipping-engine" / "venv").mkdir(parents=True)
    (tmp_path / ".clipping-engine" / "venv" / "ready").touch()
    told = subprocess.run([sys.executable, "-I", clip.__file__, "--help"], capture_output=True, text=True, env=os.environ | {"HOME": str(tmp_path), "USERPROFILE": str(tmp_path)})
    assert told.returncode == 1 and told.stderr.strip() == "Run setup/install.py first."


def test_a_second_run_with_the_same_name_gets_its_own_folder(run):
    source = clip.read(run / "run.yaml")["clips"][0]
    names = [clip.start([Path(source)], "clips").name for _ in range(2)]
    assert names[0].endswith("-talk-v2") and names[1].endswith("-talk-v3")
