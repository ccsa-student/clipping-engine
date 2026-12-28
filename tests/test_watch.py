import numpy as np
import pytest

from clipper import watch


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
    def transcribe(audio, prompt, model, device, kind):
        if device == "cuda":
            raise problem
        return [("hi", 0, 1, 1)], "en"
    monkeypatch.setattr(watch, "has_card", lambda: True)
    monkeypatch.setattr(watch, "openwhispr", lambda: None)
    monkeypatch.setattr(watch, "faster_whisper", transcribe)
    assert watch.listen(None, "") == ([("hi", 0, 1, 1)], "en")
    assert str(problem) in capsys.readouterr().out
