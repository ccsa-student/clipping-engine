import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import traceback
import webbrowser
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

ROOT = Path(__file__).parents[1]
HOME = Path.home() / ".clipping-engine"
if __name__ == "__main__" and Path(sys.prefix) != HOME / "venv":
    own = HOME / "venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    ready = own.exists() and (HOME / "venv" / "ready").exists()
    raise SystemExit(subprocess.run([own, *sys.argv]).returncode if ready else "Run setup/install.py first.")

import cv2
import numpy as np

from clipper import cover, cut, frame, look, media, pick, post, proof, render, signals, watch
from clipper.notes import read, seconds, settings, write
from clipper.progress import counted

RUNS = ROOT / "runs"
PARTS = HOME / "parts"
FONTS = HOME / "fonts"
STYLE = HOME / "style.yaml"
VIDEO = {".mp4", ".mov", ".mkv", ".webm", ".m4v", ".avi", ".ts", ".flv"}
STAGES = ["watch", "pick", "frame", "render", "post"]
APPS = {"instagram": "reels", "instagram reels": "reels", "youtube": "shorts", "youtube shorts": "shorts"}
EDITORS = {"premiere": lambda file: Path(file).absolute().as_uri(), "resolve": lambda file: Path(file).absolute().as_posix()}
LENGTHS = {"s", "sec", "secs", "second", "seconds", "from", "between", "to", "and", "up", "at", "most", "max", "maximum"}
BY_HAND = {"score": 0, "why": "chosen by hand", "title": ""}
PICKS_NOTE = """# The order here is the order in the video. Change it, delete a pick, or move one up from runners_up.
# start, end: the first and the last words said, or the time: seconds into the clip, or minutes:seconds. Move them and the captions follow.
# A moment of your own needs only: - {clip: name.mp4, start: "nobody tells you this", end: "and that was it"} or - {clip: name.mp4, start: 12.5, end: 1:20}
# says: what the captions show, so correct misheard words here. says_for: the times it was written for. Delete it if you write says anew after moving start or end.
# without: parts inside the moment to leave out, as times: [0:13.96-0:18.17] or [[13.96, 18.17]].
# title: words on screen for the first 3.5 seconds, blank for none. layout: auto, or one of the names in _shared/framing.md.
# id: what a moment and its post text go by after its start was moved, leave it.
"""
FRAMES_NOTE = """# crops: left, top, width and height in the clip's own pixels, one line per panel from top to bottom.
# moves: when the crop slides, and to which left edge. title and text: how far down the words sit, out of 1920.
# made_from: the recording these crops were made for, leave it.
# Changing a pick's clip, start, end or layout in picks.yaml frames that pick again and drops the edits made to it here. So does exporting its clip again.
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


def cornered(name, found, key):
    if not (corner := look.corner(found[key])):
        raise SystemExit(f"{name}: {key} is {found[key]}. It takes {', '.join(look.CORNERS)}")
    return found | {key: corner}


def brand():
    return cornered("brand.md", settings(ROOT / "_shared" / "brand.md", post.BRAND), "mark_at")


def amounts(typed):
    return [seconds(n) for n in re.findall(r"\d+(?::\d\d(?!\d))*(?:\.\d+)?", str(typed))]


def lasting(name, typed):
    span, words = amounts(typed), set(re.findall(r"[a-z]+|\+", str(typed).lower()))
    if typed and (words - LENGTHS or not 0 < len(span) < 3 or span != sorted(span)):
        raise SystemExit(f"{name}: seconds is {typed}. Write the shortest and the longest, such as [7, 60]")
    return [1, *span][-2:] if span else []


def terms_in(note):
    terms = cornered(note.name, settings(note, post.BRIEF), "watermark_at")
    rate, span = amounts(str(terms["per_1000_views"]).replace(",", ".")), lasting(note.name, terms["seconds"])
    paid = amounts(re.sub(r"(?<=\d),(?=\d{3}(?!\d))", "", str(terms["payout"])))
    platforms = [APPS.get(p.lower(), p.lower()) for p in terms["platforms"]]
    if unknown := [p for p in platforms if p not in look.platforms()]:
        raise SystemExit(f"{note.name}: {', '.join(unknown)} is not one of {', '.join(look.platforms())}")
    return terms | {"platforms": platforms, "seconds": span, "payout": paid, "per_1000_views": sum(rate[:1])}


def brief(run):
    return terms_in(run / "brief.md")


def understood(terms):
    def told(value):
        return ", ".join(map(told, value)) if isinstance(value, list) else value if isinstance(value, str) else f"{value:g}"
    return [f"{k}: {told(v)}" for k, v in terms.items() if v != post.BRIEF[k] and k != "by_hand"]


def style(run):
    note = run / "style.yaml"
    typed = read(note, typed=True) or {} if note.exists() else {}
    asked = {"font": "", "background": "", "titles": ""} | typed
    return asked | {"titles": str(asked["titles"]).lower() in ("true", "yes", "on")}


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
    if terms and not terms.is_file():
        raise SystemExit(f"{terms} is not there.")
    logo = terms and terms.parent / terms_in(terms)["watermark"]
    name = re.sub(r"[^a-z0-9]+", "-", files[0].stem.lower())[:40].strip("-") or "clips"
    run = RUNS / f"{date.today()}-{name}"
    while run.exists():
        run = run.with_name(re.sub(r"(-v\d+)?$", lambda m: f"-v{int((m[0] or '-v1')[2:]) + 1}", run.name, count=1))
    write(run / "run.yaml", {"shape": shape, "clips": [str(v) for v in videos]})
    if STYLE.exists():
        shutil.copy(STYLE, run / "style.yaml")
    if terms:
        shutil.copy(terms, run / "brief.md")
        if logo.is_file():
            shutil.copy(logo, run / logo.name)
    return run


def dated(run):
    note = run / "03_frame" / "frames.yaml"
    frames = read(note) if note.exists() else []
    if any("made_from" not in f for f in frames):
        heard = {f["pick"]["clip"]: run / "01_watch" / f"{f['pick']['clip']}.json" for f in frames}
        stamps = {name: json.loads(file.read_text("utf-8")).get("stamp") for name, file in heard.items() if file.exists()}
        write(note, [{"pick": f["pick"], "made_from": stamps.get(f["pick"]["clip"])} | f for f in frames], FRAMES_NOTE)


def watched(run):
    dated(run)
    clips = {}
    for file in map(Path, read(run / "run.yaml")["clips"]):
        note = run / "01_watch" / f"{file.name}.json"
        clip = json.loads(note.read_text("utf-8")) if note.exists() else {}
        if not clip and not file.exists():
            raise SystemExit(f"{file} is not there. Put its new place into {run / 'run.yaml'}")
        if not clip or file.exists() and clip.get("stamp", stamp(file)) != stamp(file):
            print(f"  watching {file.name}")
            note.parent.mkdir(exist_ok=True)
            clip = watch.watch(file, brand()["names"]) | {"stamp": stamp(file)}
            note.with_suffix(".txt").write_text("\n".join(pick.transcript(clip)), "utf-8")
            note.write_text(json.dumps(clip, ensure_ascii=False), "utf-8")
        clips[file.name] = clip | {"file": str(file), "words": [watch.Word(*w) for w in clip["words"]]}
    return clips


def edges(p, clip):
    start, end, words = seconds(p.get("start")), seconds(p.get("end")), clip["words"]
    if start < 0 and (found := cut.places(words, p.get("start"))):
        if len(found) > 1:
            told = ", ".join(proof.clock(words[first].start) for first, _ in found)
            raise SystemExit(f"picks.yaml: {p['start']} is said at {told} in {p['clip']}. Write more of it, or its time")
        start = pick.room(clip, *found[0])[0]
    if end < 0 and (found := [f for f in cut.places(words, p.get("end")) if words[f[0]].start >= start]):
        end = pick.room(clip, *found[0])[1]
    return start, min(end, clip["duration"])


def left_out(p, start, end):
    typed, spans = p.get("without") or [], []
    for part in typed if isinstance(typed, list) else [typed]:
        a, b = (*map(seconds, part if isinstance(part, list) else str(part).split("-")), -1, -1)[:2]
        if not 0 <= a < b:
            raise SystemExit(f"picks.yaml: {', '.join(map(str, part)) if isinstance(part, list) else part} is not a part of {p['clip']} to leave out. Write [[12.5, 14]] or [0:12.5-0:14]")
        spans.append([max(a, start), min(b, end)])
    joined = []
    for a, b in sorted(s for s in spans if s[0] < s[1]):
        if joined and a <= joined[-1][1]:
            joined[-1][1] = max(b, joined[-1][1])
        else:
            joined.append([a, b])
    return joined


def settled(p, clips):
    if p.get("clip") not in clips:
        raise SystemExit(f"picks.yaml: {p.get('clip')} is not one of this run's clips")
    (start, end), layout = edges(p, clips[p["clip"]]), p.get("layout") or "auto"
    if not 0 <= start < end:
        raise SystemExit(f"picks.yaml: {p['clip']} from {p.get('start')} to {p.get('end')} is not a moment in it")
    if layout not in frame.LAYOUTS:
        raise SystemExit(f"picks.yaml: {layout} is not one of {', '.join(frame.LAYOUTS)}")
    p = BY_HAND | p | {"start": start, "end": end, "without": left_out(p, start, end), "layout": layout}
    if not pick.pieces(clips[p["clip"]], *cut.span(p)):
        raise SystemExit(f"picks.yaml: {p['clip']} from {proof.clock(start)} leaves nothing, all of it is under without")
    p = {"says_for": cut.times(p)} | p
    return p | {"says": cut.fitted(p, clips[p["clip"]])}


def wanted(run):
    shape, asked = read(run / "run.yaml")["shape"], brief(run)["seconds"]
    want = pick.guide()[shape]
    length, span = want["seconds"], want["moment"]
    if asked and shape == "reel":
        length = min(length, asked[1])
        span = [min(s, length) for s in span]
    elif asked:
        both = [max(span[0], asked[0]), min(span[1], asked[1])]
        span = both if both[0] < both[1] else asked
    return length, span, want["count"]


def picked(run):
    note, clips = run / "02_pick" / "picks.yaml", watched(run)
    if not note.exists():
        marked = [clip | {"signals": signals.beside(clip["file"], clip["duration"])} for clip in clips.values()]
        write(note, pick.moments(marked, *wanted(run)), PICKS_NOTE)
    picks = [settled(p, clips) for p in read(note, typed=True)["picks"] or []]
    if not picks:
        raise SystemExit("picks.yaml has no moments. Add one, or delete the file to have them chosen again.")
    return picks


def chosen(run):
    clips, picks, asked, whole = watched(run), picked(run), brief(run)["seconds"], 0
    _, (short, long), _ = wanted(run)
    for i, p in enumerate(picks, 1):
        lasts = sum(b - a for a, b in pick.pieces(clips[p["clip"]], *cut.span(p)))
        whole += lasts
        usual = "" if short - 0.5 < lasts < long + 0.5 else f", {short:g} to {long:g} is usual"
        print("  ".join(filter(None, [f"  {i}. {lasts:.1f} s{usual}", f"{p['clip']} {proof.clock(p['start'])}", p["title"] and f"[{p['title']}]", p["says"]])))
    all_of_it = f"{whole:.1f} s in all" if read(run / "run.yaml")["shape"] == "reel" else "each is a video of its own"
    print(f"  {all_of_it}" + (f", the brief asks for {asked[0]:g} to {asked[1]:g}" if asked else ""))


def framed(run):
    note, clips, picks = run / "03_frame" / "frames.yaml", watched(run), picked(run)
    keys = [{k: p[k] for k in ("clip", "start", "end", "layout")} for p in picks]
    made_from = {name: clip.get("stamp") for name, clip in clips.items()}
    kept = read(note) if note.exists() else []
    known = {repr(f["pick"]): f for f in kept if f["pick"]["clip"] in clips and f["made_from"] == made_from[f["pick"]["clip"]]}
    fresh = [k for k in keys if repr(k) not in known]

    def one_clip(name):
        print(f"  framing {name}")
        mine = [k for k in fresh if k["clip"] == name]
        return [{"pick": k, "made_from": made_from[name], "shots": shots} for k, shots in zip(mine, frame.frames(clips[name], mine))]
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


def compose(run, picks, shots, clips, asked=None):
    asked = asked or style(run)
    own, terms, styles, font = brand(), brief(run), looks(asked), asked["font"]
    fps, always = cut.rate(picks, clips), marks(run, own, terms)
    parts = cut.timeline(picks, shots, clips, fps)
    texts = {"clean": [(0, parts[-1]["at"] + parts[-1]["frames"], [])]}
    for name in terms["platforms"]:
        lines = cut.captions(picks, parts, clips, fps, styles[name], own["bleep"])
        texts[name] = cut.events(parts, lines, [p["title"] for p in picks], fps, always, own["closing"])
    return {"fps": fps, "parts": parts, "texts": texts, "subtitles": cut.captions(picks, parts, clips, fps, banned=own["bleep"]),
            "rude": {i: cut.rude(p, clips, own["bleep"]) for i, p in enumerate(picks)},
            "made_from": [clips[p["clip"]].get("stamp") for p in picks] + [media.to_sdr() for p in picks if clips[p["clip"]]["hdr"]],
            "drawn_with": [stamp(Path(t)) for _, t, _ in always if look.is_picture(t)] + [stamp(FONTS / f) for f in [font] if f]}


def only(folder, names):
    for old in folder.glob("clip-*"):
        if old.name not in names:
            shutil.rmtree(old)


def listed(out, name, parts, fps, clips):
    clips = {n: clips[n] | {"timecode": media.timecode(clips[n]["file"])} for n in {p["clip"] for p in parts}}
    (out / "cutlist.edl").write_text(post.edl(name, parts, fps, clips), "utf-8")
    for editor, link in EDITORS.items():
        (out / f"{editor}.otio").write_text(post.otio(name, parts, fps, clips, link), "utf-8")


def noted(note):
    try:
        return json.loads(note.read_text("utf-8"))
    except (OSError, ValueError):
        return {}


def key(plan, styles, app):
    drawn = [plan["drawn_with"], styles[app]] if app in styles else []
    return hashlib.sha1(repr([*(plan[k] for k in ("fps", "parts", "rude", "made_from")), plan["texts"][app], *drawn]).encode()).hexdigest()


def moved(out, note, wanted):
    made = {file: known for file, known in noted(note).items() if (out / file).exists()}
    right, lies = {file: known for file, known in made.items() if wanted.get(file) == known}, {known: file for file, known in made.items()}
    aside = {file: note.with_name(f"aside-{i}.mp4") for i, file in enumerate(file for file, known in wanted.items() if file not in right and known in lies)}
    for file, copy in aside.items():
        shutil.copyfile(out / lies[wanted[file]], copy)
    note.write_text(json.dumps(right), "utf-8")
    for file, copy in aside.items():
        (out / file).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(copy, out / file)
        right[file] = wanted[file]
    for file in made.keys() - wanted.keys():
        (out / file).unlink()
    return right


def rendered(run):
    out, cache, styles, found = run / "04_render", PARTS / run.name, looks(style(run)), list(videos(run))
    wanted = {f"{name}/{app}.mp4": key(plan, styles, app) for name, _, plan, _ in found for app in plan["texts"]}
    cache.mkdir(parents=True, exist_ok=True)
    note = cache / "made.json"
    made, needed, turn = moved(out, note, wanted), {note.name, "checked.json"}, 0
    left = [{app: events for app, events in plan["texts"].items() if f"{name}/{app}.mp4" not in made} for name, _, plan, _ in found]
    for (name, picks, plan, clips), texts in zip(found, left):
        fps, parts, cuts = plan["fps"], plan["parts"], [clips[p["clip"]] for p in plan["parts"]]
        gone = next((c["file"] for c in cuts if not Path(c["file"]).exists()), None)
        if texts and gone:
            raise SystemExit(f"{gone} is not there. Put its new place into {run / 'run.yaml'}")
        (out / name).mkdir(parents=True, exist_ok=True)
        if texts:
            turn += 1
            doing = f"rendering {name}, {turn} of {sum(map(bool, left))}"
            print(f"  {doing}")
            render.video(cuts, parts, render.mix(parts, clips, fps, plan["rude"]), texts, fps, cache, out / name, styles, counted(doing))
            made |= {f"{name}/{app}.mp4": wanted[f"{name}/{app}.mp4"] for app in texts}
        note.write_text(json.dumps(made), "utf-8")
        (out / name / "captions.srt").write_text(post.srt(plan["subtitles"], fps), "utf-8")
        if not gone:
            listed(out / name, name, parts, fps, clips)
        needed |= render.needs(cuts, parts, plan["texts"], fps, styles)
    for folder in (out, run / "05_post"):
        only(folder, [name for name, *_ in found])
    for old in cache.iterdir():
        if old.is_dir():
            shutil.rmtree(old)
        elif old.name not in needed:
            old.unlink()


def moment(name, picks):
    return "all" if name == "reel" else f"{picks[0]['clip']} {float(picks[0].get('id', picks[0]['says_for'][0]))}"


def entries(note, videos):
    kept, found = {p.get("moment"): p for p in read(note, typed=True) or []} if note.exists() else {}, []
    for name, picks in videos:
        shown = moment(name, picks)
        entry = {k: v for k, v in kept.pop(shown, {}).items() if v is not None}
        found.append(post.BLANK | entry | {"video": name, "moment": shown})
    return found + [p | {"video": "not used"} for p in kept.values() if p.get("text") or p.get("title")]


def remembered(note):
    known, used = noted(note), {}

    def once(video, what, work):
        if not video:
            return work()
        used.setdefault(video, {})[what] = known[video][what] if what in known.get(video, {}) else work()
        return used[video][what]
    return once, used


def faces(video):
    return [(f * 2).tolist() for f in frame.detect(np.stack(list(media.frames(video, 0, video["duration"], proof.SAMPLES, 540))))]


def posted(run):
    note, own, terms, styles, made = run / "05_post" / "posts.yaml", brand(), brief(run), looks(style(run)), list(videos(run))
    videos_made, checks = noted(PARTS / run.name / "made.json"), PARTS / run.name / "checked.json"
    once, used = remembered(checks)
    posts, checked, shown, by_hand = entries(note, [(name, picks) for name, picks, *_ in made]), {}, [], []
    for (name, picks, plan, clips), entry in zip(made, posts):
        source, out = run / "04_render" / name, run / "05_post" / name
        filled = post.filled(entry, [p | {"says": cut.starred(p["says"], own["bleep"])} for p in picks])
        out.mkdir(parents=True, exist_ok=True)
        clean, wanted = media.probe(source / "clean.mp4"), post.BLANK["cover"] | (entry["cover"] or {})
        known = {app: videos_made.get(f"{name}/{app}.mp4") for app in plan["texts"]}
        at = once(known["clean"], "sharpest", lambda: cover.sharpest(clean)) if wanted["at"] is None else min(max(seconds(wanted["at"]), 0), clean["duration"] - 0.1)
        picture, on_cover = cover.still(clean, at), "" if wanted["title"] == "-" else wanted["title"] or picks[0]["title"]
        face = frame.detect(cv2.resize(picture, (540, 960), interpolation=cv2.INTER_AREA)[None])[0] * 2
        seen = [np.array(f, np.float32).reshape(-1, 4) for f in once(known["clean"], "faces", lambda: faces(clean))]
        lines, told = proof.sources([p["clip"] for p in picks], terms), []
        for each in terms["platforms"]:
            p, events = styles[each], plan["texts"][each]
            title, text = post.written(p, filled, own, terms)
            save(out / f"{each}-cover.jpg", cover.titled(p, picture, on_cover, face))
            told.append({"file": each, "name": p["name"], "title": title, "text": text})
            words = " ".join([on_cover, *(t for _, _, texts in events for kind, t, _ in texts if kind != "mark")])
            lines += proof.technical(f"{each}.mp4", p, terms, once(known[each], "measured", lambda: proof.measured(source / f"{each}.mp4")))
            lines += once(known[each], "covers", lambda: proof.covering(p, events, seen, plan["fps"])) + post.wording(p, title, text, terms, words)
            on_top = " ".join([on_cover, *(t for _, _, texts in events for kind, t, _ in texts if kind == "title")])
            spoken = " ".join(t for _, _, texts in events for kind, t, _ in texts if kind == "caption")
            lost = "".join(sorted({*proof.missing(p, spoken), *proof.missing(p, on_top, "title")}))
            lines += [(not lost, f"{p['name']} font has every letter" + (f" except {lost}" if lost else ""))]
            by_hand += proof.low(p, events, plan["fps"])
        (out / "post.md").write_text("\n".join(f"# {t['name']}\n\n" + f"Title: {t['title']}\n\n" * bool(t["title"]) + f"{t['text']}\n" for t in told), "utf-8")
        by_hand += proof.soft(plan["parts"]) + proof.unsaid(name, picks, clips) + proof.bleeped(name, plan["rude"], plan["parts"], plan["fps"])
        checked[name] = lines
        shown.append({"name": name, "seconds": round(clean["duration"], 1), "posts": told, "picks": picks, "checks": lines})
    write(note, posts, POSTS_NOTE)
    if used:
        checks.write_text(json.dumps(used), "utf-8")
    by_hand = list(dict.fromkeys([*by_hand, *terms["by_hand"]]))
    (run / "05_post" / "check.md").write_text(post.report(checked, by_hand), "utf-8")
    page = {"run": run.name, "handle": own["handle"] or "yourname", "campaign": terms["campaign"], "payout": post.payout(terms), "videos": shown, "by_hand": by_hand}
    template = (ROOT / "_templates" / "review.html").read_text("utf-8").replace("__FACES__", (ROOT / "studio" / "faces.js").read_text("utf-8").replace("export ", "").strip())
    (run / "05_post" / "review.html").write_text(template.replace("__RUN__", json.dumps(page, ensure_ascii=False).replace("</", "<\\/")), "utf-8")
    told = post.report(checked, []).splitlines()[0]
    print(" ", told)
    return told == "pass"


def stopped(run, name, reason):
    said = (str(reason).strip().splitlines() or ["no reason given"])[-1].rstrip(".")
    told = f"It stopped at {name}. {type(reason).__name__}: {said}."
    try:
        if run:
            (run / "error.txt").write_text(traceback.format_exc(), "utf-8")
            told += f" The details are in {run / 'error.txt'}"
    except OSError:
        pass
    raise SystemExit(told)


def main():
    sys.stdout.reconfigure(errors="replace", line_buffering=True)
    ask = argparse.ArgumentParser(description="Clips in, vertical videos out.")
    ask.add_argument("what", nargs="+", type=Path, help="video files, a folder of them, or an existing run in runs/")
    ask.add_argument("--shape", choices=["reel", "clips"], default="reel", help="one video of the best moments, or one video per moment")
    ask.add_argument("--brief", type=Path, help="a filled-in copy of _templates/brief.md. One lying next to the clips is found by itself")
    ask.add_argument("--until", choices=STAGES, default="post", help="stop after this stage")
    ask.add_argument("--open", action="store_true", help="open the review page at the end")
    told = ask.parse_args()
    if not (shutil.which("ffmpeg") and shutil.which("ffprobe")):
        raise SystemExit("ffmpeg is missing. Install it with `winget install Gyan.FFmpeg` or `brew install ffmpeg`, then open a new window.")
    run, name = None, "the start"
    try:
        run = told.what[0].resolve() if (told.what[0] / "run.yaml").exists() else start(told.what, told.shape, told.brief)
        (run / "error.txt").unlink(missing_ok=True)
        print(run.relative_to(ROOT) if run.is_relative_to(ROOT) else run)
        if (run / "brief.md").exists():
            print("\n    ".join(["  held to brief.md", *understood(brief(run))]))
        marks(run, brand(), brief(run))
        for name, stage in zip(STAGES, [watched, chosen, storyboard, rendered, posted]):
            print(name)
            done = stage(run)
            if name == told.until:
                break
    except Exception as reason:
        stopped(run, name, reason)
    if told.until == "post":
        if told.open:
            webbrowser.open((run / "05_post" / "review.html").as_uri())
        if not done:
            raise SystemExit(1)


if __name__ == "__main__":
    main()
