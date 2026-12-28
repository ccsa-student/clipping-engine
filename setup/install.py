import os
import shutil
import subprocess
import sys
import venv
from pathlib import Path

HERE = Path(__file__).parent
HOME = Path.home() / ".clipping-engine" / "venv"
PYTHON = HOME / ("Scripts/python.exe" if os.name == "nt" else "bin/python")

if sys.version_info < (3, 12):
    raise SystemExit("This needs Python 3.12 or newer. Get it from python.org, then try again.")
if not shutil.which("ffmpeg"):
    raise SystemExit("ffmpeg is missing. Install it with `winget install Gyan.FFmpeg` or `brew install ffmpeg`, then open a new window.")
venv.create(HOME, with_pip=True)
for name in ["requirements.txt"] + ["requirements-nvidia.txt"] * bool(shutil.which("nvidia-smi")):
    subprocess.run([PYTHON, "-m", "pip", "install", "-r", HERE / name], check=True)
(HOME / "ready").touch()
print("Ready. The first run also downloads the speech model.")
