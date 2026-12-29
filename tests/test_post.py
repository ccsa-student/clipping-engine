import json

import pytest

from clipper import look, post

PLATFORMS = look.platforms()
BRAND = post.BRAND | {"hashtags": ["coding"]}
BRIEF = post.BRIEF | {"campaign": "Caleb", "hashtags": ["#ClippedWithWayin", "WayinVideo"], "mentions": ["@caleb"], "disclosure": "#ad"}
POST = {"video": "reel", "title": "He forgot to install it", "text": "He forgot to install it", "hashtags": ["rust"], "cover": {"at": 1, "title": ""}}


def test_subtitles_are_numbered_and_timed():
    lines = [{"text": "one two", "from": 0, "to": 45}, {"text": "three", "from": 60, "to": 3690}]
    assert post.srt(lines, 30) == "1\n00:00:00,000 --> 00:00:01,500\none two\n\n2\n00:00:02,000 --> 00:02:03,000\nthree\n"


def test_the_cut_list_names_each_source_and_where_it_lands():
    parts = [{"clip": "a.mp4", "from": 61.5, "frames": 45, "at": 0}, {"clip": "b.mp4", "from": 0, "frames": 30, "at": 45}]
    lines = post.edl("reel", parts, 30, {"a.mp4": {"fps": 30}, "b.mp4": {"fps": 25}}).splitlines()
    assert lines[:2] == ["TITLE: reel 30 fps", "FCM: NON-DROP FRAME"]
    assert lines[3] == "001  AX       AA/V  C        00:01:01:15 00:01:03:00 00:00:00:00 00:00:01:15"
    assert lines[4] == "* FROM CLIP NAME: a.mp4"
    assert lines[5].startswith("002  AX") and lines[5].endswith("00:00:01:15 00:00:02:15")


def test_the_cut_list_counts_frames_the_way_a_camera_does():
    line = post.edl("reel", [{"clip": "a.mp4", "from": 3600, "frames": 30, "at": 0}], 30, {"a.mp4": {"fps": 29.971}}).splitlines()[3]
    assert "00:59:56:12 00:59:57:12" in line


CAMERA = {"file": "/films/A 1.mov", "fps": 29.97, "duration": 600, "sound": True, "timecode": "10:15:20;00"}
SCREEN = {"file": "/films/b.mp4", "fps": 60, "duration": 90, "sound": False, "timecode": ""}


def listed(start, rate, **clip):
    return post.edl("reel", [{"clip": "a.mp4", "from": start, "frames": 2 * rate, "at": 0}], rate, {"a.mp4": SCREEN | clip}).splitlines()


@pytest.mark.parametrize("timecode, rate, frame", [("", 30, 0), ("01:00:00:00", 25, 90000), ("00:00:59;29", 30, 1799), ("00:01:00;02", 30, 1800), ("00:10:00;00", 30, 17982),
                                                   ("01:00:00;00", 30, 107892), ("00:01:00;04", 60, 3600), ("01:00:00;00", 60, 215784), ("10:15:20:110", 120, 4430510)])
def test_a_cameras_timecode_is_turned_into_a_frame_number_and_back(timecode, rate, frame):
    assert post.first(timecode, rate) == frame
    assert post.label(frame, rate, ";" in timecode) == (timecode or "00:00:00:00")


def test_the_cut_list_counts_from_the_cameras_own_timecode():
    assert "10:16:21:13 10:16:23:13 00:00:00:00 00:00:02:00" in listed(61.5, 30, **CAMERA | {"timecode": "10:15:20:00"})[3]


@pytest.mark.parametrize("fps, rate", [(119.88, 120000 / 1001), (239.76, 240000 / 1001), (47.95, 48000 / 1001), (48, 48), (100, 100), (120, 120), (29.6, 30000 / 1001)])
def test_a_camera_is_counted_at_the_rate_it_was_built_for(fps, rate):
    assert post.counted({"fps": fps}) == rate


def test_slow_motion_is_cut_where_its_own_frame_numbers_say():
    assert "00:09:59:12 00:10:01:12" in listed(600, 30, fps=119.88)[3]
    assert "10:16:10:26 10:16:12:26" in listed(50, 30, fps=119.88, timecode="10:15:20:110")[3]


def test_a_recording_that_crosses_midnight_starts_again_at_nought():
    assert "23:59:59:00 00:00:01:00" in listed(1, 30, fps=30, timecode="23:59:58:00")[3]


def test_the_cut_list_says_where_a_camera_skips_numbers():
    lines = post.edl("reel", [{"clip": n, "from": 61.5, "frames": 60, "at": at} for n, at in (("a", 0), ("b", 60), ("a", 120))], 30, {"a": CAMERA, "b": SCREEN}).splitlines()
    assert [line for line in lines if line.startswith("FCM")] == [f"FCM: {kind}DROP FRAME" for kind in ("NON-", "", "NON-", "")]
    assert "10:16:21;15 10:16:23;15 00:00:00:00 00:00:02:00" in next(line for line in lines if line.startswith("001"))
    assert "00:01:01:15 00:01:03:15 00:00:02:00 00:00:04:00" in next(line for line in lines if line.startswith("002"))


@pytest.mark.parametrize("fps, rate", [(60, 30), (50, 25), (30, 30), (24, 24)])
def test_the_cut_list_says_its_rate_and_stays_within_what_editors_offer(fps, rate):
    lines = listed(61 + (rate - 1) / rate, fps)
    assert lines[0] == f"TITLE: reel {rate} fps"
    assert f"00:01:01:{rate - 1} 00:01:03:{rate - 1} 00:00:00:00 00:00:02:00" in lines[3]


def test_cuts_on_odd_frames_leave_no_hole_in_a_list_at_half_the_rate():
    parts = [{"clip": "a", "from": 10, "frames": n, "at": at} for n, at in ((61, 0), (61, 61), (1, 122), (60, 123))]
    cuts = [line.split()[4:] for line in post.edl("reel", parts, 60, {"a": SCREEN}).splitlines() if line[:3].isdigit()]
    assert [c[3] for c in cuts[:-1]] == [c[2] for c in cuts[1:]] and all(c[2] < c[3] for c in cuts)
    assert cuts[-1][3] == "00:00:03:02"


def timeline(parts, fps, clips={"a": CAMERA, "b": SCREEN}):
    return json.loads(post.otio("reel", parts, fps, clips, lambda file: f"at {file}"))


def span(cut):
    start, long = cut["source_range"]["start_time"], cut["source_range"]["duration"]
    return start["value"], long["value"], round(start["rate"], 3)


def test_the_timeline_file_counts_each_clip_at_its_own_rate_from_its_own_timecode():
    made = timeline([{"clip": "a", "from": 4, "frames": 60, "at": 0}, {"clip": "b", "from": 10, "frames": 60, "at": 60}], 30)
    picture, sound = made["tracks"]["children"]
    first, second = picture["children"]
    begin = post.first("10:15:20;00", 30)
    assert span(first) == (begin + 120, 60, 29.97) and span(second) == (600, 120, 60)
    media = first["media_references"]["DEFAULT_MEDIA"]
    assert media["target_url"] == "at /films/A 1.mov" and media["available_range"]["start_time"]["value"] == begin
    assert media["available_range"]["duration"]["value"] == 17982
    assert (picture["kind"], sound["kind"]) == ("Video", "Audio")
    assert [c["OTIO_SCHEMA"] for c in sound["children"]] == ["Clip.2", "Gap.1"] and span(sound["children"][1])[1] == 120


def test_a_long_timeline_of_mixed_rates_does_not_drift():
    parts = [{"clip": "ab"[i % 2], "from": i, "frames": 47, "at": 47 * i} for i in range(200)]
    cuts = timeline(parts, 30)["tracks"]["children"][0]["children"]
    assert sum(long / c["source_range"]["duration"]["rate"] for c in cuts for _, long, _ in [span(c)]) == pytest.approx(47 * 200 / 30, abs=0.02)


def test_an_untouched_post_starts_from_the_opening_line():
    blank = {"title": "", "text": "", "hashtags": []}
    filled = post.filled(blank, [{"says": "Oh, do I not have Redis installed? Yeah, okay.", "title": ""}])
    assert filled["text"] == filled["title"] == "Oh, do I not have Redis installed?"
    assert post.filled(blank, [{"says": "", "title": ""}])["text"] == ""
    assert post.filled(blank, [{"says": "Hi there. Bye.", "title": "Watch this"}])["title"] == "Watch this"
    assert post.filled(blank | {"text": "Mine"}, [{"says": "Hi there.", "title": ""}])["text"] == "Mine"


def test_a_paid_post_says_so_first_and_carries_what_the_brief_asks_for():
    title, text = post.written(PLATFORMS["tiktok"], POST, BRAND, BRIEF)
    assert text == "#ad He forgot to install it @caleb\n\n#ClippedWithWayin #WayinVideo #rust #coding"
    assert title == ""


def test_what_is_already_in_the_text_is_not_repeated():
    own = POST | {"text": "#ad with @Caleb #WayinVideo", "hashtags": ["Rust", "rust"]}
    text = post.written(PLATFORMS["tiktok"], own, BRAND, BRIEF)[1]
    assert text == "#ad with @Caleb #WayinVideo\n\n#ClippedWithWayin #Rust #coding"


def test_hashtags_stop_at_the_platforms_limit_and_the_brief_goes_first():
    many = POST | {"hashtags": [f"tag{i}" for i in range(9)]}
    text = post.written(PLATFORMS["reels"], many, BRAND, BRIEF)[1]
    assert text.split("\n\n")[1] == "#ClippedWithWayin #WayinVideo #tag0 #tag1"


def test_only_youtube_gets_a_title_and_it_is_cut_at_a_word():
    long = POST | {"title": "word " * 30}
    title = post.written(PLATFORMS["shorts"], long, BRAND, post.BRIEF)[0]
    assert len(title) <= 100 and title.endswith("word")


def test_an_unpaid_post_has_no_label():
    assert post.written(PLATFORMS["tiktok"], POST, post.BRAND, post.BRIEF)[1] == "He forgot to install it\n\n#rust"


@pytest.mark.parametrize("text, broken", [
    ("#ad He forgot @caleb #ClippedWithWayin #WayinVideo", None),
    ("He forgot @caleb #ClippedWithWayin #WayinVideo", "starts with #ad"),
    ("#adhd He forgot @caleb #ClippedWithWayin #WayinVideo", "starts with #ad"),
    ("#ad He forgot @caleb #WayinVideo", "#ClippedWithWayin"),
    ("#ad He forgot #ClippedWithWayin #WayinVideo", "@caleb"),
    ("#ad He forgot @caleb #ClippedWithWayin #WayinVideo #a #b #c", "at most 5 hashtags"),
    ("#ad damn @caleb #ClippedWithWayin #WayinVideo", "damn"),
    ("#ad " + "x" * 2300 + " @caleb #ClippedWithWayin #WayinVideo", "2200"),
])
def test_the_wording_is_checked_against_the_platform_and_the_brief(text, broken):
    failed = [line for ok, line in post.wording(PLATFORMS["tiktok"], "", text, BRIEF | {"avoid": ["damn"]}) if not ok]
    assert failed == [] if broken is None else len(failed) == 1 and broken in failed[0]


def test_a_hashtag_that_only_begins_like_the_label_is_not_the_label():
    assert post.written(PLATFORMS["tiktok"], POST | {"text": "#adhd tips"}, post.BRAND, BRIEF)[1].startswith("#ad #adhd tips")


def test_words_to_avoid_are_looked_for_on_screen_too():
    failed = [line for ok, line in post.wording(PLATFORMS["tiktok"], "", "fine", post.BRIEF | {"avoid": ["damn"]}, "that damn thing") if not ok]
    assert failed == ["TikTok leaves out damn"]


def test_the_views_a_campaign_needs_are_worked_out():
    assert post.payout(BRIEF | {"per_1000_views": 1.5, "payout": [5, 350]}) == "Pays 1.5 per 1,000 views: the first payout (5) needs 3,334 views, the most (350) is reached at 233,334."
    assert post.payout(post.BRIEF) == "" and post.payout(BRIEF | {"per_1000_views": 1.5, "payout": [350]}) == ""


def test_the_check_says_pass_or_what_failed_on_its_first_line():
    good, bad = (True, "tiktok.mp4 is 1080x1920"), (False, "reels.mp4 is 200 s, the most is 180")
    assert post.report({"reel": [good]}, []).splitlines()[0] == "pass"
    told = post.report({"reel": [good, bad]}, ["Submit the link within 30 minutes"])
    assert told.splitlines()[0] == "fail: reel: reels.mp4 is 200 s, the most is 180"
    assert "- [x] tiktok.mp4 is 1080x1920" in told and "- [ ] reels.mp4 is 200 s" in told and "Submit the link" in told
