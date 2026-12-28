import numpy as np
import pytest

from clipper import cover, look, media


@pytest.fixture(scope="module")
def video(tmp_path_factory):
    path = tmp_path_factory.mktemp("done") / "clean.mp4"
    media.ffmpeg("-f", "lavfi", "-i", "testsrc2=s=1080x1920:r=30:d=4", "-vf", "gblur=sigma=30:enable='lt(t,2)+gt(t,3)'", path)
    return path


def test_the_sharpest_frame_is_chosen(video):
    assert 2 <= cover.sharpest(media.probe(video)) <= 3


@pytest.mark.parametrize("name", ["tiktok", "reels", "shorts"])
@pytest.mark.parametrize("faces", [[], [(300, 300, 480, 600)], [(300, 1000, 480, 600)]])
def test_the_title_survives_the_grid_crop_and_misses_the_face(name, faces):
    p, plain = look.platforms()[name], np.full((1920, 1080, 3), 128, np.uint8)
    image = cover.titled(p, plain, "He forgot to install it", faces)
    rows, cols = np.nonzero((image != 128).any(2))
    assert rows.min() >= 240 and rows.max() < 1680 and cols.min() >= 40 and cols.max() < 1040
    for x, y, w, h in faces:
        assert rows.max() < y or rows.min() > y + h


def test_a_cover_without_a_title_is_the_frame_itself():
    plain = np.full((1920, 1080, 3), 128, np.uint8)
    assert (cover.titled(look.platforms()["reels"], plain, "", []) == plain).all()
