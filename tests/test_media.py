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


def lit(clip, start, end, rate):
    return [i for i, f in enumerate(media.frames(clip, start, end, rate, 320)) if f.mean() > 128]


def test_a_recording_that_stores_only_changes_keeps_its_timing(recorded):
    assert lit(recorded, 1, 5, 4) == [8] and lit(recorded, 3.1, 4, 30) == [0, 1, 2]
    assert len(list(media.frames(recorded, 6, 10, 4, 320))) == 16 and lit(recorded, 6, 10, 4) == []
    assert recorded["fps"] == 30


def test_sound_that_starts_late_stays_late(wide, tmp_path):
    late = make(tmp_path / "late.mkv", "-i", wide, "-af", "atrim=start=1", "-c:v", "copy")
    heard = np.abs(media.sound(media.probe(late), 0, 2)[:, 0]) > 0.01
    assert np.argmax(heard) / media.RATE == pytest.approx(1, abs=0.03)


def test_a_bright_clip_that_only_says_how_bright_is_still_read(tmp_path):
    hdr = make(tmp_path / "hdr.mp4", "-f", "lavfi", "-i", "testsrc2=s=320x180:r=30:d=1", "-pix_fmt", "yuv420p", "-x264-params", "transfer=arib-std-b67")
    clip = media.probe(hdr)
    assert clip["hdr"] and len(list(media.frames(clip, 0, 1, 4, 160))) == 4


def bright(path, shade, transfer):
    return media.probe(make(path, "-f", "lavfi", "-i", f"color={shade}:s=320x180:r=30:d=1,scale=out_color_matrix=bt2020,format=yuv420p10le", "-c:v", "libx265",
                            "-x265-params", f"log-level=none:transfer={transfer}:colorprim=bt2020:colormatrix=bt2020nc"))


SHADES = [("0xE0E0E0", "arib-std-b67", 249), ("0xBFBFBF", "arib-std-b67", 234), ("0x949494", "smpte2084", 234), ("0x606060", "arib-std-b67", 108), ("0x616161", "smpte2084", 108)]


@pytest.mark.parametrize("way", media.TO_SDR)
@pytest.mark.parametrize("shade, transfer, wanted", SHADES)
def test_lamps_white_and_grey_in_a_phone_clip_come_out_as_bright_as_they_were_meant(shade, transfer, wanted, way, tmp_path, monkeypatch):
    if way not in media.abilities():
        pytest.skip(f"this ffmpeg has no {way}")
    monkeypatch.setattr(media, "abilities", lambda: way)
    monkeypatch.setattr(media, "to_sdr", media.to_sdr.__wrapped__)
    clip = bright(tmp_path / "phone.mp4", shade, transfer)
    assert way in media.colour(clip)
    assert next(media.frames(clip, 0, 1, 1, 160)).mean() == pytest.approx(wanted, abs=8)


@pytest.mark.parametrize("way", media.TO_SDR)
def test_a_face_in_a_phone_clip_keeps_its_colour(way, tmp_path, monkeypatch):
    if way not in media.abilities():
        pytest.skip(f"this ffmpeg has no {way}")
    monkeypatch.setattr(media, "to_sdr", lambda: media.TO_SDR[way] + ",format=yuv420p,")
    clip = bright(tmp_path / "phone.mp4", "0xA08F7C", "arib-std-b67")
    blue, green, red = next(media.frames(clip, 0, 1, 1, 160)).reshape(-1, 3).mean(0)
    assert (red, green, blue) == pytest.approx((199, 161, 141), abs=10)


def test_the_way_with_the_truer_colours_goes_first(monkeypatch):
    monkeypatch.setattr(media, "abilities", lambda: "zscale out_transfer")
    assert "out_transfer" in media.to_sdr.__wrapped__()


def test_an_ffmpeg_that_cannot_read_a_phone_clip_is_said_plainly(monkeypatch):
    monkeypatch.setattr(media, "abilities", lambda: "tonemap")
    monkeypatch.setattr(media, "to_sdr", media.to_sdr.__wrapped__)
    with pytest.raises(SystemExit, match="HDR.*ffmpeg"):
        media.colour({"hdr": True})


@pytest.mark.parametrize("name, timecode", [("a.mov", "10:15:20;02"), ("b.mov", "10:15:20:02"), ("c.mxf", "01:00:00:00"), ("d.mp4", "")])
def test_a_cameras_timecode_is_read(name, timecode, tmp_path):
    media.ffmpeg("-f", "lavfi", "-i", "testsrc2=s=320x180:r=30000/1001:d=1", *["-timecode", timecode] * bool(timecode), tmp_path / name)
    assert media.timecode(tmp_path / name) == timecode


def test_a_frame_number_of_three_digits_is_read_whole(monkeypatch):
    monkeypatch.setattr(media, "ask", lambda path, *wanted: "10:15:20:110\n\n")
    assert media.timecode("slow.mov") == "10:15:20:110"


def test_sound_that_begins_late_is_heard_late(tmp_path):
    late = tmp_path / "late.mkv"
    media.ffmpeg("-f", "lavfi", "-i", "testsrc2=s=320x180:r=30:d=3", "-itsoffset", 1, "-f", "lavfi", "-i", "sine=440:r=48000:d=2", "-c:a", "pcm_s16le", late)
    heard = np.abs(np.concatenate(list(media.blocks(media.probe(late), 1, 16000))))
    assert len(heard) / 16000 == pytest.approx(3, abs=0.1)
    assert heard[:15000].max() < 0.001 < 0.05 < heard[17000:20000].max()


def test_sound_that_cannot_be_read_is_not_taken_for_silence(tmp_path):
    (tmp_path / "broken.mp4").write_bytes(b"not a video")
    with pytest.raises(RuntimeError, match="broken.mp4"):
        list(media.blocks({"file": str(tmp_path / "broken.mp4"), "duration": 3}, 1, 16000))


def test_a_recording_that_was_cut_off_still_has_a_length(tmp_path):
    path = tmp_path / "crashed.mkv"
    path.write_bytes(media.ffmpeg("-f", "lavfi", "-i", "testsrc2=s=320x180:r=30:d=3", "-f", "matroska", "-"))
    assert media.probe(path)["duration"] == pytest.approx(3, abs=0.1)


def test_a_file_without_a_picture_is_refused_by_name(tmp_path):
    (tmp_path / "._talk.mov").write_bytes(b"not a video")
    sound = make(tmp_path / "sound.mp4", "-f", "lavfi", "-i", "sine=440:d=1")
    for path in (tmp_path / "._talk.mov", sound):
        with pytest.raises(ValueError, match="talk.mov|sound.mp4"):
            media.probe(path)


def test_markers_made_while_recording_are_read(wide, tmp_path):
    notes = tmp_path / "notes.txt"
    notes.write_text(";FFMETADATA1\n[CHAPTER]\nTIMEBASE=1/1000\nSTART=0\nEND=1200\ntitle=Start\n[CHAPTER]\nTIMEBASE=1/1000\nSTART=1200\nEND=2000\ntitle=funny\n", "utf-8")
    marked = make(tmp_path / "marked.mp4", "-i", wide, "-i", str(notes), "-map_metadata", "1", "-c", "copy")
    assert media.chapters(marked) == [[0, "Start"], [1.2, "funny"]] and media.chapters(wide) == []
