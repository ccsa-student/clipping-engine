from . import cut, look, media
from .frame import DISC
from .look import H, W
from .render import TARGET, layered

SAMPLES = 2
SOFT = 3.5
FEATURES = 0.25, 0.85


def clock(seconds):
    return f"{int(seconds) // 60}:{int(seconds) % 60:02}"


def measured(path):
    clip = media.probe(path)
    return [clip["width"], clip["height"], clip["duration"], *media.loudness(media.sound(clip, 0, clip["duration"])), *media.lengths(path)]


def technical(name, p, brief, found):
    wide, tall, lasts, loud, peak, picture, sound = found
    least, most = brief["seconds"] or (1, p["limits"]["seconds"])
    most = min(most, p["limits"]["seconds"])
    return [((wide, tall) == (W, H), f"{name} is {wide}x{tall}"),
            (abs(picture - sound) < 0.1, f"{name} has {picture:.1f} s of picture and {sound:.1f} s of sound"),
            (least <= lasts <= most, f"{name} is {lasts:.1f} s, at least {least:g} and at most {most:g}"),
            (loud < -60 or abs(loud - TARGET) <= 1, f"{name} plays at {loud} LUFS, {TARGET} wanted"),
            (peak <= -0.9, f"{name} peaks at {peak} dBTP, under -1 wanted")]


def hides(box, face):
    x, y, w, h = face
    features = x, y + FEATURES[0] * h, x + w, y + FEATURES[1] * h
    return all(min(box[i + 2], features[i + 2]) - max(box[i], features[i]) > 0.4 * min(box[i + 2] - box[i], features[i + 2] - features[i]) for i in (0, 1))


def covering(p, events, seen, fps):
    hits = []
    for i, faces in enumerate(seen):
        texts = next((t for start, end, t in events if start <= i / SAMPLES * fps < end), [])
        boxes = [box for kind, _, box in layered(p, texts) if kind != "mark"]
        close = [f for f in faces if f[3] > 0.45 * faces[:, 3].max()]
        hits.append(any(hides(box, face) for face in close for box in boxes))
    held = [i for i in range(len(hits)) if hits[i:i + 3] == [True] * 3]
    if held:
        return [(False, f"{p['name']} text covers a face at {clock(held[0] / SAMPLES)}")]
    return [(True, f"{p['name']} text keeps clear of faces")]


def missing(p, text, kind="caption"):
    font = look.font(p, kind)
    blank = bytes(font.getmask("\U0010ffff"))
    return "".join(sorted(c for c in set(text) if not c.isspace() and bytes(font.getmask(c)) == blank))


def low(p, events, fps):
    usual = H - p["safe"]["bottom"]
    at = next((start for start, _, texts in events for kind, _, y in texts if kind != "mark" and y > usual), None)
    return [] if at is None else [f"{p['name']} text sits too low for a paid ad at {clock(at / fps)}. For an ordinary post it is fine."]


def soft(parts):
    worst = {}
    for part in parts:
        for i, crop in enumerate(part["crops"]):
            wide = DISC[2] if i and part.get("layout") == "cam_float" else W
            worst[part["clip"]] = max(worst.get(part["clip"], 0), wide / crop[2])
    return [f"{name} is enlarged {by:.1f} times, so it looks soft. Use a larger original if there is one." for name, by in worst.items() if by > SOFT]


def unsaid(name, picks, clips):
    return [f"{name}: somebody talks in {p['clip']} at {clock(p['start'])}, and there are no captions." for p in picks
            if cut.heard(clips[p["clip"]], *cut.span(p)) and not p["says"].strip()]


def bleeped(name, rude, parts, fps):
    heard = [cut.clock(parts, i, fps)(start) / fps for i, spans in rude.items() for start, end in spans
             if any(p["pick"] == i and start < p["from"] + p["frames"] / fps and end > p["from"] for p in parts)]
    return [f"{name}: listen to the bleep at {clock(at)}. The end of the word may still be heard." for at in heard]


def sources(names, brief):
    wrong = [n for n in dict.fromkeys(names) if not any(s.lower() in n.lower() for s in brief["sources"])]
    return [(not wrong, f"the brief does not allow {', '.join(wrong)}" if wrong else "every clip is from a source the brief allows")] if brief["sources"] else []
