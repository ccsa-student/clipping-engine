import shutil
import time
from contextlib import suppress
from pathlib import Path

import clip

TRIES, RESTED = 6, 3600
ASIDE = ".deleted-"


def size(folder):
    return sum(f.lstat().st_size for f in folder.rglob("*") if f.is_file()) if folder.exists() else 0


def folders(home):
    return [f for f in home.iterdir() if f.is_dir() and not f.name.startswith(ASIDE)] if home.exists() else []


def runs(home):
    return [f for f in folders(home) if (f / "run.yaml").exists()]


def needs(run, batch):
    return batch.name in (run / "run.yaml").read_text("utf-8", errors="replace")


def copies(run, home, uploads):
    try:
        used = {Path(c).parent.resolve() for c in clip.read(run / "run.yaml")["clips"]}
    except (Exception, SystemExit):
        return []
    return [b for b in folders(uploads) if b.resolve() in used and not any(needs(r, b) for r in runs(home) if r.name != run.name)]


def spare(home, uploads):
    every, rested = runs(home), time.time() - RESTED
    return [b for b in folders(uploads) if not any(needs(r, b) for r in every) and max(f.stat().st_mtime for f in (b, *b.rglob("*"))) < rested]


def told(home, uploads):
    return {"free": shutil.disk_usage(clip.HOME if clip.HOME.exists() else Path.home()).free, "working": size(clip.PARTS),
            "runs": [{"name": r.name, "videos": size(r), "working": size(clip.PARTS / r.name), "copies": sum(map(size, copies(r, home, uploads)))} for r in runs(home)],
            "spare": [{"name": b.name, "files": sorted(f.name for f in b.iterdir()), "size": size(b), "at": b.stat().st_mtime} for b in spare(home, uploads)]}


def remove(folder):
    if folder.exists():
        aside = folder.with_name(f"{ASIDE}{time.time_ns()}")
        for left in reversed(range(TRIES)):
            try:
                folder.rename(aside)
                break
            except OSError:
                if not left:
                    raise
                time.sleep(0.2)
    for old in folder.parent.glob(f"{ASIDE}*"):
        shutil.rmtree(old, ignore_errors=True)


def delete(run, home, uploads):
    own = copies(run, home, uploads)
    remove(run)
    for folder in (clip.PARTS / run.name, *own):
        with suppress(OSError):
            remove(folder)


def tidy(home):
    for folder in folders(clip.PARTS):
        if not (home / folder.name / "run.yaml").exists():
            shutil.rmtree(folder, ignore_errors=True)
            continue
        for old in folder.iterdir():
            if old.is_dir():
                shutil.rmtree(old, ignore_errors=True)
            elif old.suffix != ".json":
                with suppress(OSError):
                    old.unlink()
