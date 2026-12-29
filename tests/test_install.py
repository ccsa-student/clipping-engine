import runpy
import shutil
import subprocess
import sys
import venv
from pathlib import Path

import pytest

INSTALL = Path(__file__).parents[1] / "setup" / "install.py"


@pytest.fixture
def install(monkeypatch, tmp_path):
    real = venv.create

    def with_python(*version):
        monkeypatch.setattr(sys, "version_info", version)
        runpy.run_path(str(INSTALL))
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    monkeypatch.setattr(shutil, "which", lambda name: name if name == "ffmpeg" else None)
    monkeypatch.setattr(venv, "create", lambda home, with_pip, **more: real(home, **more))
    monkeypatch.setattr(subprocess, "run", lambda *asked, **more: None)
    return with_python


@pytest.mark.parametrize("version", [(3, 11, 9), (3, 15, 3)])
def test_a_python_the_speech_model_has_no_build_for_is_refused_with_one_that_works(version, install, tmp_path):
    with pytest.raises(SystemExit, match=r"(?s)3\.14.*winget install Python\.Python\.3\.14"):
        install(*version)
    assert not (tmp_path / ".clipping-engine").exists()


@pytest.mark.parametrize("version", [(3, 12, 0), (3, 13, 5), (3, 14, 10)])
def test_a_python_that_works_is_accepted(version, install, tmp_path):
    install(*version)
    assert (tmp_path / ".clipping-engine" / "venv" / "ready").exists()


def test_what_an_install_with_another_python_left_behind_is_cleared(install, tmp_path):
    left = tmp_path / ".clipping-engine" / "venv" / "Lib" / "numpy.pyd"
    left.parent.mkdir(parents=True)
    left.touch()
    install(3, 14, 10)
    assert not left.exists()


def test_packages_that_cannot_be_installed_are_said_in_a_sentence(install, tmp_path, monkeypatch):
    def fails(*asked, **more):
        raise subprocess.CalledProcessError(1, asked)
    monkeypatch.setattr(subprocess, "run", fails)
    with pytest.raises(SystemExit, match="could not be installed"):
        install(3, 13, 5)
    assert not (tmp_path / ".clipping-engine" / "venv" / "ready").exists()
