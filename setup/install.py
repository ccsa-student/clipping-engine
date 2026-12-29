import os
import shutil
import subprocess
import sys
import venv
from pathlib import Path

HERE = Path(__file__).parent
HOME = Path.home() / ".clipping-engine" / "venv"
PYTHON = HOME / ("Scripts/python.exe" if os.name == "nt" else "bin/python")

if not (3, 12) <= sys.version_info < (3, 15):
    raise SystemExit(f"This needs Python 3.12, 3.13 or 3.14, and this is {sys.version_info[0]}.{sys.version_info[1]}. "
                     "Install 3.14 with `winget install Python.Python.3.14` or `brew install python@3.14`, then try again.")
if not shutil.which("ffmpeg"):
    raise SystemExit("ffmpeg is missing. Install it with `winget install Gyan.FFmpeg` or `brew install ffmpeg`, then open a new window.")
venv.create(HOME, with_pip=True, clear=True)
for name in ["requirements.txt"] + ["requirements-nvidia.txt"] * bool(shutil.which("nvidia-smi")):
    try:
        subprocess.run([PYTHON, "-m", "pip", "install", "-r", HERE / name], check=True)
    except subprocess.CalledProcessError:
        raise SystemExit("The packages could not be installed. The reason is above. Check the connection and the space on the disk, then run this again.")
(HOME / "ready").touch()
print("Ready. The first run also downloads the speech model.")
