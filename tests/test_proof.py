import numpy as np
import pytest

from clipper import look, media, post, proof
from clipper.watch import Word

TIKTOK = look.platforms()["tiktok"]
SHOT = {"clip": "small.mp4", "crops": [[0, 0, 202, 360]], "at": 0, "frames": 300}


@pytest.fixture(scope="module")
def video(tmp_path_factory):
    path = tmp_path_factory.mktemp("done") / "tiktok.mp4"
    media.ffmpeg("-f", "lavfi", "-i", "testsrc2=s=1080x1920:r=30:d=4", "-f", "lavfi", "-i", "anoisesrc=r=48000:d=4:a=0.2:c=pink", "-af", "loudnorm=I=-14:TP=-2,aresample=48000", "-ac", 2, path)
    return path


def broken(lines):
    return [line for ok, line in lines if not ok]


def test_a_good_file_passes_every_technical_line(video):
    lines = proof.technical("tiktok.mp4", TIKTOK, post.BRIEF, proof.measured(video))
    assert broken(lines) == [] and len(lines) == 5


def test_a_file_the_brief_would_refuse_is_named_with_the_reason(video):
    assert "at least 7" in broken(proof.technical("tiktok.mp4", TIKTOK, post.BRIEF | {"seconds": [7, 60]}, proof.measured(video)))[0]
    assert "at most 2" in broken(proof.technical("tiktok.mp4", TIKTOK | {"limits": {"seconds": 2}}, post.BRIEF, proof.measured(video)))[0]


def test_loud_or_wrongly_shaped_files_are_caught(tmp_path):
    path = tmp_path / "tiktok.mp4"
    media.ffmpeg("-f", "lavfi", "-i", "testsrc2=s=1920x1080:r=30:d=2", "-f", "lavfi", "-i", "sine=440:r=48000:d=2", "-af", "volume=17dB", "-ac", 2, path)
    told = " ".join(broken(proof.technical("tiktok.mp4", TIKTOK, post.BRIEF, proof.measured(path))))
    assert "1920x1080" in told and "LUFS" in told


def test_a_picture_shorter_than_its_sound_is_caught(video, tmp_path):
    path = tmp_path / "tiktok.mp4"
    media.ffmpeg("-t", 2, "-i", video, "-i", video, "-map", "0:v", "-map", "1:a", "-c", "copy", path)
    assert "of picture and 4.0 s of sound" in broken(proof.technical("tiktok.mp4", TIKTOK, post.BRIEF, proof.measured(path)))[0]


def test_text_that_stays_on_a_face_is_reported_with_the_time():
    events = [(0, 60, []), (60, 150, [("caption", "right across the mouth", 1190)])]
    face = np.array([[380, 900, 320, 420]], np.float32)
    seen = [face] * 10
    assert proof.covering(TIKTOK, events, seen, 30) == [(False, "TikTok text covers a face at 0:02")]
    assert proof.covering(TIKTOK, events, [face - (0, 600, 0, 0)] * 10, 30) == [(True, "TikTok text keeps clear of faces")]


def test_text_over_a_face_for_a_moment_is_not_reported():
    events, face = [(0, 150, [("caption", "one line", 1150)])], np.array([[300, 900, 480, 640]], np.float32)
    assert proof.covering(TIKTOK, events, [face] * 2 + [face - (0, 600, 0, 0)] * 8, 30)[0][0]


@pytest.mark.parametrize("top, clear", [(1100, True), (900, False), (510, True)])
def test_text_may_touch_the_forehead_or_chin_but_not_the_eyes_or_mouth(top, clear):
    events, face = [(0, 150, [("caption", "one line", 1150)])], np.array([[300, top, 480, 640]], np.float32)
    assert proof.covering(TIKTOK, events, [face] * 10, 30)[0][0] == clear


def test_a_portrait_in_the_game_does_not_count_as_a_face():
    events = [(0, 150, [("caption", "over a passport photo", 1190)])]
    streamer, portrait = [380, 300, 320, 420], [480, 1150, 70, 90]
    assert proof.covering(TIKTOK, events, [np.array([streamer, portrait], np.float32)] * 10, 30)[0][0]
    assert not proof.covering(TIKTOK, events, [np.array([portrait], np.float32)] * 10, 30)[0][0]


def test_letters_the_font_does_not_have_are_reported():
    assert proof.missing(TIKTOK, "Olá, você está bem? É já!") == ""
    assert set(proof.missing(TIKTOK, "ok 你好")) == set("你好")


def test_text_too_low_for_a_paid_ad_is_mentioned():
    assert proof.low(TIKTOK, [(0, 90, [("caption", "hi", 1190)]), (90, 120, [("caption", "hi", 1350)])], 30) == ["TikTok text sits too low for a paid ad at 0:03. For an ordinary post it is fine."]


def test_blurry_enlargements_are_mentioned_once():
    assert proof.soft([SHOT, SHOT]) == ["small.mp4 is enlarged 5.3 times, so it looks soft. Use a larger original if there is one."]
    assert proof.soft([SHOT | {"crops": [[0, 0, 608, 1080]]}]) == []


def test_talk_without_captions_is_mentioned():
    clips = {"a.mp4": {"words": [Word("Hello", 61, 61.4, 1)]}}
    told = proof.unsaid("reel", [{"clip": "a.mp4", "start": 60, "end": 65, "says": ""}], clips)
    assert told == ["reel: somebody talks in a.mp4 at 1:00, and there are no captions."]
    assert proof.unsaid("reel", [{"clip": "a.mp4", "start": 60, "end": 65, "says": "Hello"}, {"clip": "a.mp4", "start": 70, "end": 75, "says": ""}], clips) == []


def test_every_bleep_is_listed_for_somebody_to_listen_to():
    parts = [{"pick": 0, "from": 60, "frames": 90, "at": 0}, {"pick": 1, "from": 10, "frames": 300, "at": 90}]
    told = proof.bleeped("reel", {0: [], 1: [(12.0, 12.4), (25.0, 25.2)]}, parts, 30)
    assert told == ["reel: listen to the bleep at 0:05. The end of the word may still be heard."]


def test_only_the_named_sources_are_allowed():
    brief = post.BRIEF | {"sources": ["caleb"]}
    assert broken(proof.sources(["Caleb Hammer ep 12.mp4"], brief)) == []
    assert "other.mp4" in broken(proof.sources(["Caleb Hammer ep 12.mp4", "other.mp4"], brief))[0]
