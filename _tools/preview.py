import hashlib
import json
import threading
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np

import clip
from clipper import cut, look, pick, render
from clipper.frame import DISC, height
from clipper.look import H, W
from clipper.watch import Word

KEY = "clip", "start", "end", "layout"
KEPT = 3000
SHEETS, FRAMED, busy, drawing = {}, {}, threading.Lock(), threading.Lock()


@lru_cache(6)
def opened(note, _):
    return json.loads(note.read_text("utf-8"))


def heard(run):
    clips = {}
    for file in map(Path, clip.read(run / "run.yaml")["clips"]):
        note = run / "01_watch" / f"{file.name}.json"
        if not note.exists():
            raise SystemExit(f"{file.name} has not been heard yet")
        told = opened(note, note.stat().st_mtime_ns)
        clips[file.name] = told | {"file": str(file), "words": [Word(*w) for w in told["words"]]}
    return clips


def said(run):
    return [{"clip": name, "seconds": c["duration"], "width": c["width"], "height": c["height"], "lines": pick.told(c)} for name, c in heard(run).items()]


def settled(moment, clips):
    try:
        p = clip.settled(moment, clips)
    except SystemExit as no:
        raise SystemExit(str(no).removeprefix("picks.yaml: "))
    return p | {"says": cut.fitted(p, clips[p["clip"]], sure=True), "says_for": cut.times(p)}


def noted(run, clips):
    note = run / "03_frame" / "frames.yaml"
    return [f for f in clip.read(note) or [] if f["pick"]["clip"] in clips and f.get("made_from") == clips[f["pick"]["clip"]].get("stamp")] if note.exists() else []


def carried(shots, start, end):
    over = [after["at"] for after in shots[1:]] + [end + 1]
    kept = [s for s, until in zip(shots, over) if until > start and s["at"] < end] or shots[:1]
    return [kept[0] | {"at": start}, *kept[1:]]


def placed(shot, heard):
    crops = [[max(0, min(round(x), heard["width"] - w)), max(0, min(round(y), heard["height"] - h)), w, h] for x, y, w, h in shot["crops"]]
    return shot | {"crops": crops, "moves": [[t, max(0, min(round(x), heard["width"] - crops[0][2]))] for t, x in shot["moves"]]}


def middle(heard, start):
    wide = min(heard["width"], round(heard["height"] * W / H / 2) * 2)
    return [{"at": start, "layout": "full", "crops": [[(heard["width"] - wide) // 2, 0, wide, heard["height"]]], "moves": [], "faces": 0, "title": 380, "text": 1190}]


def shots(run, p, clips, known):
    start, end, own = p["start"], p["end"], clips[p["clip"]]
    if p.get("shots"):
        return [placed(s, own) for s in carried(p["shots"], start, end)], True
    same = [(k, s) for k, s in known if (k["clip"], k["layout"]) == (p["clip"], p["layout"])]
    if whole := next((s for k, s in same if k["start"] <= start and end <= k["end"]), None):
        return carried(whole, start, end), True
    near = max(same, key=lambda f: min(end, f[0]["end"]) - max(start, f[0]["start"]), default=None)
    if near and min(end, near[0]["end"]) > max(start, near[0]["start"]):
        return carried(near[1], start, end), False
    return middle(own, start), False


def known(run, clips):
    return [(f["pick"], f["shots"]) for f in noted(run, clips)] + [(k, s) for home, k, s in list(FRAMED.values()) if home == run]


def framed(run, moment):
    clips = heard(run)
    p = settled(moment, clips)
    key = {k: p[k] for k in KEY}
    with busy:
        if repr((run, key)) not in FRAMED:
            FRAMED[repr((run, key))] = run, key, clip.frame.frames(clips[p["clip"]], [key])[0]


def forget(run):
    for key in [key for key, (home, *_) in list(FRAMED.items()) if home == run]:
        FRAMED.pop(key, None)


def lands(shot):
    if shot["layout"] == "cam_float":
        x, y, size = DISC
        return [[0, 0, W, H], [x, y, size, size]]
    tall = [height(c) for c in shot["crops"]]
    if abs(H - sum(tall)) < 12:
        tall[-1] += H - sum(tall)
    top = (H - sum(tall)) // 2
    return [[0, top + sum(tall[:i]), W, t] for i, t in enumerate(tall)]


def sheet(p, texts):
    if not texts:
        return ""
    logos = [Path(t).stat().st_mtime_ns for kind, t, _ in texts if kind == "mark" and look.is_picture(t)]
    key = hashlib.sha1(repr((p, texts, logos)).encode()).hexdigest()
    SHEETS.pop(key, None)
    SHEETS[key] = p, texts
    for old in list(SHEETS)[:-KEPT]:
        SHEETS.pop(old, None)
    return key


def words(key):
    if key not in SHEETS:
        return None
    with drawing:
        small = cv2.resize(render.sheet(*SHEETS[key]), (W // 2, H // 2), interpolation=cv2.INTER_AREA)
    small[..., :3] /= np.maximum(small[..., 3:], 1e-6)
    return cv2.imencode(".png", np.rint(small * 255).astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 1])[1].tobytes()


def plan(run, moments, style, only=None):
    clips, styles = heard(run), clip.looks(style)
    picks, seen = [settled(m, clips) for m in moments], known(run, clips)
    found = [shots(run, p, clips, seen) for p in picks]
    whole = slice(None) if only is None else slice(only, only + 1)
    with drawing:
        made = clip.compose(run, picks[whole], [s for s, _ in found[whole]], clips, style)
    fps = made["fps"]
    parts = [{"pick": p["pick"] + (only or 0), "clip": p["clip"], "layout": p["layout"], "from": p["from"], "seconds": p["frames"] / fps, "at": p["at"] / fps,
              "crops": p["crops"], "moves": p["moves"], "to": lands(p)} for p in made["parts"]]
    long = [sum(b - a for a, b in pick.pieces(clips[p["clip"]], *cut.span(p))) for p in picks]
    return {"seconds": sum(p["seconds"] for p in parts), "parts": parts,
            "picks": [{k: p[k] for k in (*KEY, "without", "says", "says_for")} | {"seconds": round(n, 2), "framed": ok, "shots": s} for p, n, (s, ok) in zip(picks, long, found)],
            "apps": {name: [{"from": a / fps, "to": b / fps, "words": sheet(styles.get(name, styles["tiktok"]) | {"file": name}, texts)} for a, b, texts in events]
                     for name, events in made["texts"].items() if name != "clean"}}


def kept(run, moments):
    if any(not (run / "01_watch" / f"{Path(c).name}.json").exists() for c in clip.read(run / "run.yaml")["clips"]):
        return [{k: v for k, v in m.items() if k != "shots"} for m in moments]
    clips = heard(run)
    before, seen, found = noted(run, clips), known(run, clips), []
    for p in (settled(m, clips) for m in moments):
        crops, sure = shots(run, p, clips, seen)
        if sure:
            found.append({"pick": {k: p[k] for k in KEY}, "made_from": clips[p["clip"]].get("stamp"), "shots": crops})
    fresh = [repr(f["pick"]) for f in found]
    clip.write(run / "03_frame" / "frames.yaml", found + [f for f in before if repr(f["pick"]) not in fresh], clip.FRAMES_NOTE)
    return [{k: v for k, v in m.items() if k != "shots"} for m in moments]
