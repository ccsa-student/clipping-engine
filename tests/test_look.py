from pathlib import Path

import cv2
import numpy as np
import pytest

from clipper import look

PLATFORMS = list(look.platforms().values())
LONG = "Honestly the strangest thing that happened on that entire trip"


@pytest.mark.parametrize("p", PLATFORMS, ids=lambda p: p["file"])
@pytest.mark.parametrize("kind", ["caption", "title"])
def test_text_stays_inside_the_safe_area(p, kind):
    sprite, box = look.place(p, kind, LONG, y=1240)
    left, top, right, bottom = box
    safe = p["safe"]
    assert left >= safe["left"] and right <= look.W - safe["right"]
    assert top >= safe["top"] and bottom <= look.H - safe["bottom"]
    assert sprite.shape[:2] == (bottom - top, right - left)


@pytest.mark.parametrize("p", PLATFORMS, ids=lambda p: p["file"])
def test_text_goes_lower_only_when_asked_and_never_under_an_ordinary_posts_caption(p):
    _, (_, _, _, usual) = look.place(p, "caption", LONG, y=1190)
    _, (_, _, _, low) = look.place(p, "caption", LONG, y=1350)
    assert usual <= look.H - p["safe"]["bottom"] < low <= look.H - p["safe"]["bottom_without_ads"]


@pytest.mark.parametrize("p", PLATFORMS, ids=lambda p: p["file"])
def test_text_is_centred_on_the_frame(p):
    _, (left, _, right, _) = look.place(p, "caption", "Short one", y=1000)
    assert abs((left + right) / 2 - look.W / 2) <= 1


def test_wrapped_lines_are_balanced():
    p = look.platforms()["shorts"]
    lines = look.wrap(p, "caption", "I cannot believe that actually worked")
    widths = list(map(look.measure(p, "caption"), lines))
    assert " ".join(lines) == "I cannot believe that actually worked"
    assert min(widths) > 0.5 * max(widths)


@pytest.mark.parametrize("p", PLATFORMS, ids=lambda p: p["file"])
def test_a_long_title_gets_smaller_instead_of_taller(p):
    short, long = look.sized(p, "title", "Watch this"), look.sized(p, "title", "He asked one question and it got awkward")
    assert short == p
    assert len(look.wrap(long, "title", "He asked one question and it got awkward")) <= 3
    assert 0.7 * p["title"]["size"] <= long["title"]["size"] <= p["title"]["size"]


@pytest.mark.parametrize("p", PLATFORMS, ids=lambda p: p["file"])
@pytest.mark.parametrize("kind", ["caption", "title"])
def test_one_very_long_word_gets_smaller_instead_of_leaving_the_frame(p, kind):
    _, (left, _, right, _) = look.place(p, kind, "auf der Geschwindigkeitsbegrenzungsschilderreihe", y=1000)
    assert left >= p["safe"]["left"] and right <= look.W - p["safe"]["right"]


def under_the_buttons(p, box):
    left, top, right, bottom = box
    return right > look.W - p["buttons"]["right"] and bottom > p["buttons"]["from"]


@pytest.mark.parametrize("p", PLATFORMS, ids=lambda p: p["file"])
@pytest.mark.parametrize("y", [620, 760, 1080, 1190, 1350])
@pytest.mark.parametrize("kind, text", [("caption", "that nobody would ever have thought of"), ("caption", LONG), ("title", LONG),
                                        ("title", "Geschwindigkeitsbegrenzungsschilderreihe")])
def test_words_never_sit_under_the_apps_buttons(p, y, kind, text):
    assert not under_the_buttons(p, look.place(p, kind, text, y)[1])


@pytest.mark.parametrize("p", PLATFORMS, ids=lambda p: p["file"])
@pytest.mark.parametrize("where", ["bottom left", "bottom right"])
def test_a_mark_never_sits_under_the_apps_buttons(p, where):
    sprite, box = look.place(p, "mark", "Advertisement, paid for by the people who make it", where)
    assert not under_the_buttons(p, box) and box[0] >= p["safe"]["left"] and sprite.shape[1] == box[2] - box[0]


@pytest.mark.parametrize("name", ["tiktok", "reels"])
def test_a_title_above_the_buttons_may_be_wider(name):
    p = look.platforms()[name]
    boxes = [look.place(p, "title", LONG, y)[1] for y in (380, 1190)]
    high, low = (right - left for left, _, right, _ in boxes)
    assert high > low


def test_blend_only_touches_the_text_box():
    p = look.platforms()["tiktok"]
    frame = np.full((look.H, look.W, 3), 90, np.uint8)
    sprite, (l, t, r, b) = look.place(p, "caption", "Hello", y=1000)
    look.blend(frame, sprite, (l, t))
    assert frame[t:b, l:r].max() == 255 and frame[t:b, l:r].min() == 0
    frame[t:b, l:r] = 90
    assert (frame == 90).all()


def test_colours_come_from_the_platform_palette():
    for p in PLATFORMS:
        for kind in ("caption", "title"):
            assert p[kind]["color"] in p["palette"]


@pytest.mark.parametrize("p", PLATFORMS, ids=lambda p: p["file"])
@pytest.mark.parametrize("where", ["top left", "top right", "bottom left", "bottom right"])
def test_a_mark_sits_small_in_its_corner_of_the_safe_area(p, where):
    sprite, (left, top, right, bottom) = look.place(p, "mark", "@someone", where)
    safe = p["safe"]
    edge = p["buttons"]["right"] if "bottom" in where else safe["right"]
    assert (left == safe["left"]) == ("left" in where) and (right == look.W - edge) == ("right" in where)
    assert (top == safe["top"]) == ("top" in where) and (bottom == look.H - safe["bottom"]) == ("bottom" in where)
    assert bottom - top < 110


@pytest.mark.parametrize("p", PLATFORMS, ids=lambda p: p["file"])
def test_an_ad_label_can_be_read_on_a_white_wall(p):
    sprite, (left, top, right, bottom) = look.place(p, "mark", "#ad", "top left")
    wall = np.full((bottom - top, right - left, 3), 255, np.uint8)
    look.blend(wall, sprite, (0, 0))
    assert (wall.max(2) < 60).mean() > 0.1


def test_a_logo_file_keeps_its_shape_and_its_see_through_parts(tmp_path):
    logo = np.zeros((300, 900, 4), np.uint8)
    logo[:, 450:] = (0, 0, 255, 255)
    logo[:, :450, 2] = 255
    cv2.imwrite(str(tmp_path / "logo.png"), logo)
    sprite, (left, top, right, bottom) = look.place(look.platforms()["tiktok"], "mark", str(tmp_path / "logo.png"), "top right")
    assert (right - left) / (bottom - top) == pytest.approx(3, abs=0.1) and right - left <= 260
    assert sprite[20, 10].max() == 0 and sprite[20, -10, 2] == pytest.approx(1, abs=0.02)


@pytest.mark.parametrize("name, shape", [("Logo.PNG", (100, 200)), ("logo.jpg", (100, 200, 3)), ("logo.webp", (100, 200, 4))])
def test_a_logo_may_be_grey_or_a_photo_and_its_name_in_capitals(name, shape, tmp_path):
    cv2.imwrite(str(tmp_path / name), np.full(shape, 200, np.uint8))
    sprite, (left, top, right, bottom) = look.place(PLATFORMS[0], "mark", str(tmp_path / name), "top left")
    assert (right - left) / (bottom - top) == pytest.approx(2, abs=0.05) and sprite.shape[2] == 4


INTER = str(Path(__file__).parents[1] / "studio" / "inter" / "Inter.ttf")
BARLOW = str(look.SHARED / "fonts" / "instagram" / "BarlowCondensed-Regular.ttf")


def test_without_a_style_every_app_keeps_its_own_look():
    assert look.styled() == look.platforms()


@pytest.mark.parametrize("name", look.platforms())
def test_a_font_of_your_own_is_used_for_captions_and_only_there(name):
    plain, mine = look.platforms()[name], look.styled(font=INTER)[name]
    assert look.font(mine, "caption").getname()[0] == "Inter"
    assert look.font(mine, "title").getname() == look.font(plain, "title").getname()
    assert (look.place(mine, "mark", "@me", "top left")[0] == look.place(plain, "mark", "@me", "top left")[0]).all()
    assert look.font(look.styled(font=INTER, title=True)[name], "title").getname()[0] == "Inter"


def test_a_font_with_weights_is_bold_and_one_without_still_works():
    p, thin = look.styled(font=INTER)["tiktok"], look.load_font(INTER, 74, ())
    assert look.font(p, "caption").getlength("captions") > thin.getlength("captions")
    assert look.place(look.styled(font=BARLOW)["tiktok"], "caption", "Hello", 1000)[0].any()


@pytest.mark.parametrize("name", look.platforms())
@pytest.mark.parametrize("behind, words", [("#ffe14a", "#000000"), ("#123a8c", "#FFFFFF")])
def test_a_caption_background_is_painted_and_the_words_stay_readable(name, behind, words):
    p = look.styled(background=behind)[name]
    sprite = look.draw(p, "caption", "Hello there")
    h, w = sprite.shape[:2]
    want = np.array([int(behind[i:i + 2], 16) for i in (5, 3, 1)]) / 255
    assert np.allclose(sprite[h // 2, 12, :3], want, atol=0.02) and sprite[h // 2, 12, 3] > 0.98
    assert p["caption"]["color"] == words and p["title"] == look.platforms()[name]["title"]


def test_tall_letters_are_not_cut_off():
    sprite = look.draw(look.styled(font=INTER)["shorts"], "caption", "ÄÅ gjy")
    assert sprite[0, :, 3].max() < 0.2 and sprite[-1, :, 3].max() < 0.2
