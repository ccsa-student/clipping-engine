import subprocess

import numpy as np
import pytest

from clipper import media


def make(path, *args):
    subprocess.run(["ffmpeg", "-v", "error", "-y", *args, str(path)], check=True)
    return str(path)


@pytest.fixture(scope="module")
def wide(tmp_path_factory):
    return make(tmp_path_factory.mktemp("m") / "wide.mp4", "-f", "lavfi", "-i", "color=red:s=320x180:r=30:d=2",
                "-f", "lavfi", "-i", "sine=440:d=2", "-pix_fmt", "yuv420p", "-shortest")


def test_probe_reads_size_rate_and_length(wide):
    clip = media.probe(wide)
    assert (clip["width"], clip["height"], clip["fps"], clip["sound"]) == (320, 180, 30, True)
    assert clip["duration"] == pytest.approx(2, abs=0.1)


def test_probe_reports_a_turned_phone_clip_as_it_is_seen(wide, tmp_path):
    turned = make(tmp_path / "turned.mp4", "-display_rotation", "90", "-i", wide, "-c", "copy")
    clip = media.probe(turned)
    assert (clip["width"], clip["height"]) == (180, 320)
    assert next(media.frames(clip, 0, 1, 2, 90)).shape == (160, 90, 3)


def test_frames_come_at_the_asked_rate_in_the_right_colour(wide):
    got = list(media.frames(media.probe(wide), 0.5, 1.5, 4, 160))
    assert len(got) == 4 and got[0].shape == (90, 160, 3)
    blue, green, red = got[0].mean((0, 1))
    assert red > 240 and blue < 15 and green < 15


def test_sound_has_exactly_the_asked_length(wide):
    clip = media.probe(wide)
    assert media.sound(clip, 0.5, 1).shape == (48000, 2)
    assert media.sound(clip, 1.5, 1).shape == (48000, 2)


def test_a_silent_clip_gives_silence(tmp_path):
    mute = make(tmp_path / "mute.mp4", "-f", "lavfi", "-i", "color=blue:s=64x64:d=1")
    assert not media.sound(media.probe(mute), 0, 1).any()


def test_loudness_is_measured_in_lufs():
    t = np.arange(48000 * 3) / 48000
    tone = np.repeat(np.sin(2 * np.pi * 1000 * t)[:, None], 2, 1).astype(np.float32) * 0.1
    loud, peak = media.loudness(tone)
    assert loud == pytest.approx(-20, abs=0.7) and peak == pytest.approx(-20, abs=0.7)
