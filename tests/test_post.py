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
    assert lines[:2] == ["TITLE: reel", "FCM: NON-DROP FRAME"]
    assert lines[3] == "001  AX       AA/V  C        00:01:01:15 00:01:03:00 00:00:00:00 00:00:01:15"
    assert lines[4] == "* FROM CLIP NAME: a.mp4"
    assert lines[5].startswith("002  AX") and lines[5].endswith("00:00:01:15 00:00:02:15")


def test_the_cut_list_counts_frames_the_way_a_camera_does():
    line = post.edl("reel", [{"clip": "a.mp4", "from": 3600, "frames": 30, "at": 0}], 30, {"a.mp4": {"fps": 29.971}}).splitlines()[3]
    assert "00:59:56:12 00:59:57:12" in line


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
