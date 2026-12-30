import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "_tools"))

import clip
from clipper import media


@pytest.fixture(scope="session", autouse=True)
def nothing_of_mine(tmp_path_factory):
    home = tmp_path_factory.mktemp("mine")
    clip.FONTS, clip.STYLE = home / "fonts", home / "style.yaml"
    clip.FONTS.mkdir()


@pytest.fixture(scope="session")
def recorded(tmp_path_factory):
    path = tmp_path_factory.mktemp("screen") / "recorded.mp4"
    media.ffmpeg("-f", "lavfi", "-i", "color=0x303030:s=320x180:r=30:d=12", "-f", "lavfi", "-i", "sine=1000:r=48000:d=12",
                 "-vf", "drawbox=c=white:t=fill:enable='between(t,3,3.19)',select='eq(n,0)+eq(n,90)+eq(n,96)'", "-fps_mode", "vfr", path)
    return media.probe(path)
