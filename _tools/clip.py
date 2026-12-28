import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import webbrowser
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

ROOT = Path(__file__).parents[1]
HOME = Path.home() / ".clipping-engine"
if __name__ == "__main__" and Path(sys.prefix) != HOME / "venv":
    own = HOME / "venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    raise SystemExit(subprocess.run([own, *sys.argv]).returncode if own.exists() else "Run setup/install.py first.")

import cv2
import numpy as np
import yaml

from clipper import cover, cut, frame, look, media, pick, post, proof, render, watch

RUNS = ROOT / "runs"
PARTS = HOME / "parts"
VIDEO = {".mp4", ".mov", ".mkv", ".webm", ".m4v", ".avi", ".ts", ".flv"}
STAGES = ["watch", "pick", "frame", "render", "post"]
PICKS_NOTE = """# The order here is the order in the video. Change it, delete a pick, or move one up from runners_up.
# start, end: seconds into the clip. Move them and the captions follow. A moment of your own needs only: - {clip: name.mp4, start: 12.5, end: 20}
# says: what the captions show, so correct misheard words here. says_for: the times it was written for, leave them. title: words on screen for the first 3.5 seconds, blank for none.
# layout: auto, or one of the names in _shared/framing.md.
"""
FRAMES_NOTE = """# crops: left, top, width and height in the clip's own pixels, one line per panel from top to bottom.
# moves: when the crop slides, and to which left edge. title and text: how far down the words sit, out of 1920.
# Changing a pick's clip, start, end or layout in picks.yaml frames that pick again and drops the edits made to it here.
"""
POSTS_NOTE = """# text and title start as the opening line. Rewrite them before posting.
# title: YouTube only. cover: at is the second of the video to use, title is the words on it, blank for none.
"""


def read(path):
    return yaml.safe_load(path.read_text("utf-8"))


def write(path, data, note=""):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(note + yaml.safe_dump(data, sort_keys=False, allow_unicode=True, width=10 ** 6, default_flow_style=None), "utf-8")


def settings(path, usual):
    found = yaml.safe_load(path.read_text("utf-8").split("---")[1]) if path.exists() else {}
    return usual | {k: v for k, v in found.items() if v not in (None, "")}


def brand():
    return settings(ROOT / "_shared" / "brand.md", post.BRAND)


def brief(run):
    return settings(run / "brief.md", post.BRIEF)


def start(files, shape, terms=None):
    videos = [v.resolve() for f in files for v in (sorted(f.iterdir()) if f.is_dir() else [f]) if v.suffix.lower() in VIDEO]
    twins = {v.name for v in videos if sum(o.name == v.name for o in videos) > 1}
    if twins or not videos:
        raise SystemExit(f"Two clips share the name {', '.join(twins)}. Rename one." if twins else "No video files there.")
    beside = [(f if f.is_dir() else f.parent) / "brief.md" for f in files]
    terms = terms or next((b for b in beside if b.exists()), None)
    run = RUNS / f"{date.today()}-{re.sub(r'[^a-z0-9]+', '-', files[0].stem.lower()).strip('-')}"
    while run.exists():
        run = run.with_name(re.sub(r"(-v\d+)?$", lambda m: f"-v{int((m[0] or '-v1')[2:]) + 1}", run.name, count=1))
    write(run / "run.yaml", {"shape": shape, "clips": [str(v) for v in videos]})
    if terms:
        shutil.copy(terms, run / "brief.md")
        if mark := brief(run)["watermark"]:
            shutil.copy(terms.parent / mark, run / mark)
    return run


def watched(run):
    clips = {}
    for file in map(Path, read(run / "run.yaml")["clips"]):
        note = run / "01_watch" / f"{file.name}.json"
        if not note.exists():
            print(f"  watching {file.name}")
            note.parent.mkdir(exist_ok=True)
            clip = watch.watch(file, brand()["names"])
            told = [f"{proof.clock(s[0].start)}  {' '.join(w.text for w in s)}" for s in pick.sentences(clip["words"])]
            note.with_suffix(".txt").write_text("\n".join(told) or "Nobody speaks in this clip.", "utf-8")
            note.write_text(json.dumps(clip, ensure_ascii=False), "utf-8")
        clip = json.loads(note.read_text("utf-8"))
        clips[file.name] = clip | {"words": [watch.Word(*w) for w in clip["words"]]}
    return clips


def picked(run):
    note = run / "02_pick" / "picks.yaml"
    if not note.exists():
        shape, asked = read(run / "run.yaml")["shape"], brief(run)["seconds"]
        want = pick.guide()[shape]
        seconds, span = want["seconds"], want["moment"]
        if asked and shape == "reel":
            seconds = min(seconds, asked[1])
        elif asked:
            both = [max(span[0], asked[0]), min(span[1], asked[1])]
            span = both if both[0] < both[1] else asked
        write(note, pick.moments(list(watched(run).values()), seconds, span, want["count"]), PICKS_NOTE)
    clips, usual = watched(run), {"score": 0, "why": "chosen by hand", "title": "", "layout": "auto"}
    picks = [usual | {"says_for": [p["start"], p["end"]]} | p for p in read(note)["picks"]]
    return [p | {"says": cut.fitted(p, clips[p["clip"]])} for p in picks]


def framed(run):
    note, clips, picks = run / "03_frame" / "frames.yaml", watched(run), picked(run)
    keys = [{k: p[k] for k in ("clip", "start", "end", "layout")} for p in picks]
    known = {repr(f["pick"]): f for f in read(note)} if note.exists() else {}
    fresh = [k for k in keys if repr(k) not in known]

    def one_clip(name):
        print(f"  framing {name}")
        mine = [k for k in fresh if k["clip"] == name]
        return [{"pick": k, "shots": shots} for k, shots in zip(mine, frame.frames(clips[name], mine))]
    with ThreadPoolExecutor(3) as pool:
        known |= {repr(f["pick"]): f for made in pool.map(one_clip, dict.fromkeys(k["clip"] for k in fresh)) for f in made}
    frames = [known[repr(k)] for k in keys]
    if fresh:
        write(note, frames, FRAMES_NOTE)
    return [f["shots"] for f in frames]


def outlined(clip, shot, at):
    scale, strip = min(360 / clip["width"], 204 / clip["height"]), np.zeros((204, 360, 3), np.uint8)
    picture = list(media.frames(clip, at, at + 1, 30, round(clip["width"] * scale / 2) * 2))[0].copy()
    for x, y, w, h in shot["crops"]:
        x = [x, *(to for t, to in shot["moves"] if t <= at)][-1]
        cv2.rectangle(picture, [round(v * scale) for v in (x, y, w, h)], (255, 255, 255), 2)
    strip[:picture.shape[0], :picture.shape[1]] = picture
    return strip


def storyboard(run):
    clips, looks, tiles = watched(run), look.platforms()["tiktok"], []
    for i, (p, shots) in enumerate(zip(picked(run), framed(run)), 1):
        for s, end in zip(shots, [s["at"] for s in shots[1:]] + [p["end"]]):
            clip, at = clips[p["clip"]], (s["at"] + end) / 2
            sheet = render.sheet(looks, [("title", f"{i}. {s['layout']}", s["title"])])
            tile = np.rint(render.still(clip, s, at) * (1 - sheet[..., 3:]) + sheet[..., :3] * 255).astype(np.uint8)
            tiles.append(np.vstack([cv2.resize(tile, (360, 640), interpolation=cv2.INTER_AREA), outlined(clip, s, at)]))
    tiles += [np.zeros_like(tiles[0])] * (-len(tiles) % 6)
    save(run / "03_frame" / "storyboard.jpg", np.vstack([np.hstack(tiles[i:i + 6]) for i in range(0, len(tiles), 6)]))


def save(path, picture):
    cv2.imencode(".jpg", picture, [cv2.IMWRITE_JPEG_QUALITY, 92])[1].tofile(path)


def videos(run):
    clips, picks, frames = watched(run), picked(run), framed(run)
    groups = [slice(None)] if read(run / "run.yaml")["shape"] == "reel" else [slice(i, i + 1) for i in range(len(picks))]
    for i, g in enumerate(groups, 1):
        yield ("reel" if g == slice(None) else f"clip-{i}"), picks[g], compose(run, picks[g], frames[g], clips), clips


def marks(run, own, terms):
    logo = own["mark"].endswith(".png")
    words, pictures = {}, []
    for text, corner in ((terms["disclosure"], "top left"), (own["mark"] * (not logo), own["mark_at"])):
        words[corner] = " ".join(filter(None, [words.get(corner), text]))
    for file, corner in ((logo and ROOT / "_shared" / own["mark"], own["mark_at"]), (terms["watermark"] and run / terms["watermark"], terms["watermark_at"])):
        pictures += [("mark", str(file), corner)] if file else []
    return [("mark", text, corner) for corner, text in words.items() if text] + pictures


def compose(run, picks, shots, clips):
    own, terms, looks = brand(), brief(run), look.platforms()
    fps = cut.rate(picks, clips)
    parts = cut.timeline(picks, shots, clips, fps)
    texts = {"clean": [(0, parts[-1]["at"] + parts[-1]["frames"], [])]}
    for name in terms["platforms"]:
        lines = cut.captions(picks, parts, clips, fps, looks[name], own["bleep"])
        texts[name] = cut.events(parts, lines, [p["title"] for p in picks], fps, marks(run, own, terms), own["closing"])
    return {"fps": fps, "parts": parts, "texts": texts, "subtitles": cut.captions(picks, parts, clips, fps, banned=own["bleep"]),
            "rude": {i: cut.bleep(cut.spoken(p, clips), own["bleep"])[1] for i, p in enumerate(picks)}}


def rendered(run):
    for name, _, plan, clips in videos(run):
        out, cache = run / "04_render" / name, PARTS / run.name / name
        made, now = cache / "made.txt", hashlib.sha1(repr((plan, look.platforms())).encode()).hexdigest()
        if made.exists() and made.read_text() == now and all((out / f"{t}.mp4").exists() for t in plan["texts"]):
            continue
        print(f"  rendering {name}")
        out.mkdir(parents=True, exist_ok=True)
        fps, parts = plan["fps"], plan["parts"]
        used = render.video([clips[p["clip"]] for p in parts], parts, render.mix(parts, clips, fps, plan["rude"]), plan["texts"], fps, cache, out)
        for old in set(cache.glob("*.mp4")) - set(used):
            old.unlink()
        (out / "captions.srt").write_text(post.srt(plan["subtitles"], fps), "utf-8")
        (out / "cutlist.edl").write_text(post.edl(name, parts, fps), "utf-8")
        made.write_text(now)


def posted(run):
    note, own, terms, looks = run / "05_post" / "posts.yaml", brand(), brief(run), look.platforms()
    posts, checked, shown, by_hand = {p["video"]: p for p in read(note)} if note.exists() else {}, {}, [], []
    for name, picks, plan, clips in videos(run):
        source, out = run / "04_render" / name, run / "05_post" / name
        out.mkdir(parents=True, exist_ok=True)
        clean, entry = media.probe(source / "clean.mp4"), posts.setdefault(name, post.draft(name, picks))
        if entry["cover"]["at"] is None:
            entry["cover"]["at"] = cover.sharpest(clean)
        picture = cover.still(clean, entry["cover"]["at"])
        face = frame.detect(cv2.resize(picture, (540, 960), interpolation=cv2.INTER_AREA)[None])[0] * 2
        seen = [f * 2 for f in frame.detect(np.stack(list(media.frames(clean, 0, clean["duration"], proof.SAMPLES, 540))))]
        lines, told = proof.sources([p["clip"] for p in picks], terms), []
        for each in terms["platforms"]:
            p, events = looks[each], plan["texts"][each]
            title, text = post.written(p, entry, own, terms)
            save(out / f"{each}-cover.jpg", cover.titled(p, picture, entry["cover"]["title"], face))
            told.append({"file": each, "name": p["name"], "title": title, "text": text})
            words = " ".join(t for _, _, texts in events for kind, t, _ in texts if kind != "mark")
            lines += proof.technical(source / f"{each}.mp4", p, terms) + proof.covering(p, events, seen, plan["fps"]) + post.wording(p, title, text, terms)
            lines += [(not (lost := proof.missing(p, words)), f"{p['name']} font has every letter" + (f" except {lost}" if lost else ""))]
            by_hand += proof.low(p, events, plan["fps"])
        (out / "post.md").write_text("\n".join(f"# {t['name']}\n\n" + f"Title: {t['title']}\n\n" * bool(t["title"]) + f"{t['text']}\n" for t in told), "utf-8")
        by_hand += proof.soft(plan["parts"])
        checked[name] = lines
        shown.append({"name": name, "seconds": round(clean["duration"], 1), "posts": told, "picks": picks, "checks": lines})
    write(note, list(posts.values()), POSTS_NOTE)
    by_hand = list(dict.fromkeys([*by_hand, *terms["by_hand"]]))
    (run / "05_post" / "check.md").write_text(post.report(checked, by_hand), "utf-8")
    page = {"run": run.name, "handle": own["handle"] or "yourname", "campaign": terms["campaign"], "payout": post.payout(terms), "videos": shown, "by_hand": by_hand}
    template = (ROOT / "_templates" / "review.html").read_text("utf-8")
    (run / "05_post" / "review.html").write_text(template.replace("__RUN__", json.dumps(page, ensure_ascii=False).replace("</", "<\\/")), "utf-8")
    print(" ", post.report(checked, []).splitlines()[0])


def main():
    ask = argparse.ArgumentParser(description="Clips in, vertical videos out.")
    ask.add_argument("what", nargs="+", type=Path, help="video files, a folder of them, or an existing run in runs/")
    ask.add_argument("--shape", choices=["reel", "clips"], default="reel", help="one video of the best moments, or one video per moment")
    ask.add_argument("--brief", type=Path, help="a filled-in copy of _templates/brief.md. One lying next to the clips is found by itself")
    ask.add_argument("--until", choices=STAGES, default="post", help="stop after this stage")
    ask.add_argument("--open", action="store_true", help="open the review page at the end")
    told = ask.parse_args()
    run = told.what[0].resolve() if (told.what[0] / "run.yaml").exists() else start(told.what, told.shape, told.brief)
    print(run.relative_to(ROOT) if run.is_relative_to(ROOT) else run)
    if (run / "brief.md").exists():
        print("  held to brief.md")
    for name, stage in zip(STAGES, [watched, picked, lambda r: (framed(r), storyboard(r)), rendered, posted]):
        print(name)
        stage(run)
        if name == told.until:
            break
    if told.open and told.until == "post":
        webbrowser.open((run / "05_post" / "review.html").as_uri())


if __name__ == "__main__":
    main()
