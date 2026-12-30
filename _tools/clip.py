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

from clipper import cover, cut, frame, look, media, pick, post, proof, render, watch
from clipper.notes import read, settings, write

RUNS = ROOT / "runs"
PARTS = HOME / "parts"
FONTS = HOME / "fonts"
STYLE = HOME / "style.yaml"
VIDEO = {".mp4", ".mov", ".mkv", ".webm", ".m4v", ".avi", ".ts", ".flv"}
STAGES = ["watch", "pick", "frame", "render", "post"]
APPS = {"instagram": "reels", "instagram reels": "reels", "youtube": "shorts", "youtube shorts": "shorts"}
BY_HAND = {"score": 0, "why": "chosen by hand", "title": ""}
PICKS_NOTE = """# The order here is the order in the video. Change it, delete a pick, or move one up from runners_up.
# start, end: seconds into the clip, or minutes:seconds. Move them and the captions follow.
# A moment of your own needs only: - {clip: name.mp4, start: 12.5, end: 20}
# says: what the captions show, so correct misheard words here. says_for: the times it was written for, leave them.
# title: words on screen for the first 3.5 seconds, blank for none. layout: auto, or one of the names in _shared/framing.md.
"""
FRAMES_NOTE = """# crops: left, top, width and height in the clip's own pixels, one line per panel from top to bottom.
# moves: when the crop slides, and to which left edge. title and text: how far down the words sit, out of 1920.
# Changing a pick's clip, start, end or layout in picks.yaml frames that pick again and drops the edits made to it here.
"""
STYLE_NOTE = """# How captions look in this run. Blank means each app's own.
# font: the name of a .ttf or .otf file in .clipping-engine/fonts, in your user folder. background: a colour such as "#ffe14a", behind the words.
# titles: true uses the font for the words on top as well.
"""
POSTS_NOTE = """# Blank means automatic. text and title: the video's opening line, so write your own before posting. title: YouTube only.
# For several lines, write |- after text: and put the lines below it, further in.
# cover: at is the second of the video to use, blank for the sharpest of the first ten. title: the words on it, blank for the pick's own title, - for none.
"""


def stamp(file):
    return [file.stat().st_size, file.stat().st_mtime_ns]


def brand():
    return settings(ROOT / "_shared" / "brand.md", post.BRAND)


def brief(run):
    terms = settings(run / "brief.md", post.BRIEF)
    span, paid, rate = ([float(n) for n in re.findall(r"\d+(?:\.\d+)?", str(terms[k]))] for k in ("seconds", "payout", "per_1000_views"))
    platforms = [APPS.get(p.lower(), p.lower()) for p in terms["platforms"]]
    if unknown := [p for p in platforms if p not in look.platforms()]:
        raise SystemExit(f"brief.md: {', '.join(unknown)} is not one of {', '.join(look.platforms())}")
    return terms | {"platforms": platforms, "seconds": [1, *span][-2:] if span else [], "payout": paid, "per_1000_views": sum(rate[:1])}


def style(run):
    note = run / "style.yaml"
    return {"font": "", "background": "", "titles": False} | (read(note, typed=True) if note.exists() else {})


def looks(asked):
    font, behind = asked["font"] and FONTS / asked["font"], asked["background"]
    if font and not font.is_file():
        raise SystemExit(f"style.yaml: {asked['font']} is not in {FONTS}")
    if behind and not re.fullmatch(r"#[0-9a-fA-F]{6}", behind):
        raise SystemExit(f"style.yaml: {behind} is not a colour such as #ffe14a")
    try:
        return look.styled(str(font or ""), behind, asked["titles"])
    except OSError:
        raise SystemExit(f"style.yaml: {asked['font']} is not a font this can use")


def readable(video):
    try:
        return media.probe(video)
    except ValueError as reason:
        print(f"  leaving out: {reason}")


def start(files, shape, terms=None):
    videos = [v.resolve() for f in files for v in (sorted(f.iterdir()) if f.is_dir() else [f]) if v.suffix.lower() in VIDEO]
    videos = [v for v in videos if readable(v)]
    twins = {v.name for v in videos if sum(o.name == v.name for o in videos) > 1}
    if twins or not videos:
        raise SystemExit(f"Two clips share the name {', '.join(twins)}. Rename one." if twins else "No video files there.")
    beside = [(f if f.is_dir() else f.parent) / "brief.md" for f in files]
    terms = terms or next((b for b in beside if b.exists()), None)
    name = re.sub(r"[^a-z0-9]+", "-", files[0].stem.lower())[:40].strip("-") or "clips"
    run = RUNS / f"{date.today()}-{name}"
    while run.exists():
        run = run.with_name(re.sub(r"(-v\d+)?$", lambda m: f"-v{int((m[0] or '-v1')[2:]) + 1}", run.name, count=1))
    write(run / "run.yaml", {"shape": shape, "clips": [str(v) for v in videos]})
    if STYLE.exists():
        shutil.copy(STYLE, run / "style.yaml")
    if terms:
        shutil.copy(terms, run / "brief.md")
        if (logo := terms.parent / brief(run)["watermark"]).is_file():
            shutil.copy(logo, run / logo.name)
    return run


def watched(run):
    clips = {}
    for file in map(Path, read(run / "run.yaml")["clips"]):
        note = run / "01_watch" / f"{file.name}.json"
        clip = json.loads(note.read_text("utf-8")) if note.exists() else {}
        if not clip and not file.exists():
            raise SystemExit(f"{file} is not there. Put its new place into {run / 'run.yaml'}")
        if not clip or file.exists() and clip.get("stamp", stamp(file)) != stamp(file):
            print(f"  watching {file.name}")
            note.parent.mkdir(exist_ok=True)
            (run / "03_frame" / "frames.yaml").unlink(missing_ok=True)
            clip = watch.watch(file, brand()["names"]) | {"stamp": stamp(file)}
            told = [f"{proof.clock(s[0].start)}  {' '.join(w.text for w in s)}" for s in pick.sentences(clip["words"])]
            note.with_suffix(".txt").write_text("\n".join(told) or "Nobody speaks in this clip.", "utf-8")
            note.write_text(json.dumps(clip, ensure_ascii=False), "utf-8")
        clips[file.name] = clip | {"file": str(file), "words": [watch.Word(*w) for w in clip["words"]]}
    return clips


def seconds(typed):
    try:
        return sum(float(part) * 60 ** i for i, part in enumerate(reversed(str(typed).split(":"))))
    except ValueError:
        return -1


def settled(p, clips):
    if p.get("clip") not in clips:
        raise SystemExit(f"picks.yaml: {p.get('clip')} is not one of this run's clips")
    start, end, layout = seconds(p.get("start")), min(seconds(p.get("end")), clips[p["clip"]]["duration"]), p.get("layout") or "auto"
    if not 0 <= start < end:
        raise SystemExit(f"picks.yaml: {p['clip']} from {p.get('start')} to {p.get('end')} is not a moment in it")
    if layout not in frame.LAYOUTS:
        raise SystemExit(f"picks.yaml: {layout} is not one of {', '.join(frame.LAYOUTS)}")
    p = BY_HAND | {"says_for": [start, end]} | p | {"start": start, "end": end, "layout": layout}
    return p | {"says": cut.fitted(p, clips[p["clip"]])}


def picked(run):
    note, clips = run / "02_pick" / "picks.yaml", watched(run)
    if not note.exists():
        shape, asked = read(run / "run.yaml")["shape"], brief(run)["seconds"]
        want = pick.guide()[shape]
        length, span = want["seconds"], want["moment"]
        if asked and shape == "reel":
            length = min(length, asked[1])
            span = [min(s, length) for s in span]
        elif asked:
            both = [max(span[0], asked[0]), min(span[1], asked[1])]
            span = both if both[0] < both[1] else asked
        write(note, pick.moments(list(clips.values()), length, span, want["count"]), PICKS_NOTE)
    picks = [settled(p, clips) for p in read(note, typed=True)["picks"] or []]
    if not picks:
        raise SystemExit("picks.yaml has no moments. Add one, or delete the file to have them chosen again.")
    return picks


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
    picture = next(media.frames(clip, at, at + 1 / 30, 30, round(clip["width"] * scale / 2) * 2)).copy()
    for x, y, w, h in shot["crops"]:
        x = [x, *(to for t, to in shot["moves"] if t <= at)][-1]
        cv2.rectangle(picture, [round(v * scale) for v in (x, y, w, h)], (255, 255, 255), 2)
    strip[:picture.shape[0], :picture.shape[1]] = picture
    return strip


def storyboard(run):
    board, tiles = run / "03_frame" / "storyboard.jpg", []
    clips, picks, frames = watched(run), picked(run), framed(run)
    if board.exists() and all(board.stat().st_mtime_ns > (run / n).stat().st_mtime_ns for n in ("02_pick/picks.yaml", "03_frame/frames.yaml")):
        return
    for i, (p, shots) in enumerate(zip(picks, frames), 1):
        for s, end in zip(shots, [s["at"] for s in shots[1:]] + [p["end"]]):
            clip, at = clips[p["clip"]], (s["at"] + end) / 2
            sheet = render.sheet(look.platforms()["tiktok"], [("title", f"{i}. {s['layout']}", s["title"])])
            tile = np.rint(render.still(clip, s, at) * (1 - sheet[..., 3:]) + sheet[..., :3] * 255).astype(np.uint8)
            tiles.append(np.vstack([cv2.resize(tile, (360, 640), interpolation=cv2.INTER_AREA), outlined(clip, s, at)]))
    tiles += [np.zeros_like(tiles[0])] * (-len(tiles) % 6)
    save(board, np.vstack([np.hstack(tiles[i:i + 6]) for i in range(0, len(tiles), 6)]))


def save(path, picture):
    cv2.imencode(".jpg", picture, [cv2.IMWRITE_JPEG_QUALITY, 92])[1].tofile(path)


def videos(run):
    clips, picks, frames = watched(run), picked(run), framed(run)
    groups = [slice(None)] if read(run / "run.yaml")["shape"] == "reel" else [slice(i, i + 1) for i in range(len(picks))]
    for i, g in enumerate(groups, 1):
        yield ("reel" if g == slice(None) else f"clip-{i}"), picks[g], compose(run, picks[g], frames[g], clips), clips


def marks(run, own, terms):
    words, pictures = {"top left": [terms["disclosure"]]}, []
    for folder, mark, corner in ((ROOT / "_shared", own["mark"], own["mark_at"]), (run, terms["watermark"], terms["watermark_at"])):
        if not look.is_picture(mark):
            words.setdefault(corner, []).append(mark)
        elif (folder / mark).exists():
            pictures.append(("mark", str(folder / mark), corner))
        else:
            raise SystemExit(f"{mark} is not in {folder}")
    lines = {corner: " ".join(filter(None, said)) for corner, said in words.items()}
    return [("mark", text, corner) for corner, text in lines.items() if text] + pictures


def compose(run, picks, shots, clips):
    own, terms, styles, font = brand(), brief(run), looks(style(run)), style(run)["font"]
    fps, always = cut.rate(picks, clips), marks(run, own, terms)
    parts = cut.timeline(picks, shots, clips, fps)
    texts = {"clean": [(0, parts[-1]["at"] + parts[-1]["frames"], [])]}
    for name in terms["platforms"]:
        lines = cut.captions(picks, parts, clips, fps, styles[name], own["bleep"])
        texts[name] = cut.events(parts, lines, [p["title"] for p in picks], fps, always, own["closing"])
    return {"fps": fps, "parts": parts, "texts": texts, "subtitles": cut.captions(picks, parts, clips, fps, banned=own["bleep"]),
            "rude": {i: cut.rude(p, clips, own["bleep"]) for i, p in enumerate(picks)},
            "made_from": [clips[p["clip"]].get("stamp") for p in picks] + [stamp(Path(t)) for _, t, _ in always if look.is_picture(t)] + [stamp(FONTS / f) for f in [font] if f]}


def only(folder, names):
    for old in folder.glob("clip-*"):
        if old.name not in names:
            shutil.rmtree(old)


def rendered(run):
    names, styles = [], looks(style(run))
    for name, picks, plan, clips in videos(run):
        names.append(name)
        out, cache = run / "04_render" / name, PARTS / run.name / name
        made, now = cache / "made.txt", hashlib.sha1(repr((plan, styles)).encode()).hexdigest()
        if made.exists() and made.read_text() == now and all((out / f"{t}.mp4").exists() for t in plan["texts"]):
            continue
        for file in {clips[p["clip"]]["file"] for p in picks}:
            if not Path(file).exists():
                raise SystemExit(f"{file} is not there. Put its new place into {run / 'run.yaml'}")
        print(f"  rendering {name}")
        out.mkdir(parents=True, exist_ok=True)
        fps, parts = plan["fps"], plan["parts"]
        used = render.video([clips[p["clip"]] for p in parts], parts, render.mix(parts, clips, fps, plan["rude"]), plan["texts"], fps, cache, out, styles)
        for old in set(cache.glob("*.mp4")) - set(used):
            old.unlink()
        (out / "captions.srt").write_text(post.srt(plan["subtitles"], fps), "utf-8")
        (out / "cutlist.edl").write_text(post.edl(name, parts, fps, clips), "utf-8")
        made.write_text(now)
    only(run / "04_render", names)
    only(run / "05_post", names)


def entries(note, videos):
    kept, found = {p.get("moment"): p for p in read(note, typed=True) or []} if note.exists() else {}, []
    for name, picks in videos:
        moment = "all" if name == "reel" else f"{picks[0]['clip']} {picks[0]['says_for'][0]}"
        entry = {k: v for k, v in kept.pop(moment, {}).items() if v is not None}
        found.append(post.BLANK | entry | {"video": name, "moment": moment})
    return found + [p | {"video": "not used"} for p in kept.values() if p.get("text") or p.get("title")]


def posted(run):
    note, own, terms, styles, made = run / "05_post" / "posts.yaml", brand(), brief(run), looks(style(run)), list(videos(run))
    posts, checked, shown, by_hand = entries(note, [(name, picks) for name, picks, *_ in made]), {}, [], []
    for (name, picks, plan, clips), entry in zip(made, posts):
        source, out = run / "04_render" / name, run / "05_post" / name
        filled = post.filled(entry, [p | {"says": cut.starred(p["says"], own["bleep"])} for p in picks])
        out.mkdir(parents=True, exist_ok=True)
        clean, wanted = media.probe(source / "clean.mp4"), post.BLANK["cover"] | (entry["cover"] or {})
        at = cover.sharpest(clean) if wanted["at"] is None else min(max(seconds(wanted["at"]), 0), clean["duration"] - 0.1)
        picture, on_cover = cover.still(clean, at), "" if wanted["title"] == "-" else wanted["title"] or picks[0]["title"]
        face = frame.detect(cv2.resize(picture, (540, 960), interpolation=cv2.INTER_AREA)[None])[0] * 2
        seen = [f * 2 for f in frame.detect(np.stack(list(media.frames(clean, 0, clean["duration"], proof.SAMPLES, 540))))]
        lines, told = proof.sources([p["clip"] for p in picks], terms), []
        for each in terms["platforms"]:
            p, events = styles[each], plan["texts"][each]
            title, text = post.written(p, filled, own, terms)
            save(out / f"{each}-cover.jpg", cover.titled(p, picture, on_cover, face))
            told.append({"file": each, "name": p["name"], "title": title, "text": text})
            words = " ".join([on_cover, *(t for _, _, texts in events for kind, t, _ in texts if kind != "mark")])
            lines += proof.technical(source / f"{each}.mp4", p, terms) + proof.covering(p, events, seen, plan["fps"]) + post.wording(p, title, text, terms, words)
            on_top = " ".join([on_cover, *(t for _, _, texts in events for kind, t, _ in texts if kind == "title")])
            spoken = " ".join(t for _, _, texts in events for kind, t, _ in texts if kind == "caption")
            lost = "".join(sorted({*proof.missing(p, spoken), *proof.missing(p, on_top, "title")}))
            lines += [(not lost, f"{p['name']} font has every letter" + (f" except {lost}" if lost else ""))]
            by_hand += proof.low(p, events, plan["fps"])
        (out / "post.md").write_text("\n".join(f"# {t['name']}\n\n" + f"Title: {t['title']}\n\n" * bool(t["title"]) + f"{t['text']}\n" for t in told), "utf-8")
        by_hand += proof.soft(plan["parts"]) + proof.unsaid(name, picks, clips)
        checked[name] = lines
        shown.append({"name": name, "seconds": round(clean["duration"], 1), "posts": told, "picks": picks, "checks": lines})
    write(note, posts, POSTS_NOTE)
    by_hand = list(dict.fromkeys([*by_hand, *terms["by_hand"]]))
    (run / "05_post" / "check.md").write_text(post.report(checked, by_hand), "utf-8")
    page = {"run": run.name, "handle": own["handle"] or "yourname", "campaign": terms["campaign"], "payout": post.payout(terms), "videos": shown, "by_hand": by_hand}
    template = (ROOT / "_templates" / "review.html").read_text("utf-8")
    (run / "05_post" / "review.html").write_text(template.replace("__RUN__", json.dumps(page, ensure_ascii=False).replace("</", "<\\/")), "utf-8")
    print(" ", post.report(checked, []).splitlines()[0])


def main():
    sys.stdout.reconfigure(errors="replace", line_buffering=True)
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
    marks(run, brand(), brief(run))
    for name, stage in zip(STAGES, [watched, picked, storyboard, rendered, posted]):
        print(name)
        stage(run)
        if name == told.until:
            break
    if told.open and told.until == "post":
        webbrowser.open((run / "05_post" / "review.html").as_uri())


if __name__ == "__main__":
    main()
