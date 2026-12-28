import pytest

from clipper import pick
from clipper.watch import HOP, Word


def talk(text, start=0.0, pace=0.3):
    words = []
    for w in text.split():
        if w.startswith("<"):
            start += float(w[1:-1])
            continue
        words.append(Word(w, round(start, 2), round(start + pace * 0.9, 2), 0.95))
        start += pace
    return words


def clip(words, length, name="a.mp4", loud=()):
    level = [-60] * round(length / HOP)
    for s, e, db in [(w.start, w.end + 0.05, -20) for w in words] + list(loud):
        level[round(s / HOP):round(e / HOP)] = [db] * (round(e / HOP) - round(s / HOP))
    return {"file": name, "duration": length, "words": words, "level": level, "motion": []}


def test_sentences_end_at_punctuation_and_where_a_new_one_starts_after_a_pause():
    words = talk("Hello there. This runs on <1.5> Until a pause")
    assert [" ".join(w.text for w in s) for s in pick.sentences(words)] == ["Hello there.", "This runs on", "Until a pause"]


def test_a_pause_inside_a_sentence_does_not_end_it():
    words = talk("Do markets behave <1.1> rationally? Nope.")
    assert [" ".join(w.text for w in s) for s in pick.sentences(words)] == ["Do markets behave rationally?", "Nope."]


def test_dead_air_is_cut_and_a_loud_gap_is_kept():
    words = talk("one two <1.2> three four <1.2> five six")
    c = clip(words, 6, loud=[(words[3].end, words[4].start, -18)])
    pieces = pick.pieces(c, words[0].start, words[-1].end)
    assert len(pieces) == 2
    assert pieces[0][1] < words[2].start - 0.3 and pieces[1][0] < words[2].start
    assert pieces[1][1] >= words[-1].end


def test_a_cut_never_lands_inside_a_word():
    words = talk("a few words here <0.9> then some more <0.8> and the end")
    c = clip(words, 8)
    for start, end in pick.pieces(c, words[0].start, words[-1].end):
        assert not any(w.start < t < w.end for w in words for t in (start, end))


@pytest.mark.parametrize("strong, weak", [
    ("Why does nobody talk about this?", "And so it was fine I guess."),
    ("The biggest mistake I ever made cost me 40,000 dollars.", "It is a thing that we did there."),
    ("Stop doing this with your camera.", "Um yeah okay so basically."),
])
def test_a_strong_opening_beats_a_weak_one(strong, weak):
    assert pick.hook(strong.split())[0] > pick.hook(weak.split())[0] + 0.2


def test_a_greeting_or_a_plug_is_marked_down():
    def best(text):
        words = talk(text)
        return pick.moments([clip(words, words[-1].end + 1)], 8, (3, 8))["picks"][0]["score"]
    assert best("Never trust the first answer. It was wrong for nine years.") > 15 + best("Never trust the first answer. Subscribe now for nine years more.")


def test_moments_never_overlap_and_the_best_opening_goes_first():
    dull = "It was a day like the others and we went on with it for some time. "
    text = dull * 3 + "<1> Why does nobody ever tell you the truth about money? You lose 90 percent of it in one year. <1> " + dull * 3
    words = talk(text)
    found = pick.moments([clip(words, words[-1].end + 1)], seconds=20, span=(4, 10))
    chosen = found["picks"]
    assert chosen[0]["says"].startswith("Why does nobody")
    times = sorted((p["start"], p["end"]) for p in found["picks"] + found["runners_up"])
    assert all(a[1] <= b[0] for a, b in zip(times, times[1:]))
    assert sum(p["end"] - p["start"] for p in chosen) <= 20


def test_a_reel_lasts_as_long_as_asked_after_its_pauses_are_cut():
    words = talk("Why does this always break? <3> Nobody knows the reason at all. <3> " * 12)
    c = clip(words, words[-1].end + 1)
    picks = pick.moments([c], 30, (3, 8))["picks"]
    assert 22 < sum(b - a for p in picks for a, b in pick.pieces(c, p["start"], p["end"])) <= 30


def test_every_moment_says_why_it_was_chosen():
    words = talk("Why does this always break? Nobody knows the reason. " * 4)
    for p in pick.moments([clip(words, words[-1].end + 1)], 30, (4, 10))["picks"]:
        assert p["why"] and 0 <= p["score"] <= 100


def test_a_clip_without_speech_is_picked_at_its_loudest_action():
    c = clip([], 60, loud=[(40, 42, -8)])
    c["motion"] = [1.0] * 78 + [9.0] * 8 + [1.0] * 34
    best = pick.moments([c], 8, (4, 8))["picks"][0]
    assert best["start"] < 40 < best["end"] and best["says"] == ""


def test_moments_come_from_more_than_one_clip():
    text = "Why does nobody talk about this? It cost me 500 dollars and a friend. <1> " * 4
    a, b = (clip(talk(text), len(talk(text)) * 0.3 + 5, n) for n in ("a.mp4", "b.mp4"))
    assert {p["clip"] for p in pick.moments([a, b], 24, (4, 8))["picks"]} == {"a.mp4", "b.mp4"}


def test_a_moment_without_speech_has_plain_numbers():
    best = pick.moments([clip([], 60, loud=[(40, 42, -8)])], 8, (4, 8))["picks"][0]
    assert type(best["start"]) is type(best["end"]) is float


def test_a_talking_clip_shorter_than_a_moment_keeps_its_words():
    words = talk("Why does nobody talk about this? It broke.")
    best = pick.moments([clip(words, 3)], 600, (15, 50))["picks"][0]
    assert best["says"] == "Why does nobody talk about this? It broke." and "nobody" not in best["why"]


def test_speech_without_sentences_is_cut_between_words():
    words = talk("word " * 300)
    best = pick.moments([clip(words, 91, loud=[(40.1, 40.7, -8)])], 45, (4, 11))["picks"][0]
    assert best["says"] and not any(w.start < t < w.end for w in words for t in (best["start"], best["end"]))
