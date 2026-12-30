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


def why(words, length, loud=()):
    return pick.moments([clip(words, length, loud=loud)], 3, (1, 2))["picks"][0]["why"]


def test_the_next_sentence_is_not_a_reaction_and_a_laugh_is():
    words = talk("Nobody ever saw it. <0.2> The day after that one we went on and on for a while")
    assert "gets a reaction" not in why(words, 8)
    laughed = talk("Nobody ever saw it. <1.6> The day after that one we went on and on for a while")
    assert "gets a reaction" in why(laughed, 9, loud=[(1.3, 2.7, -18)])


def test_a_reel_opens_on_the_moment_with_the_best_first_line():
    late = "We went to the shop on that day. You never guess the biggest mistake: 90 dollars, why?"
    early = "Why does nobody ever tell you this? We went to the shop on that day and came back."
    words = talk(f"{late} <2> {early}")
    first = pick.moments([clip(words, words[-1].end + 1)], 12, (4, 5.5))["picks"][0]
    assert first["says"].startswith("Why does nobody")


def test_every_word_in_the_guide_is_read_as_a_word():
    guide = pick.guide()
    assert all(isinstance(w, str) for w in [*guide["leaning"], *guide["housekeeping"], *(c for _, *cues in guide["openings"].values() for c in cues)])
    assert pick.hook("No we did that".split())[0] < pick.hook("There we did that".split())[0]


def test_a_long_silent_clip_gives_as_many_moments_as_asked_when_one_part_is_loudest():
    c = clip([], 1200, loud=[(100, 140, -8), *((s, s + 2, -20) for s in range(200, 1200, 100))])
    assert len(pick.moments([c], 45, (4, 11), 6)["picks"]) == 6


def test_the_transcript_has_the_times_to_cut_at_and_what_happens_between_the_words():
    words = talk("Nobody ever saw it. <3> It was gone.", start=59.5)
    c = clip(words, 70, loud=[(61.2, 62.4, -18)]) | {"chapters": [[61.0, "funny"]]}
    lines = pick.transcript(c)
    assert lines == ["0:59.38-1:00.92  Nobody ever saw it.", "1:01.00  [marker in the recording: funny]", "1:01.20-1:02.40  [loud, nobody talking]", "1:03.58-1:04.82  It was gone."]


def test_music_all_through_a_clip_is_not_written_down_as_reactions():
    words = talk("Nobody ever saw it. <3> It was gone. <3> We left. <3> That was all.")
    assert not any("[" in line for line in pick.transcript(clip(words, 20, loud=[(w.end + 0.05, w.end + 3, -19) for w in words if w.text[-1] == "."])))


def test_a_long_laugh_in_a_short_clip_is_written_down():
    words = talk("Did you just see that happen? <2.2> No way that was real.")
    assert any("[loud, nobody talking]" in line for line in pick.transcript(clip(words, 12, loud=[(words[5].end + 0.1, words[6].start - 0.1, -17)])))


def test_a_clip_nobody_talks_in_says_so():
    assert pick.transcript(clip([], 20)) == ["Nobody speaks in this clip."]


def test_a_moment_viewers_marked_is_preferred_and_says_so():
    words = talk("It was a day like the others and we went on with it. <1> " * 6)
    c = clip(words, words[-1].end + 1)
    marked = {"from": words[39].start, "to": words[51].end, "strength": 1.0, "source": "twitch"}
    best = pick.moments([c | {"signals": [marked]}], 5, (3, 5))["picks"][0]
    assert best["start"] < words[39].start + 1 and best["end"] > words[51].end - 1 and "marked by twitch" in best["why"]
    plain = pick.moments([c], 5, (3, 5))["picks"][0]
    assert best["score"] - plain["score"] == pick.guide()["signals"] and "marked" not in plain["why"]


def test_a_mark_in_a_clip_nobody_talks_in_is_a_moment():
    marked = {"from": 500, "to": 530, "strength": 1.0, "source": "marker"}
    best = pick.moments([clip([], 1200, loud=[(s, s + 2, -30) for s in range(0, 400, 20)]) | {"signals": [marked]}], 8, (4, 8))["picks"][0]
    assert 500 <= best["start"] < best["end"] <= 530


def test_a_question_left_without_its_answer_is_worth_less():
    asked = clip(talk("Why did they all leave so early that night? How bad was it really in the end?"), 6)
    answered = clip(talk("Why did they all leave so early that night? It was really bad in the very end."), 6)
    left, told = (pick.moments([c], 45, [4, 11])["picks"][0] for c in (asked, answered))
    assert left["score"] < told["score"] and "ends on a finished sentence" not in left["why"]


def test_what_is_left_out_of_a_moment_is_cut_and_leaves_no_silence_behind():
    words = talk("one two three <0.8> four five six <0.8> seven eight nine")
    c = clip(words, 6)
    kept = pick.pieces(c, 0, 4.5, [[words[3].start - 0.12, words[5].end + 0.25]])
    assert kept == [(0, pytest.approx(words[2].end + 0.15)), (pytest.approx(words[6].start - 0.1), 4.5)]


def test_a_short_pause_before_what_is_left_out_is_closed():
    words = talk("one two three <0.45> four five six")
    c = clip(words, 4)
    assert pick.pieces(c, 0, 3.2, [[words[3].start, 3.2]]) == [(0, pytest.approx(words[2].end + 0.15))]


def test_a_laugh_beside_what_is_left_out_stays():
    words = talk("one two three <1.2> four five six")
    c = clip(words, 4, loud=[(words[2].end, words[3].start, -18)])
    assert pick.pieces(c, 0, 3.2, [[words[3].start, 3.2]]) == [(0, words[3].start)]


def test_a_blink_between_two_parts_left_out_goes_with_them():
    words = talk("one two three four five six seven eight nine")
    c = clip(words, 3)
    assert pick.pieces(c, 0, 2.7, [[0.9, 1.38], [1.5, 1.8]]) == [(0, 0.9), (1.8, 2.7)]


def test_leaving_nothing_out_changes_nothing():
    words = talk("one two three <1.2> four five six")
    c = clip(words, 4)
    assert pick.pieces(c, 0, 3.2, []) == pick.pieces(c, 0, 3.2) and len(pick.pieces(c, 0, 3.2)) == 2
