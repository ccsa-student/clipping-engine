import re
from functools import cache
from pathlib import Path

import cv2
import numpy as np
import yaml
from PIL import Image, ImageColor, ImageDraw, ImageFont

W, H = 1080, 1920
PICTURES = ".png", ".jpg", ".jpeg", ".webp"
CORNERS = "top left", "top right", "bottom left", "bottom right"
OUTLINE = {"color": "#000000", "width": 0.06}
NEAR = 300
BOX = {"x": 0.42, "top": 0.5, "bottom": 0.47, "radius": 0.2, "hug": True}
SHARED = Path(__file__).parents[2] / "_shared"


@cache
def platforms():
    files = sorted((SHARED / "platforms").glob("*.md"))
    looks = [yaml.safe_load(f.read_text("utf-8").split("---")[1]) for f in files]
    return {p["file"]: p for p in looks}


@cache
def load_font(path, size, axes):
    f = ImageFont.truetype(SHARED / path, size)
    if axes:
        wanted = dict(axes)
        f.set_variation_by_axes([wanted[a["name"].decode()] for a in f.get_variation_axes()])
    return f


def own_font(path):
    face = load_font(path, 74, ())
    try:
        axes = {a["name"].decode(): a for a in face.get_variation_axes()}
    except OSError:
        axes = {}
    chosen = {name: a["default"] for name, a in axes.items()}
    if "Weight" in axes:
        chosen["Weight"] = min(max(700, axes["Weight"]["minimum"]), axes["Weight"]["maximum"])
    return {"font": path, "axes": chosen, "word_gap": 0}


def readable_on(color):
    light = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in (c / 255 for c in ImageColor.getrgb(color))]
    return "#000000" if np.dot(light, (0.2126, 0.7152, 0.0722)) > 0.179 else "#FFFFFF"


def styled(font="", background="", title=False):
    face, looks = own_font(font) if font else {}, {}
    for name, p in platforms().items():
        caption = p["caption"] | face
        if background:
            box = (caption.get("box") or p["title"].get("box") or BOX) | {"color": background}
            caption = {k: caption[k] for k in caption if k not in ("outline", "shadow")} | {"color": readable_on(background), "box": box}
        changed = {"caption": caption, "mark": p["caption"]} | ({"title": p["title"] | face} if title else {})
        looks[name] = p | changed if face or background else p
    return looks


def font(p, kind):
    style = p | p[kind]
    return load_font(style["font"], style["size"], tuple(style.get("axes", {}).items()))


def measure(p, kind):
    f, gap = font(p, kind), p[kind]["size"] * (p | p[kind]).get("word_gap", 0)
    return lambda line: f.getlength(line) + gap * line.count(" ")


def margins(p, kind):
    style, size = p[kind], p[kind]["size"]
    box = style.get("box")
    if box:
        return [round(size * box[k]) for k in ("x", "top", "bottom")]
    edge = round(size * 0.12)
    return edge, edge, edge + round(size * 0.24)


def split(words, fits, length):
    @cache
    def cost(i, j):
        line = " ".join(words[i:j])
        dangling = j < len(words) and len(words[j - 1]) < 4 and words[j - 1].isalpha()
        return (length(line) * (1.3 if dangling else 1)) ** 2 if fits(line) else np.inf

    @cache
    def best(i, count):
        if count == 1:
            return cost(i, len(words)), (len(words),)
        rest = [(j, best(j, count - 1)) for j in range(i + 1, len(words) - count + 2)]
        return min((cost(i, j) + after, (j, *ends)) for j, (after, ends) in rest)

    for count in range(1, len(words) + 1):
        total, ends = best(0, count)
        if total < np.inf:
            return [" ".join(words[a:b]) for a, b in zip((0, *ends), ends)]
    return words


def beside(p):
    return p | {"safe": p["safe"] | {"right": max(p["safe"]["right"], p["buttons"]["right"])}}


def room(p, kind):
    return W - 2 * max(p["safe"]["left"], p["safe"]["right"]) - 2 * margins(p, kind)[0]


def wrap(p, kind, text):
    length, most = measure(p, kind), room(p, kind)
    return split(text.split(), lambda line: length(line) <= most, length)


def sized(p, kind, text, lines=3):
    most = min(1, room(p, kind) / max(map(measure(p, kind), text.split()), default=1))
    for size in (1, 0.9, 0.8, 0.7):
        smaller = p | {kind: p[kind] | {"size": int(min(size, most) * p[kind]["size"])}}
        if len(wrap(smaller, kind, text)) <= lines:
            break
    return smaller


def soften(mask, radius):
    blurred = cv2.GaussianBlur(mask.astype(np.float32) / 255, (0, 0), radius * 0.54)
    return np.clip((blurred - 0.5) * radius + 0.5, 0, 1)


def over(canvas, color, alpha):
    paint = np.array([*ImageColor.getrgb(color)[::-1], 255], np.float32) / 255
    return canvas * (1 - alpha[..., None]) + paint * alpha[..., None]


def draw(p, kind, text):
    p = sized(p, kind, text)
    style, f, lines = p[kind], font(p, kind), wrap(p, kind, text)
    size, (px, top, bottom) = style["size"], margins(p, kind)
    cap, edge = -f.getbbox("H", anchor="ls")[1], round(size * style.get("outline", {"width": 0})["width"])
    top = max(top, edge + 2 - f.getbbox(lines[0], anchor="ls")[1] - cap)
    bottom = max(bottom, edge + 2 + f.getbbox(lines[-1], anchor="ls")[3])
    pitch = round(size * p["line"])
    length = measure(p, kind)
    widths = [length(l) for l in lines]
    w = round(max(widths)) + 2 * px
    h = top + cap + pitch * (len(lines) - 1) + bottom
    centres = [(w / 2, top + cap + i * pitch) for i in range(len(lines))]
    canvas = np.zeros((h, w, 4), np.float32)

    def mask(stroke=0):
        im = Image.new("L", (w, h))
        d = ImageDraw.Draw(im)
        for (x, y), line, lw in zip(centres, lines, widths):
            at = x - lw / 2
            for word in line.split():
                d.text((at, y), word, 255, font=f, anchor="ls", stroke_width=stroke)
                at += length(f"{word} ")
        return np.asarray(im, np.float32) / 255

    if box := style.get("box"):
        pad = size
        plate = np.zeros((h + 2 * pad, w + 2 * pad), np.uint8)
        for (x, y), lw in zip(centres, widths):
            half = (lw if box.get("hug") else max(widths)) / 2 + px
            plate[pad + y - cap - top:pad + y + bottom, round(pad + x - half):round(pad + x + half)] = 255
        canvas = over(canvas, box["color"], soften(plate, size * box["radius"])[pad:-pad, pad:-pad])
    if shadow := style.get("shadow"):
        cast = cv2.GaussianBlur(mask(), (0, 0), size * shadow["blur"])
        cast = np.roll(cast, round(size * shadow["y"]), 0) * shadow["alpha"]
        canvas = over(canvas, shadow["color"], cast)
    if outline := style.get("outline"):
        canvas = over(canvas, outline["color"], mask(round(size * outline["width"])))
    return over(canvas, style["color"], mask())


def floor(p, y):
    usual = H - p["safe"]["bottom"]
    return usual if y <= usual else H - p["safe"]["bottom_without_ads"]


def is_picture(name):
    return Path(name).suffix.lower() in PICTURES


def logo(path):
    image = np.asarray(Image.open(path).convert("RGBA"), np.float32)[..., [2, 1, 0, 3]] / 255
    size = min(260 / image.shape[1], 130 / image.shape[0])
    image[..., :3] *= image[..., 3:]
    return cv2.resize(image, None, fx=size, fy=size, interpolation=cv2.INTER_AREA)


def corner(typed):
    words = re.findall(r"\w+", typed.lower())
    return next((c for c in CORNERS if sorted(c.split()) == sorted(words)), None)


def mark(p, text, corner):
    p = beside(p) if "bottom" in corner else p
    sprite = logo(text) if is_picture(text) else draw(p | {"mark": {"outline": OUTLINE} | p.get("mark", p["caption"]) | {"size": 52}}, "mark", text)
    (h, w), safe = sprite.shape[:2], p["safe"]
    left = safe["left"] if "left" in corner else W - safe["right"] - w
    top = safe["top"] if "top" in corner else H - safe["bottom"] - h
    return sprite, (left, top, left + w, top + h)


def place(p, kind, text, y):
    if kind == "mark":
        return mark(p, text, y)
    p = beside(p) if kind == "caption" or y > p["buttons"]["from"] - NEAR else p
    sprite = draw(p, kind, text)
    h, w = sprite.shape[:2]
    left = (W - w) // 2
    top = round(min(max(y - h / 2, p["safe"]["top"]), floor(p, y) - h))
    return sprite, (left, top, left + w, top + h)


def blend(frame, sprite, corner):
    x, y = corner
    h, w = sprite.shape[:2]
    area = frame[y:y + h, x:x + w]
    area[:] = np.rint(area * (1 - sprite[..., 3:]) + sprite[..., :3] * 255)
