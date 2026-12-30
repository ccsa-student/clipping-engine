import json
import os
import shutil
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "_tools"))

import clip
import preview

HOME = Path(os.environ.get("STUDIO_HOME", "."))
TALK = "I bought a camera for three thousand. Nobody noticed the difference at all. Here is the secret about hooks. You always write the ending first."
WORDS = [[word, 1 + 0.8 * i, 1.6 + 0.8 * i, 0.9] for i, word in enumerate(TALK.split())]
TURNS_BLUE = 11
FOUND = [(0.9, 6.3, 80, "opens on a number"), (12.1, 17.4, 70, "a secret"), (18.5, 21.5, 40, "a rule")]
FULL = {"layout": "full", "crops": [[110, 0, 100, 180]], "moves": [], "faces": 1, "title": 380, "text": 1190}


def given(name, usual):
    return float((HOME / name).read_text()) if (HOME / name).exists() else usual


def heard(run, file):
    note = run / "01_watch" / f"{file.name}.json"
    if not note.exists():
        note.parent.mkdir(parents=True, exist_ok=True)
        note.write_text(json.dumps({"file": file.name, "width": 320, "height": 180, "fps": 30, "duration": 24, "sound": True, "hdr": False, "untagged": False, "language": "en",
                                    "words": WORDS, "level": [-20] * 480, "motion": [], "chapters": [], "stamp": clip.stamp(file)}), "utf-8")


def picked(run, files):
    note, clips = run / "02_pick" / "picks.yaml", preview.heard(run)
    if not note.exists():
        found = [preview.settled({"clip": files[0].name, "start": start, "end": end, "score": score, "why": why}, clips) for start, end, score, why in FOUND]
        clip.write(note, {"picks": found[:2], "runners_up": found[2:]})
    return [preview.settled(p, clips) for p in clip.read(note, typed=True)["picks"]]


def framed(run, picks):
    note = run / "03_frame" / "frames.yaml"
    known = clip.read(note) if note.exists() else []
    keys = [{k: p[k] for k in preview.KEY} for p in picks]
    clips = preview.heard(run)
    clip.write(note, known + [{"pick": k, "made_from": clips[k["clip"]]["stamp"], "shots": [FULL | {"at": k["start"]}]} for k in keys if k not in [f["pick"] for f in known]])


def rendered(run, videos):
    for name, picks in videos:
        out = run / "04_render" / name
        out.mkdir(parents=True, exist_ok=True)
        for app in ("tiktok", "shorts", "clean"):
            shutil.copyfile(HOME / ("red.mp4" if picks[0]["start"] < TURNS_BLUE else "blue.mp4"), out / f"{app}.mp4")
    parts = HOME / "parts" / run.name
    parts.mkdir(parents=True, exist_ok=True)
    (parts / "piece.mp4").write_bytes(bytes(3 << 20))
    (parts / "made.json").write_text("{}")
    for old in (run / "04_render").iterdir():
        if old.name not in dict(videos):
            shutil.rmtree(old)


def posted(run, videos):
    (run / "05_post").mkdir(exist_ok=True)
    told = []
    for name, picks in videos:
        text = f"Text for {picks[0]['says'].split('.')[0]}"
        told.append({"name": name, "seconds": 5.4, "picks": picks, "checks": [[True, "fine"]], "posts": [{"file": "tiktok", "name": "TikTok", "title": "", "text": text}, {"file": "shorts", "name": "YouTube Shorts", "title": "A title", "text": text}]})
        (run / "05_post" / name).mkdir(exist_ok=True)
        for app in ("tiktok", "shorts"):
            shutil.copyfile(HOME / "cover.jpg", run / "05_post" / name / f"{app}-cover.jpg")
    (run / "05_post" / "check.md").write_text("pass\n", "utf-8")
    (run / "05_post" / "review.html").write_text(f"const run = {json.dumps({'videos': told, 'by_hand': [], 'handle': 'me'})}\n", "utf-8")


def make(run):
    told, wait = clip.read(run / "run.yaml"), given("slow", 0.05)
    files = [Path(c) for c in told["clips"]]
    for step in clip.STAGES:
        print(step, flush=True)
        time.sleep(wait)
        if step == "watch":
            for file in files:
                heard(run, file)
        if step == "pick":
            picks = picked(run, files)
            videos = [(f"clip-{i}", [p]) for i, p in enumerate(picks, 1)] if told["shape"] == "clips" else [("reel", picks)]
        if step == "frame":
            framed(run, picks)
        if step == "render":
            rendered(run, videos)
            if (HOME / "die").exists():
                raise SystemExit("It stopped at render. OSError: no space.")
    posted(run, videos)
    print("  pass", flush=True)


def main():
    asked, home = Path(sys.argv[1]), HOME / "runs"
    if asked.parent == home:
        return make(asked)
    run = home / f"2026-01-01-{asked.name}"
    clip.write(run / "run.yaml", {"shape": sys.argv[3], "clips": [str(f) for f in sorted(asked.iterdir())]})
    print(f"runs/{run.name}", flush=True)
    make(run)


if __name__ == "__main__":
    main()
