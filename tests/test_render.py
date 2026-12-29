import cv2
import numpy as np
import pytest

from clipper import frame, look, media, render

FPS = 30


@pytest.fixture(scope="module")
def clip(tmp_path_factory):
    path = tmp_path_factory.mktemp("source") / "halves.mp4"
    media.ffmpeg("-f", "lavfi", "-i", "color=0xC83232:s=960x1080:r=30:d=4", "-f", "lavfi", "-i", "color=0x3232C8:s=960x1080:r=30:d=4",
                 "-f", "lavfi", "-i", "sine=440:r=48000:d=4", "-filter_complex", "[0][1]hstack,scale=out_color_matrix=bt709",
                 "-colorspace", "bt709", "-ac", 2, path)
    return media.probe(path)


def shot(crops, **more):
    return {"layout": "full", "crops": crops, "moves": [], "faces": 1, "title": 380, "text": 1190, "from": 0, "frames": 30, "at": 0, "pick": 0, "clip": "a"} | more


def pixels(path):
    c = media.probe(path)
    return np.stack(list(media.frames(c, 0, c["duration"], c["fps"], c["width"])))


def test_panels_are_stacked_in_the_order_given(clip, tmp_path):
    render.part(clip, shot([[1000, 0, 900, 507], [0, 0, 800, 971]]), FPS, tmp_path / "a.mp4")
    seen = pixels(tmp_path / "a.mp4")[10]
    assert seen.shape == (1920, 1080, 3)
    assert np.abs(seen[200, 500].astype(int) - (200, 50, 50)).max() < 8
    assert np.abs(seen[1500, 500].astype(int) - (50, 50, 200)).max() < 8


def test_a_floating_camera_is_round_and_leaves_the_game_around_it(clip, tmp_path):
    render.part(clip, shot([[1000, 0, 607, 1080], [100, 100, 300, 300]], layout="cam_float"), FPS, tmp_path / "a.mp4")
    seen = pixels(tmp_path / "a.mp4")[10].astype(int)
    x, y, size = frame.DISC
    assert np.abs(seen[y + size // 2, x + size // 2] - (50, 50, 200)).max() < 8
    assert np.abs(seen[y + 20, x + 20] - (200, 50, 50)).max() < 8 and np.abs(seen[1500, 540] - (200, 50, 50)).max() < 8


def test_a_part_has_exactly_the_frames_asked_for_even_past_the_end(clip, tmp_path):
    render.part(clip, shot([[600, 0, 608, 1080]], **{"from": 3.6, "frames": 25}), FPS, tmp_path / "a.mp4")
    assert len(pixels(tmp_path / "a.mp4")) == 25


def test_a_recording_that_stores_only_changes_is_cut_at_the_right_time(recorded, tmp_path):
    for start, white in ((1, list(range(60, 66))), (6, [])):
        render.part(recorded, shot([[110, 0, 102, 180]], **{"from": start, "frames": 90}), FPS, tmp_path / "a.mp4")
        seen = pixels(tmp_path / "a.mp4")
        assert len(seen) == 90 and [i for i, f in enumerate(seen) if f.mean() > 128] == white


def test_a_crop_made_too_narrow_by_hand_still_fills_the_frame(clip, tmp_path):
    render.part(clip, shot([[600, 0, 400, 1080]]), FPS, tmp_path / "a.mp4")
    seen = pixels(tmp_path / "a.mp4")[5]
    assert seen.shape == (1920, 1080, 3) and seen[10].max() > 150 and seen[-10].max() > 150


def test_a_part_that_was_interrupted_is_not_mistaken_for_a_finished_one(clip, tmp_path, monkeypatch):
    def stopped(*asked, **more):
        asked[-1].write_bytes(b"half")
        raise KeyboardInterrupt
    monkeypatch.setattr(render.media, "ffmpeg", stopped)
    with pytest.raises(KeyboardInterrupt):
        render.part(clip, shot([[600, 0, 608, 1080]]), FPS, tmp_path / "a.mp4")
    assert not (tmp_path / "a.mp4").exists()


def test_the_crop_glides_to_its_new_place(clip, tmp_path):
    render.part(clip, shot([[100, 0, 608, 1080]], moves=[[1.0, 1200]], frames=75), FPS, tmp_path / "a.mp4")
    seen = pixels(tmp_path / "a.mp4")[:, 900, 540].astype(int)
    assert (seen[28] - (50, 50, 200)).max() < 8 and np.abs(seen[60] - (200, 50, 50)).max() < 8


def test_a_shorter_picture_sits_on_black(clip, tmp_path):
    render.part(clip, shot([[0, 0, 1920, 1080]], layout="fit"), FPS, tmp_path / "a.mp4")
    seen = pixels(tmp_path / "a.mp4")[5]
    assert seen[300].max() < 4 and seen[1600].max() < 4 and seen[960].max() > 150


def test_text_comes_and_goes_on_the_exact_frame(clip, tmp_path):
    parts = [shot([[600, 0, 608, 1080]], frames=40)]
    render.video([clip], parts, np.zeros((64000, 2), np.float32), {"tiktok": [(0, 13, []), (13, 27, [("caption", "HELLO", 1190)]), (27, 40, [])]},
                 FPS, tmp_path, tmp_path)
    white = [(f[1100:1280, 300:780].min(-1) > 200).sum() for f in pixels(tmp_path / "tiktok.mp4")]
    assert len(white) == 40
    assert [i for i, w in enumerate(white) if w > 500] == list(range(13, 27))


def test_the_version_without_text_has_none(clip, tmp_path):
    render.video([clip], [shot([[600, 0, 608, 1080]])], np.zeros((48000, 2), np.float32),
                 {"tiktok": [(0, 30, [("caption", "HELLO", 1190)])], "clean": [(0, 30, [])]}, FPS, tmp_path, tmp_path)
    assert (pixels(tmp_path / "clean.mp4")[5].min(-1) > 200).sum() == 0


def test_title_and_caption_never_share_a_place():
    p = look.platforms()["tiktok"]
    sheet = render.sheet(p, [("title", "A title that needs two whole lines to fit", 740), ("caption", "and a caption", 740)])
    rows = np.flatnonzero(sheet[..., 3].max(1) > 0)
    assert np.diff(rows).max() > 12


@pytest.mark.parametrize("name", ["tiktok", "reels", "shorts"])
def test_a_low_title_and_caption_both_stay_out_from_under_the_app(name):
    p = look.platforms()[name]
    sheet = render.sheet(p, [("title", "A title that needs two whole lines to fit", 1190), ("caption", "and a caption that is long too", 1190)])
    rows = np.flatnonzero(sheet[..., 3].max(1) > 0)
    assert np.diff(rows).max() > 12 and rows[-1] <= 1920 - p["safe"]["bottom"]


def test_marks_in_two_corners_share_a_line_and_the_title_keeps_clear_of_them():
    p = look.platforms()["tiktok"]
    marks = [("mark", "#ad", "top left"), ("mark", "@someone", "top right")]
    only, both = render.sheet(p, marks)[..., 3], render.sheet(p, [*marks, ("title", "A title that needs two whole lines to fit", 330)])[..., 3]
    rows = np.flatnonzero(only.max(1) > 0)
    assert np.ptp(rows) < 110 and only[:, :540].max() == only[:, 540:].max() == 1
    assert np.array_equal(both[:rows[-1] + 12], only[:rows[-1] + 12]) and both[rows[-1] + 12:].max() == 1


def test_captions_keep_off_a_mark_at_the_bottom():
    p = look.platforms()["tiktok"]
    boxes = {kind: box for kind, _, box in render.layered(p, [("mark", "@someone", "bottom left"), ("caption", "a caption that is wide enough", 1190)])}
    assert boxes["caption"][3] < boxes["mark"][1] or boxes["caption"][1] > boxes["mark"][3]


def test_a_new_look_or_logo_is_drawn_again(tmp_path):
    p, logo = look.platforms()["tiktok"], tmp_path / "logo.png"
    events = [(0, 30, [("caption", "HELLO", 1190), ("mark", str(logo), "top right")])]

    def drawn(p):
        return render.track(p, events, FPS, tmp_path).read_text("utf-8")
    cv2.imwrite(str(logo), np.full((50, 100, 3), 90, np.uint8))
    first, bigger = drawn(p), drawn(p | {"caption": p["caption"] | {"size": 90}})
    cv2.imwrite(str(logo), np.full((50, 120, 3), 200, np.uint8))
    assert len({first, bigger, drawn(p)}) == 3


@pytest.mark.parametrize("rate, start, suffix", [(30, 1.2, "mp4"), (60, 1.337, "mp4"), (25, 0.71, "mkv"), ("24000/1001", 1.05, "mp4")])
def test_a_clap_is_seen_and_heard_at_the_same_moment(rate, start, suffix, tmp_path):
    source = tmp_path / f"clap.{suffix}"
    media.ffmpeg("-f", "lavfi", "-i", f"color=black:s=320x180:r={rate}:d=2", "-f", "lavfi", "-i", f"color=white:s=320x180:r={rate}:d=2",
                 "-f", "lavfi", "-i", "aevalsrc='gte(t,2)*sin(2*PI*440*t)':s=48000:d=4", "-filter_complex", "[0][1]concat", "-shortest", source)
    clips, parts = {"a": media.probe(source)}, [shot([[110, 0, 102, 180]], **{"from": start, "frames": 60})]
    render.video([clips["a"]], parts, render.mix(parts, clips, FPS), {"clean": [(0, 60, [])]}, FPS, tmp_path / "parts", tmp_path)
    made = media.probe(tmp_path / "clean.mp4")
    seen = np.argmax([f.mean() > 128 for f in media.frames(made, 0, 2, FPS, 90)]) / FPS
    heard = np.argmax(np.abs(media.sound(made, 0, 2)[:, 0]) > 0.1) / media.RATE
    assert abs(seen - heard) < 1.1 / FPS and abs(heard - (2 - start)) < 0.02


def test_every_moment_plays_at_the_same_loudness(clip):
    parts = [shot([[0, 0, 608, 1080]], frames=60), shot([[0, 0, 608, 1080]], frames=60, at=60, pick=1, clip="b")]
    quiet = lambda c, s, n: media.sound(clip, s, n) * (0.2 if c["file"] == "b" else 0.9)
    track = render.mix(parts, {"a": {"file": "a"}, "b": {"file": "b"}}, FPS, sound=quiet)
    assert len(track) == 4 * 48000
    first, second = media.loudness(track[:96000])[0], media.loudness(track[96000:])[0]
    whole, peak = media.loudness(track)
    assert abs(first - second) < 1 and abs(whole + 14) < 0.6 and peak <= -1


def test_a_bleeped_word_is_a_tone_not_the_word(clip):
    parts = [shot([[0, 0, 608, 1080]], frames=90)]
    track = render.mix(parts, {"a": clip}, FPS, rude={0: [(1.0, 1.5)]})[:, 0]

    def pitch(a, b):
        cut = track[int(a * 48000):int(b * 48000)]
        return np.abs(np.fft.rfft(cut * np.hanning(len(cut)))).argmax() * 48000 / len(cut)
    assert pitch(0.3, 0.8) == pytest.approx(440, abs=5) and pitch(1.1, 1.4) == pytest.approx(1000, abs=5)


def test_a_new_way_to_read_bright_clips_renders_them_again_and_leaves_the_others(clip, tmp_path, monkeypatch):
    def names(hdr):
        monkeypatch.setattr(render, "part", lambda c, s, fps, out: media.ffmpeg("-f", "lavfi", "-i", "color=s=1080x1920:r=30:d=1", out))
        return render.video([clip | {"hdr": hdr}], [shot([[600, 0, 608, 1080]])], np.zeros((48000, 2), np.float32), {"clean": [(0, 30, [])]}, FPS, tmp_path, tmp_path)
    before = names(False), names(True)
    monkeypatch.setattr(media, "to_sdr", lambda: "another,")
    assert names(False) == before[0] and names(True) != before[1]
