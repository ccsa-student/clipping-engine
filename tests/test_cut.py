import pytest

from clipper import cut, look
from clipper.watch import Word

FPS = 30


def clip(words, seconds=20, quiet=()):
    level = [-20] * round(seconds / 0.05)
    for a, b in quiet:
        level[round(a / 0.05):round(b / 0.05)] = [-70] * (round(b / 0.05) - round(a / 0.05))
    return {"file": "a.mp4", "width": 1920, "height": 1080, "fps": 29.97, "duration": seconds, "sound": True, "hdr": False,
            "untagged": False, "level": level, "words": words, "motion": [], "language": "en"}


def said(text, start=1.0, each=0.4):
    return [Word(w, round(start + i * each, 2), round(start + (i + 1) * each - 0.02, 2), 0.9) for i, w in enumerate(text.split())]


def pick(start, end, says="", **more):
    return {"clip": "a.mp4", "start": start, "end": end, "says": says, "title": ""} | more


def shot(at, layout="full", **more):
    return {"at": at, "layout": layout, "crops": [[600, 0, 608, 1080]], "moves": [], "faces": 1, "title": 380, "text": 1190} | more


def test_the_frame_rate_follows_most_of_the_footage():
    clips = {"a.mp4": clip([]), "b.mp4": clip([]) | {"fps": 59.94}}
    assert cut.rate([pick(0, 3), pick(0, 9) | {"clip": "b.mp4"}], clips) == 60


def test_parts_cover_the_pick_without_dead_air_and_without_losing_a_frame():
    words = said("one two three") + said("four five six", 5)
    c = clip(words, quiet=[(2.3, 4.9)])
    parts = cut.timeline([pick(1, 6.3)], [[shot(1), shot(5.6)]], {"a.mp4": c}, FPS)
    assert [p["at"] for p in parts] == [0] + [sum(q["frames"] for q in parts[:i + 1]) for i in range(len(parts) - 1)]
    assert len(parts) == 3 and parts[1]["from"] == pytest.approx(4.9, abs=0.05)
    assert sum(p["frames"] for p in parts) / FPS == pytest.approx(1.35 + 1.4, abs=0.15)


def test_a_jump_cut_on_one_speaker_changes_size_a_little():
    words = said("one two three") + said("four five six", 5)
    parts = cut.timeline([pick(1, 6.3)], [[shot(1)]], {"a.mp4": clip(words, quiet=[(2.3, 4.9)])}, FPS)
    wide, tight = (p["crops"][0] for p in parts)
    assert wide[2] / tight[2] == pytest.approx(1.08, abs=0.01)
    assert tight[0] > wide[0] and tight[1] > wide[1]


def test_a_change_of_size_keeps_the_crop_on_a_speaker_who_moved():
    words = said("one two three") + said("four five six", 5)
    parts = cut.timeline([pick(1, 6.3)], [[shot(1, moves=[[1.5, 900]])]], {"a.mp4": clip(words, quiet=[(2.3, 4.9)])}, FPS)
    assert parts[1]["moves"][0][1] - parts[1]["crops"][0][0] == 300


def test_gameplay_without_a_face_never_changes_size_at_a_jump_cut():
    words = said("one two three") + said("four five six", 5)
    parts = cut.timeline([pick(1, 6.3)], [[shot(1, faces=0)]], {"a.mp4": clip(words, quiet=[(2.3, 4.9)])}, FPS)
    assert parts[0]["crops"] == parts[1]["crops"]


def test_screens_and_facecams_never_change_size_at_a_jump_cut():
    words = said("one two three") + said("four five six", 5)
    crops = [[0, 0, 480, 270], [500, 0, 800, 972]]
    parts = cut.timeline([pick(1, 6.3)], [[shot(1, "cam_top", crops=crops)]], {"a.mp4": clip(words, quiet=[(2.3, 4.9)])}, FPS)
    assert parts[0]["crops"] == parts[1]["crops"] == crops


def test_edited_words_keep_the_timing_of_what_was_said():
    words = said("we use cube control all day")
    told = cut.retell(words, "we use kubectl all day!")
    assert [w.text for w in told] == ["we", "use", "kubectl", "all", "day!"]
    assert (told[2].start, told[2].end) == (words[2].start, words[3].end)
    assert told[4].start == words[5].start


def test_words_taken_out_of_the_text_are_not_captioned():
    told = cut.retell(said("so um we ship it"), "we ship it")
    assert [w.text for w in told] == ["we", "ship", "it"] and told[0].start == pytest.approx(1.8)


def test_phrases_are_short_and_break_where_the_speaker_does():
    words = said("This is the first idea, and here comes a second one that runs on for longer than one screen should hold")
    lines = cut.phrases(words)
    texts = [t for t, _, _ in lines]
    assert texts[0] == "This is the first idea"
    assert all(len(t) <= 34 for t in texts) and all(len(t.split()) > 1 for t in texts)
    assert " ".join(texts).replace(",", "") == " ".join(w.text for w in words).replace(",", "")


@pytest.mark.parametrize("spoken, wanted", [
    ("All right, it's three o'clock UK time.", ["All right", "it's three o'clock UK time"]),
    ("You're working on the KDE flavor of Ubuntu", ["You're working", "on the KDE flavor of Ubuntu"]),
])
def test_a_long_line_breaks_where_a_person_would_break_it(spoken, wanted):
    assert [t for t, _, _ in cut.phrases(said(spoken))] == wanted


@pytest.mark.parametrize("name", ["tiktok", "reels", "shorts"])
def test_a_phrase_never_takes_more_than_two_lines_on_its_platform(name):
    p = look.platforms()[name]
    words = said("sorry you were making top eight before packaging was disappointed Computer Operating System and Kubuntu")
    texts = [t for t, _, _ in cut.phrases(words, p)]
    assert max(len(look.wrap(p, "caption", t)) for t in texts) <= 2
    assert " ".join(texts) == " ".join(w.text for w in words)


@pytest.mark.parametrize("name, spoken", [("reels", "and Kubuntu wonderful mommy warm"), ("tiktok", "disappointed Computer Operating")])
def test_a_phrase_takes_two_lines_at_most_beside_the_buttons_as_well(name, spoken):
    p = look.platforms()[name]
    assert len(look.wrap(look.beside(p), "caption", spoken)) > 2
    assert max(len(look.wrap(look.beside(p), "caption", t)) for t, _, _ in cut.phrases(said(spoken), p)) <= 2


def test_a_pause_starts_a_new_phrase():
    lines = cut.phrases(said("wait for it", 1) + said("there it is", 4))
    assert [t for t, _, _ in lines] == ["wait for it", "there it is"]


def test_phrases_hold_until_the_next_one_unless_there_is_a_long_gap():
    lines = cut.phrases(said("wait for it.", 1) + said("there it is.", 2.5) + said("now go", 9))
    assert lines[0][2] == lines[1][1]
    assert 0 < lines[1][2] - 3.7 < 0.8


def test_questions_keep_their_mark_and_full_stops_go():
    texts = [t for t, _, _ in cut.phrases(said("Did it work? Yes it did."))]
    assert texts == ["Did it work?", "Yes it did"]


def test_words_to_bleep_are_starred_in_the_captions():
    words, spans = cut.bleep(said("what the hell is this Hell, no"), ["hell"])
    assert [w.text for w in words] == ["what", "the", "h***", "is", "this", "H***,", "no"]
    assert len(spans) == 2 and spans[0] == (words[2].start, words[2].end)


def test_captions_land_on_the_cut_video_not_the_source():
    words = said("one two three") + said("four five six", 5)
    c = clip(words, quiet=[(2.3, 4.9)])
    picks = [pick(1, 6.3, "one two three four five six")]
    parts = cut.timeline(picks, [[shot(1)]], {"a.mp4": c}, FPS)
    lines = cut.captions(picks, parts, {"a.mp4": c}, FPS)
    assert [l["text"] for l in lines] == ["one two three", "four five six"]
    assert lines[1]["from"] / FPS == pytest.approx(parts[1]["at"] / FPS + 0.1, abs=0.06)
    assert lines[-1]["to"] <= sum(p["frames"] for p in parts)


COUNTED = {"words": [Word(t, i, i + 0.8, 1) for i, t in enumerate("One two three four five six".split())]}


@pytest.mark.parametrize("start, end, captions", [
    (1, 3.9, "two 3, four"),
    (0, 5.9, "One two 3, four five six"),
    (2, 3.9, "3, four"),
    (3, 5.9, "four five six"),
])
def test_captions_follow_when_a_moment_is_made_longer_or_shorter(start, end, captions):
    pick = {"start": start, "end": end, "says": "two 3, four", "says_for": [1, 3.9]}
    assert cut.fitted(pick, COUNTED) == captions


def test_words_written_where_nobody_speaks_are_spread_over_the_moment():
    clips, picks = {"a.mp4": clip([])}, [pick(2, 6, "look at this jump")]
    parts = cut.timeline(picks, [[shot(2)]], clips, FPS)
    lines = cut.captions(picks, parts, clips, FPS)
    assert " ".join(l["text"] for l in lines) == "look at this jump" and lines[0]["from"] == 0 and lines[-1]["to"] == 120


def test_words_to_bleep_are_starred_in_any_text():
    assert cut.starred("Damn, that was a damned mess", ["damn*"]) == "D***, that was a d***** mess"


def test_a_bleep_covers_the_word_whether_it_was_misheard_or_cleaned_up():
    clips = {"a.mp4": clip(said("that dam thing is damn loud"))}
    moment = pick(1, 4, "that damn thing is d*mn loud")
    assert [start for start, _ in cut.rude(moment, clips, ["damn"])] == [1.25, 2.45]


def test_a_word_to_bleep_right_before_or_after_the_moment_is_covered_too():
    clips = {"a.mp4": clip(said("oh damn that is so damn loud"))}
    assert cut.rude(pick(1.8, 2.98, "that is so"), clips, ["damn"]) == [(1.25, 1.93), (2.85, 3.53)]


def test_a_word_taken_out_of_the_captions_stays_out():
    assert cut.fitted({"start": 0, "end": 3.9, "says": "two four", "says_for": [0, 3.9]}, COUNTED) == "two four"


def test_words_written_for_where_a_moment_was_moved_to_are_kept():
    said = "one two three four five six seven eight".split()
    clip = {"words": [Word(w, i, i + 0.9, 1.0) for i, w in enumerate(said)]}
    assert cut.fitted({"start": 2, "end": 7.9, "says": "Three, four, 5 six seven eight.", "says_for": [0, 4.9]}, clip) == "Three, four, 5 six seven eight."


@pytest.mark.parametrize("start, end, says, before, kept", [
    (0, 9.9, "we went to the", [0, 3.9], "we went to the store and the car was gone"),
    (2, 3.9, "store 4", [0, 9.9], "store 4"),
])
def test_corrected_words_survive_a_moment_made_longer_and_rewritten_ones_a_shorter_one(start, end, says, before, kept):
    text = "we went to a store and the car was gone" if start == 0 else "we went store for a car that was long gone"
    heard = {"words": [Word(w, i, i + 0.9, 1.0) for i, w in enumerate(text.split())]}
    assert cut.fitted({"start": start, "end": end, "says": says, "says_for": before}, heard) == kept


def test_words_written_for_a_part_nobody_talks_in_stay_when_it_moves():
    assert cut.fitted({"start": 3, "end": 7, "says": "look at this jump", "says_for": [2, 6.01]}, {"words": []}) == "look at this jump"


def test_a_word_to_bleep_is_starred_beside_a_word_that_was_added():
    clips = {"a.mp4": clip(said("what the hell now"))}
    picks = [pick(1, 3, "what the hell yeah now")]
    parts = cut.timeline(picks, [[shot(1)]], clips, FPS)
    assert "hell" not in " ".join(l["text"] for l in cut.captions(picks, parts, clips, FPS, banned=["hell"]))


def test_title_shows_first_and_captions_follow_the_shot_they_are_in():
    parts = [shot(0, pick=0, frames=60), shot(60, pick=0, frames=90, title=700, text=740)]
    lines = [{"pick": 0, "text": "hello", "from": 10, "to": 80}]
    events = cut.events(parts, lines, ["Look at this"], FPS)
    assert events[0] == (0, 10, [("title", "Look at this", 380)])
    assert events[1] == (10, 60, [("title", "Look at this", 380), ("caption", "hello", 1190)])
    assert events[2] == (60, 80, [("title", "Look at this", 700), ("caption", "hello", 740)])
    assert events[-1][1] == 150 and events[-1][2] == []
    assert all(a[1] == b[0] for a, b in zip(events, events[1:]))


def test_marks_stay_on_and_the_closing_line_ends_the_video():
    parts = [shot(0, pick=0, frames=300)]
    events = cut.events(parts, [], [""], FPS, always=[("mark", "@me", "top left")], closing="Full episode on YouTube")
    assert events[0] == (0, 225, [("mark", "@me", "top left")])
    assert events[1] == (225, 300, [("mark", "@me", "top left"), ("title", "Full episode on YouTube", 380)])


def test_words_left_out_of_a_moment_are_not_in_its_captions():
    clips = {"a.mp4": clip(said("one two three. four five six. seven eight nine."))}
    picks = [pick(1, 4.6, "one two three. seven eight nine.", without=[[2.2, 3.38]])]
    parts = cut.timeline(picks, [[shot(1)]], clips, FPS)
    lines = cut.captions(picks, parts, clips, FPS)
    assert [l["text"] for l in lines] == ["one two three", "seven eight nine"]
    assert lines[1]["from"] == parts[1]["at"] + round((3.4 - parts[1]["from"]) * FPS) and lines[-1]["to"] <= parts[-1]["at"] + parts[-1]["frames"]


@pytest.mark.parametrize("now, before, says, captions", [
    ([1, 3.9, [2, 2.9]], [1, 3.9], "two three four", "two four"),
    ([1, 3.9], [1, 3.9, [2, 2.9]], "2 four", "2 three four"),
    ([1, 5.9, [2, 2.9]], [1, 3.9, [2, 2.9]], "2 four", "2 four five six"),
    ([1, 3.9, [2, 2.9]], [1, 3.9, [2, 2.9]], "all my own", "all my own"),
])
def test_captions_follow_when_words_are_left_out_or_put_back(now, before, says, captions):
    start, end, *without = now
    assert cut.fitted({"start": start, "end": end, "without": without, "says": says, "says_for": before}, COUNTED) == captions


def test_captions_known_to_be_for_other_times_are_not_taken_for_new_ones():
    pick = {"start": 1, "end": 3.9, "without": [[2, 2.9]], "says": "two 3, four", "says_for": [1, 3.9]}
    assert cut.fitted(pick, COUNTED, sure=True) == "two four"
