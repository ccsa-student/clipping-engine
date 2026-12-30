import os
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

from clipper import media, watch

RATE = 16000


def test_word_parts_are_joined_into_whole_words():
    parts = [(" three", 1.0, 1.2, 0.9), (" o", 1.2, 1.3, 1.0), ("'clock", 1.3, 1.6, 0.8), (" to", 1.7, 1.8, 0.5), ("-do", 1.8, 2.0, 0.7)]
    words = watch.whole_words(parts)
    assert [w.text for w in words] == ["three", "o'clock", "to-do"]
    assert (words[1].start, words[1].end, words[1].sure) == (1.2, 1.6, 0.8)


def test_punctuation_on_its_own_joins_the_word_before():
    words = watch.whole_words([(" Wait", 0.0, 0.3, 0.9), ("...", 0.3, 0.5, 0.2), (" -", 0.6, 0.7, 0.1), (" what?", 0.8, 1.0, 0.9)])
    assert [w.text for w in words] == ["Wait...", "what?"]
    assert words[0].sure == 0.9


def test_level_follows_the_loudness():
    rate = 16000
    audio = np.concatenate([np.zeros(rate), 0.5 * np.sin(np.arange(rate) * 0.3)]).astype(np.float32)
    level = watch.levels(audio)
    assert len(level) == 40
    assert max(level[:19]) < -80 and min(level[21:]) > -12


def test_motion_is_high_only_where_the_picture_moves(tmp_path):
    from clipper import media
    path = tmp_path / "half.mp4"
    media.ffmpeg("-f", "lavfi", "-i", "color=gray:s=160x90:r=10:d=3", "-f", "lavfi", "-i", "testsrc2=s=160x90:r=10:d=3",
                 "-filter_complex", "[0][1]concat=n=2", path)
    motion = watch.motion(media.probe(path))
    assert len(motion) == 12
    assert max(motion[:5]) < 1 < min(motion[7:])


def heard(*tokens):
    return {"segments": [{"words": [{"word": w, "t_dtw": round(t * 100), "probability": 0.9} for w, t in tokens]}]}


def test_openwhispr_words_end_on_their_last_part_and_start_where_the_one_before_ended():
    words = watch.whole_words(watch.dictated(heard((" three", 0.4), (" o", 0.5), ("'", 0.6), ("clock", 0.9), (",", 1.0), (" yes", 1.3))))
    assert [(w.text, w.start, w.end) for w in words] == [("three", 0, 0.4), ("o'clock,", 0.4, 0.9), ("yes", 1.0, 1.3)]


def test_a_word_after_a_pause_starts_when_its_sound_does():
    level = [-20] * 20 + [-60] * 30 + [-20] * 8
    word = watch.settled(watch.Word("Nope.", 1.0, 2.9, 0.9), level)
    assert abs(word.start - 2.5) < 0.01 and word.end == 2.9


def test_a_word_before_a_pause_ends_when_its_sound_does():
    word = watch.settled(watch.Word("read", 0.0, 1.4, 0.9), [-20] * 8 + [-60] * 21)
    assert word.start == 0 and abs(word.end - 0.4) < 0.01


def test_a_click_in_the_pause_is_not_the_word():
    level = [-60] * 8 + [-20] + [-60] * 8 + [-12] * 4
    assert abs(watch.settled(watch.Word("How", 0.0, 1.0, 0.9), level).start - 0.85) < 0.01


def test_a_word_said_at_a_normal_pace_keeps_its_soft_beginning():
    word = watch.Word("stop", 0.0, 0.45, 0.9)
    assert watch.settled(word, [-30] * 3 + [-60] * 2 + [-12] * 5) == word


def test_a_word_past_the_end_of_the_sound_is_left_alone():
    word = watch.Word("bye", 5.0, 6.0, 0.9)
    assert watch.settled(word, [-20] * 40) == word


@pytest.mark.parametrize("problem", [ValueError("no int8 on this card"), RuntimeError("cublas64_12.dll is not found")])
def test_a_card_that_does_not_work_out_is_no_reason_to_stop(problem, monkeypatch, capsys):
    asked = []

    def transcribe(audio, prompt, language, told, model, device, kind):
        asked.append(device)
        if device == "cuda":
            raise problem
        return [("hi", 0, 1, 1)], "en"
    monkeypatch.setattr(watch, "REFUSED", [])
    monkeypatch.setattr(watch, "has_card", lambda: True)
    monkeypatch.setattr(watch, "openwhispr", lambda: None)
    monkeypatch.setattr(watch, "faster_whisper", transcribe)
    assert watch.listen(None, "", "") == watch.listen(None, "", "") == ([("hi", 0, 1, 1)], "en")
    assert capsys.readouterr().out.count(str(problem)) == 1
    assert asked == ["cuda", "cpu", "cpu"]


def test_a_language_that_is_known_is_told_to_openwhispr(monkeypatch):
    monkeypatch.setattr(watch, "has_card", lambda: False)
    monkeypatch.setattr(watch, "openwhispr", lambda: ("server", "model"))
    monkeypatch.setattr(watch, "dictate", lambda server, model, audio, prompt, language: ([], language))
    assert watch.listen(None, "", "de") == ([], "de")


def talk(*loud):
    return np.concatenate([np.full(round(seconds * RATE), level, np.float32) for seconds, level in loud])


def test_a_long_recording_is_heard_in_stretches_that_meet_in_a_pause():
    audio = talk((3, 0.3), (0.7, 0.01), (0.6, 0.3), (3, 0.3), (0.7, 0.01), (2, 0.3))
    pieces = list(watch.stretches(audio[i:i + 4 * RATE] for i in range(0, len(audio), 4 * RATE)))
    assert np.array_equal(np.concatenate(pieces), audio)
    ends = np.cumsum([len(p) for p in pieces]) / RATE
    assert len(ends) == 3 and 3.1 < ends[0] < 3.6 and 7.4 < ends[1] < 7.9


def test_a_pause_is_looked_for_near_the_end_of_a_stretch_only():
    audio = talk((100, 0.3), (1, 0), (459, 0.3), (0.7, 0.01), (39.3, 0.3))
    assert len(next(watch.stretches(iter([audio, audio])))) / RATE == pytest.approx(560.35, abs=0.3)


def test_what_is_heard_in_stretches_is_put_back_in_its_place(recorded, monkeypatch):
    asked = []

    def listen(audio, prompt, language, told):
        asked.append((round(len(audio) / RATE, 2), language))
        return [(" Hi", 0.5, 0.7, 0.9), (" there.", 0.7, 0.9, 0.9)] if len(asked) > 1 else [], language or ("de" if len(asked) == 2 else "en")
    monkeypatch.setattr(watch, "STRETCH", 4)
    monkeypatch.setattr(watch, "listen", listen)
    clip = watch.watch(recorded["file"])
    starts = np.cumsum([0] + [seconds for seconds, _ in asked])
    assert starts[-1] == pytest.approx(12, abs=0.05) and [language for _, language in asked] == ["", "", "de"]
    assert [w.start for w in clip["words"]] == pytest.approx([starts[1] + 0.5, starts[1] + 0.7, starts[2] + 0.5, starts[2] + 0.7], abs=0.02)
    assert clip["language"] == "de"
    whole = watch.levels(media.sound(recorded, 0, recorded["duration"], RATE, 1)[:, 0])
    assert len(clip["level"]) == len(whole) and np.abs(np.array(clip["level"]) - whole).max() <= 1


def test_how_far_listening_has_come_is_told_in_tenths(recorded, monkeypatch, capsys):
    def listen(audio, prompt, language, told):
        for i in range(1, 9):
            told(i * len(audio) / RATE / 8)
        return [], "en"
    monkeypatch.setattr(watch, "STRETCH", 6)
    monkeypatch.setattr(watch, "listen", listen)
    watch.heard(recorded, "")
    said = [line.strip() for line in capsys.readouterr().out.splitlines()]
    assert said[0].startswith("hearing recorded.mp4, 1") and said[-1] == "hearing recorded.mp4, 100%"
    shares = [int(line.split(", ")[1][:-1]) for line in said]
    assert shares == sorted(set(shares)) and len(shares) >= 8


def test_a_recording_with_no_sound_is_quiet_all_the_way(tmp_path):
    media.ffmpeg("-f", "lavfi", "-i", "color=gray:s=160x90:r=10:d=3", tmp_path / "mute.mp4")
    clip = watch.watch(tmp_path / "mute.mp4")
    assert clip["words"] == [] and clip["level"] == [-100] * 60


def test_a_sound_track_with_nothing_in_it_is_quiet_too(recorded, monkeypatch):
    monkeypatch.setattr(media, "blocks", lambda clip, seconds, rate: iter(()))
    monkeypatch.setattr(watch, "listen", lambda *_: pytest.fail("there is nothing to listen to"))
    assert watch.heard(recorded, "") == ([], [], "")


def test_looking_for_the_card_again_and_again_does_not_fill_up_the_path(tmp_path, monkeypatch):
    folder = tmp_path / "Lib" / "site-packages" / "nvidia" / "cublas" / "bin"
    folder.mkdir(parents=True)
    monkeypatch.setattr(sys, "prefix", str(tmp_path))
    monkeypatch.setenv("PATH", os.environ["PATH"])
    watch.libraries.cache_clear()
    for _ in range(3):
        watch.has_card()
    assert os.environ["PATH"].split(os.pathsep).count(str(folder)) == 1


@pytest.mark.skipif(sys.platform != "linux", reason="Windows finds these through PATH")
def test_the_card_library_pip_brought_is_found_on_linux(tmp_path, monkeypatch):
    import cv2
    some = next(Path(cv2.__file__).parents[1].rglob("PIL/_imagingmath*.so"))
    folder = tmp_path / "lib" / "python3.13" / "site-packages" / "nvidia" / "cublas" / "lib"
    folder.mkdir(parents=True)
    for name in ("libcublas.so.12", "libcublasLt.so.12"):
        shutil.copy(some, folder / name)
    monkeypatch.setattr(sys, "prefix", str(tmp_path))
    watch.libraries.cache_clear()
    watch.has_card()
    loaded = Path("/proc/self/maps").read_text()
    assert str(folder / "libcublas.so.12") in loaded and str(folder / "libcublasLt.so.12") in loaded


@pytest.mark.parametrize("problem", [ImportError("DLL load failed while importing _ext"), FileNotFoundError("Could not find module 'ctranslate2.dll'")])
def test_a_computer_the_speech_model_cannot_start_on_has_no_card(problem, monkeypatch):
    def broken():
        raise problem
    monkeypatch.setattr(watch, "libraries", broken)
    assert watch.has_card() is False


def in_a_new_python(code, **env):
    said = f"import sys; sys.path.insert(0, {str(Path(watch.__file__).parents[1])!r}); from pathlib import Path; from clipper import watch; {code}"
    return subprocess.run([sys.executable, "-c", said], capture_output=True, text=True, env=os.environ | env)


def test_a_speech_model_that_cannot_be_downloaded_is_said_in_a_sentence(tmp_path):
    done = in_a_new_python(f"watch.HOME = Path({str(tmp_path)!r}); watch.load('small', 'cpu', 'int8')", HF_ENDPOINT="http://127.0.0.1:9", NO_PROXY="127.0.0.1")
    assert done.returncode == 1 and "Traceback" not in done.stderr
    assert "could not be downloaded" in done.stderr and "huggingface.co" in done.stderr and len(done.stderr.strip().splitlines()) == 1


def test_a_speech_model_that_cannot_be_started_says_what_to_install():
    done = in_a_new_python("sys.modules['faster_whisper'] = None; watch.load('small', 'cpu', 'int8')")
    assert done.returncode == 1 and "Traceback" not in done.stderr
    assert "setup/install.py" in done.stderr and "winget install Microsoft.VCRedist" in done.stderr
