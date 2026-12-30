import json

import cv2
import numpy as np
import pytest

import clip
import preview
from clipper import media

SAID = "Did you know this works? It does. Now look at the second part."
SHOT = {"at": 0.4, "layout": "full", "crops": [[437, 0, 406, 720]], "moves": [], "faces": 1, "title": 380, "text": 1190}
STYLE = {"font": "", "background": "", "titles": False}


@pytest.fixture
def run(tmp_path, monkeypatch):
    made = tmp_path / "runs" / "talk"
    words = [[w, round(0.5 + i * 0.4, 2), round(0.88 + i * 0.4, 2), 0.9] for i, w in enumerate(SAID.split())]
    heard = {"file": "talk.mp4", "width": 1280, "height": 720, "fps": 30, "duration": 12, "sound": True, "hdr": False, "untagged": False,
             "language": "en", "words": words, "level": [-20] * 240, "motion": [], "chapters": [[7, "Good bit"]], "stamp": [1, 2]}
    (made / "01_watch").mkdir(parents=True)
    (made / "01_watch" / "talk.mp4.json").write_text(json.dumps(heard), "utf-8")
    clip.write(made / "run.yaml", {"shape": "clips", "clips": [str(tmp_path / "talk.mp4")]})
    clip.write(made / "02_pick" / "picks.yaml", {"picks": [{"clip": "talk.mp4", "start": 0.4, "end": 5.8}], "runners_up": []})
    clip.write(made / "03_frame" / "frames.yaml", [{"pick": {"clip": "talk.mp4", "start": 0.4, "end": 5.8, "layout": "auto"}, "made_from": [1, 2], "shots": [SHOT]}])
    monkeypatch.setattr(preview, "FRAMED", {})
    return made


def moment(start=0.4, end=5.8, **more):
    return {"clip": "talk.mp4", "start": start, "end": end} | more


def test_everything_that_was_said_is_told_by_sentence(run):
    told, = preview.said(run)
    assert (told["clip"], told["seconds"], told["width"], told["height"]) == ("talk.mp4", 12, 1280, 720)
    assert [line["text"] for line in told["lines"] if "text" in line] == ["Did you know this works?", "It does.", "Now look at the second part."]
    assert told["lines"][1]["from"] == pytest.approx(2.48, abs=0.03) and told["lines"][1]["to"] == pytest.approx(3.29, abs=0.03)
    assert {"from": 7, "to": 7, "marker": "Good bit"} in told["lines"]


def test_a_recording_not_heard_yet_says_so(run):
    (run / "01_watch" / "talk.mp4.json").unlink()
    with pytest.raises(SystemExit, match="not been heard"):
        preview.said(run)


def test_the_plan_is_what_the_engine_would_make(run):
    plan = preview.plan(run, [moment(title="Look")], STYLE)
    whole = clip.compose(run, clip.picked(run), [[SHOT]], clip.watched(run))
    assert [p["from"] for p in plan["parts"]] == [p["from"] for p in whole["parts"]]
    assert plan["seconds"] == pytest.approx(5.4, abs=0.04) and set(plan["apps"]) == {"tiktok", "reels", "shorts"}
    first = plan["apps"]["tiktok"][0]
    assert first["from"] == 0 and preview.SHEETS[first["words"]][1][0][:2] == ("title", "Look")
    assert plan["picks"][0]["says"] == SAID and plan["picks"][0]["framed"]


def test_what_is_left_out_is_not_in_the_plan(run):
    plan = preview.plan(run, [moment(without=[[2.48, 3.29]])], STYLE)
    assert plan["picks"][0]["says"] == "Did you know this works? Now look at the second part."
    assert plan["picks"][0]["says_for"] == [0.4, 5.8, [2.48, 3.29]] and len(plan["parts"]) == 2 and plan["seconds"] < 4.8


def test_captions_are_written_for_the_times_they_are_told_with(run):
    told = preview.plan(run, [moment(end=3.29, says="Did you know THIS works? It does.", says_for=[0.4, 5.8])], STYLE)["picks"][0]
    assert told["says"] == "Did you know THIS works? It does." and told["says_for"] == [0.4, 3.29]


def test_the_style_not_saved_yet_is_used(run):
    usual, mine = ({e["words"] for e in preview.plan(run, [moment()], STYLE | more)["apps"]["tiktok"]} - {""} for more in ({}, {"background": "#ffe14a"}))
    assert usual and mine and not usual & mine


def test_the_words_are_a_see_through_picture(run):
    key = preview.plan(run, [moment(title="Look")], STYLE)["apps"]["tiktok"][0]["words"]
    picture = cv2.imdecode(np.frombuffer(preview.words(key), np.uint8), cv2.IMREAD_UNCHANGED)
    assert picture.shape == (960, 540, 4)
    assert picture[0, 0, 3] == 0 and picture[190, 270 - 40:270 + 40, 3].max() == 255
    assert preview.words("gone") is None


def test_a_shorter_moment_keeps_its_crop_and_a_longer_one_borrows_it(run):
    shorter, longer, apart = (preview.plan(run, [moment(*times)], STYLE)["picks"][0] for times in ((2.48, 5.8), (0.4, 9), (8, 11)))
    assert shorter["framed"] and shorter["shots"][0]["at"] == 2.48 and shorter["shots"][0]["crops"] == SHOT["crops"]
    assert not longer["framed"] and longer["shots"][0]["crops"] == SHOT["crops"]
    assert not apart["framed"] and apart["shots"][0]["crops"] == [[438, 0, 404, 720]]


def test_a_crop_moved_by_hand_goes_first_and_stays_in_the_picture(run):
    shots = [SHOT | {"crops": [[5000, -20, 406, 720]]}]
    plan = preview.plan(run, [moment(end=9, shots=shots)], STYLE)
    assert plan["picks"][0]["framed"] and plan["parts"][0]["crops"] == [[874, 0, 406, 720]]


def test_each_panel_says_where_it_lands(run):
    stacked = [SHOT | {"layout": "cam_top", "crops": [[0, 0, 540, 320], [200, 0, 540, 640]]}]
    assert preview.plan(run, [moment(shots=stacked)], STYLE)["parts"][0]["to"] == [[0, 0, 1080, 640], [0, 640, 1080, 1280]]
    floating = [SHOT | {"layout": "cam_float", "crops": [[437, 0, 406, 720], [0, 0, 200, 200]]}]
    first, second = preview.plan(run, [moment(shots=floating)], STYLE)["parts"][0]["to"]
    assert first == [0, 0, 1080, 1920] and second == [*preview.DISC[:2], preview.DISC[2], preview.DISC[2]]
    whole = [SHOT | {"layout": "fit", "crops": [[0, 0, 1280, 720]]}]
    assert preview.plan(run, [moment(shots=whole)], STYLE)["parts"][0]["to"] == [[0, 656, 1080, 608]]


def test_a_new_moment_is_framed_once_and_then_known(run, monkeypatch):
    asked = []
    monkeypatch.setattr(clip.frame, "frames", lambda heard, picks: asked.append(picks) or [[SHOT | {"at": 8.0}]])
    preview.framed(run, moment(8, 11))
    preview.framed(run, moment(8, 11))
    assert asked == [[{"clip": "talk.mp4", "start": 8.0, "end": 11.0, "layout": "auto"}]]
    assert preview.plan(run, [moment(8, 11)], STYLE)["picks"][0]["framed"]


def test_crops_reach_the_engine_and_the_rest_is_left_to_it(run):
    moved = SHOT | {"crops": [[100, 0, 406, 720]]}
    picks = [moment(shots=[moved]), moment(8, 11), moment(2.48, 5.8)]
    assert "shots" not in preview.kept(run, picks)[0]
    known = {tuple(f["pick"][k] for k in ("start", "end")): f for f in clip.read(run / "03_frame" / "frames.yaml")}
    assert known[0.4, 5.8]["shots"][0]["crops"] == [[100, 0, 406, 720]] and known[2.48, 5.8]["made_from"] == [1, 2]
    assert (8.0, 11.0) not in known


def test_one_clip_is_planned_alone_and_the_others_are_still_told(run):
    picks = [moment(end=2.49), moment(2.49, 5.8, title="Mine")]
    plan = preview.plan(run, picks, STYLE, 1)
    assert [p["says"] for p in plan["picks"]] == ["Did you know this works?", "It does. Now look at the second part."]
    assert {p["pick"] for p in plan["parts"]} == {1} and plan["seconds"] == pytest.approx(plan["picks"][1]["seconds"], abs=0.05)
    assert plan["parts"][0]["at"] == 0 and plan["picks"][0]["seconds"] == 2.09
    assert preview.SHEETS[plan["apps"]["tiktok"][0]["words"]][1][0][:2] == ("title", "Mine")


def test_moments_written_as_words_get_their_times(run):
    told = preview.plan(run, [moment("It does", "second part")], STYLE)["picks"][0]
    assert (told["start"], told["end"]) == (2.49, 5.93)


def test_a_moment_that_cannot_be_is_said_without_naming_a_file(run):
    with pytest.raises(SystemExit, match="^talk.mp4 from 5 to 3"):
        preview.plan(run, [moment(5, 3)], STYLE)
