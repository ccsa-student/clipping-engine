import re
from collections import namedtuple
from functools import cache

import cv2
import numpy as np

from . import media
from .look import H as TALL, SHARED, W as WIDE

Cam = namedtuple("Cam", "box covers face")
Fixed = namedtuple("Fixed", "drawn still")
LONG = 960
cv2.utils.logging.setLogLevel(cv2.utils.logging.LOG_LEVEL_ERROR)
FPS = 4
WALL = 0.7
READABLE = 18
FULL = WIDE / TALL
DISC = 270, 288, 540
SCREEN_SHAPES = [1080 / 1312, 1, 4 / 3, 16 / 9]
PLACES = "cam_top", "cam_under"
LAYOUTS = "auto", "full", "stack", *PLACES, "cam_float", "fit", "as_is"


def height(crop):
    return round(WIDE * crop[3] / crop[2] / 2) * 2


def clamp(value, low, high):
    return max(low, min(value, max(low, high)))


def middle(box):
    return box[0] + box[2] / 2, box[1] + box[3] / 2


def shared(a, b):
    w, h = (max(0, min(a[i] + a[i + 2], b[i] + b[i + 2]) - max(a[i], b[i])) for i in (0, 1))
    return w * h / (a[2] * a[3] + b[2] * b[3] - w * h)


def largest(area, shape, centre):
    x, y, w, h = area
    cw, ch = min(w, h * shape), min(h, w / shape)
    return [clamp(centre[0] - cw / 2, x, x + w - cw), clamp(centre[1] - ch / 2, y, y + h - ch), cw, ch]


def portrait(area, face, shape, share, zoom=1.5):
    x, y, w, h = area
    most, eyes = min(h, w / shape), face[1] + 0.45 * face[3]
    ch = clamp(face[3] / share, most / zoom, most)
    if zoom > 1:
        ch = min(ch, max((y + h - eyes) / 0.6, face[3] / 0.4))
    top = clamp(eyes - 0.4 * ch, y, y + h - ch)
    return [clamp(middle(face)[0] - ch * shape / 2, x, x + w - ch * shape), top, ch * shape, ch]


def panel(cam, face, shape, share, zoom):
    (x, y, w, h), rim = cam.box, 0.02 * cam.box[2] * (cam.box == cam.covers)
    return portrait((x + rim, y + rim, w - 2 * rim, h - 2 * rim), face, shape, share, zoom)


def with_border(cam):
    (x, y, w, h), rim = cam.covers, 0.03 * cam.covers[2]
    left, top = max(x - rim, 0), max(y - rim, 0)
    return left, top, x + w + rim - left, y + h + rim - top


def rooms(area, cam):
    x, y, w, h = area
    left, top, right, bottom = cam[0], cam[1], cam[0] + cam[2], cam[1] + cam[3]
    sides = [(right, y, x + w - right, h), (x, y, left - x, h), (x, bottom, w, y + h - bottom), (x, y, w, top - y)]
    return [r for r in sides if r[2] > 0.2 * w and r[3] > 0.2 * h]


def beside(area, cam, shape):
    crops = [largest(r, shape, middle(area)) for r in rooms(area, cam)]
    return max(crops, key=lambda c: c[3] / area[3] - abs(middle(c)[0] - middle(area)[0]) / area[2])


def over_under(area, cam, face):
    tall = clamp(WIDE * cam.box[3] / cam.box[2], 560, 680 if cam.box == cam.covers else 864)
    top = panel(cam, face, WIDE / tall, 0.45, clamp(cam.box[2] / 360, 1, 1.5))
    return [top, beside(area, with_border(cam), WIDE / (TALL - height(top)))]


def stack(area, faces):
    faces = sorted(faces, key=lambda f: f[0])
    shape = WIDE * len(faces) / TALL
    walls = [area[0]] + [(a[0] + a[2] + b[0]) / 2 for a, b in zip(faces, faces[1:])] + [area[0] + area[2]]
    crops = []
    for face, left, right in zip(faces, walls, walls[1:]):
        reach = max(right - left, 1.6 * face[2] * shape)
        room = (clamp(middle(face)[0] - reach / 2, area[0], area[0] + area[2] - reach), area[1], reach, area[3])
        crops.append(portrait(room, face, shape, 0.36, 2))
    return crops


def follow(times, xs, slack):
    calm = np.array([np.median(xs[max(0, i - 6):i + 7]) for i in range(len(xs))])
    marks = [0]
    for i in range(len(xs)):
        if np.ptp(calm[marks[-1]:i + 1]) > 2 * slack:
            marks.append(i)
    moves = []
    for a, b in zip(marks, marks[1:] + [len(xs)]):
        left, usual, right = np.percentile(xs[a:b], (10, 50, 90))
        place = float(np.clip(usual, right - slack, left + slack))
        if not moves or abs(place - moves[-1][1]) > slack / 2:
            moves.append([max(float(times[a]) - 0.35, 0), place])
    return moves[0][1], moves[1:]


def borders(stills):
    grey = np.stack([cv2.cvtColor(s, cv2.COLOR_BGR2GRAY) for s in stills]).astype(np.int16)
    across = np.abs(np.diff(grey, axis=2, prepend=grey[:, :, :1]))
    down = np.abs(np.diff(grey, axis=1, prepend=grey[:, :1]))
    return [cv2.dilate(np.percentile(d, 25, axis=0).astype(np.float32), np.ones(k)) for d, k in ((across, (1, 3)), (down, (3, 1)))] + [grey.mean(0)]


def lines(strength, low, high, wall):
    low, high = int(max(low, 0)), int(min(high, len(strength)))
    strength, found = np.convolve(strength, np.ones(3) / 3, "same") - np.convolve(strength, np.ones(13) / 13, "same"), []
    for i in low + np.argsort(-strength[low:high]):
        if len(found) < 14 and all(abs(i - j) > 3 for j in found):
            found.append(int(i))
    return found + [wall]


def flat_band(picture, box):
    l, t, w, h = box
    part = picture[t + 4:t + h - 4, l + 4:l + w - 4]
    empty = [(np.abs(part - np.median(part, axis, keepdims=True)) < 0.75).mean(axis) > 0.75 for axis in (0, 1)]
    return any(np.convolve(e, np.ones(4)).max() > 3.5 for e in empty)


def drawn(steady, at, low, high):
    hits, line, around = (np.pad(m, ((1, 0), (0, 1))).cumsum(0) for m in (steady > 5, steady, cv2.blur(steady, (13, 1))))
    hits, line, around = (m[high, at] - m[low, at] for m in (hits, line, around))
    return np.where((at == 0) | (at == steady.shape[1]), WALL, hits / (high - low) * np.minimum(line / (around + 1) / 2, 1))


def rectangle(across, down, picture, face):
    tall, wide = across.shape
    x, y, w, h = face
    beside_body = [(down[:, max(0, int(a)):max(1, int(b))] > 5).mean(1) for a, b in ((x - 1.5 * w, x), (x, x + w), (x + w, x + 2.5 * w))]
    sides, ends = (across[int(y):int(y + h)] > 5).mean(0), np.max(beside_body, 0)
    l, r, t, b = (v.ravel() for v in np.meshgrid(lines(sides, x - 6 * w, x, 0), lines(sides, x + w, x + 7 * w, wide),
                                                 lines(ends, y - 2 * h, y + 1, 0), lines(ends, y + h, y + 4 * h, tall)))
    cw, ch = r - l, b - t
    fits = (0.5 < cw / ch) & (cw / ch < 2) & (0.18 < h / ch) & (h / ch < 0.85) & (cw * ch < 0.55 * wide * tall)
    l, r, t, b, cw, ch = (v[fits] for v in (l, r, t, b, cw, ch))
    support = np.array([drawn(across, l, t, b), drawn(across, r, t, b), drawn(down.T, t, l, r), drawn(down.T, b, l, r)])
    walls = sum(v.astype(int) for v in (l == 0, r == wide, t == 0, b == tall))
    usual = np.min([abs(np.log(cw / ch / s)) for s in (16 / 9, 4 / 3, 1)], 0) < 0.04
    in_a_corner = usual & (walls == 2)
    least = np.where((walls > 2) | (cw * ch > 0.3 * wide * tall), 0.75, np.where(in_a_corner, 0.25, 0.35))
    own = (support.sum(0) - WALL * walls) / np.maximum(4 - walls, 1)
    value = np.where((support.min(0) > least) & (own > np.where(in_a_corner, 0.6, 0.65)), support.min(0) + support.mean(0) + 0.05 * usual, 0)
    boxes = ((int(l[i]), int(t[i]), int(cw[i]), int(ch[i])) for i in np.argsort(-value) if value[i] > 0.9)
    return next((box for box in boxes if not flat_band(picture, box)), None)


def circle(edge, face):
    tall, wide = edge.shape
    turn = np.linspace(0, 2 * np.pi, 90, endpoint=False)
    (cx, cy), h = middle(face), face[3]

    def outlined(r, x, y):
        px, py = np.rint(x[..., None] + r[..., None] * np.cos(turn)).astype(int), np.rint(y[..., None] + r[..., None] * np.sin(turn)).astype(int)
        shown = (px >= 0) & (px < wide) & (py >= 0) & (py < tall)
        hits = edge[py.clip(0, tall - 1), px.clip(0, wide - 1)] * shown
        return np.where(shown.mean(-1) > 0.85, hits.sum(-1) / shown.sum(-1).clip(1), 0)

    def search(radii, xs, ys):
        r, x, y = (v.ravel() for v in np.meshgrid(radii, xs, ys))
        r, x, y = (v[np.hypot(x - cx, y - cy) < 0.45 * r] for v in (r, x, y))
        support = outlined(r, x, y)
        i = support.argmax()
        return support[i], r[i], x[i], y[i]

    nearby, closer = np.arange(-0.8 * h, 0.8 * h, 4), np.arange(-4, 5)
    _, r, x, y = search(np.arange(0.6 * h, 1.7 * h, 3), cx + nearby, cy + nearby)
    support, r, x, y = search(r + closer, x + closer, y + closer)
    inner_and_outer = r + np.array([-14, -10, 10, 14])
    return support, support - outlined(inner_and_outer, np.full(4, x), np.full(4, y)).mean(), (x, y, r)


def in_circle(ring, face):
    x, y, r = ring
    shape = clamp(((r / (0.55 * face[3])) ** 2 - 1), 1.25 ** 2, 1.78 ** 2) ** 0.5
    h = 1.94 * r / (1 + shape ** 2) ** 0.5
    return Cam((x - h * shape / 2, y - h / 2, h * shape, h), (x - 1.04 * r, y - 1.04 * r, 2.08 * r, 2.08 * r), face)


def disc(cam, face):
    if cam.box == cam.covers:
        return panel(cam, face, 1, 0.45, 1)
    l, t, w, _ = cam.covers
    return [l + 0.05 * w, t + 0.05 * w, 0.9 * w, 0.9 * w]


def tucked_away(stills, face):
    tall, wide = stills.shape[1:3]
    return min(face[0], wide - face[0] - face[2]) < 0.2 * wide and face[3] < 0.25 * tall


def soft_edged(stills, face):
    halves = np.stack([cv2.resize(s, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA) for s in stills])
    return tuple(2 * v for v in rectangle(*borders(halves), np.divide(face, 2)) or ())


def facecam(stills, face, lively=True):
    across, down, picture = borders(stills)
    box = rectangle(across, down, picture, face)
    if not box:
        support, clear, ring = circle((np.maximum(across, down) > 5).astype(np.float32), face)
        if clear > 0.24 and support > (0.38 if lively else 0.6):
            return in_circle(ring, face)
        box = tucked_away(stills, face) and soft_edged(stills, face)
    return Cam(box, box, face) if box else None


def restless(stills):
    change = np.abs(np.diff(stills[:, ::4, ::4].astype(np.int16), axis=0)).mean(3)
    calmest = np.argsort(change.mean((1, 2)))[:max(1, int(0.8 * len(change)))]
    return (change[calmest].mean(0) > 2).mean() > 0.5


def cutout(stills, seen):
    tall, wide = stills.shape[1:3]
    x, y, w, h = np.median(seen, 0)
    steady = np.std(seen[:, 0]) < 0.5 * w and np.std(seen[:, 1]) < 0.5 * h
    if steady and tucked_away(stills, (x, y, w, h)):
        left, top = max(0, x - 0.8 * w), max(0, y - 0.5 * h)
        box = left, top, min(wide, x + 1.8 * w) - left, min(tall, y + 1.7 * h) - top
        return Cam(box, box, (x, y, w, h))


def detect(pictures):
    tall, wide = pictures.shape[1:3]
    model = np.fromfile(SHARED / "models" / "face_detection_yunet_2026may.onnx", np.uint8)
    finder = cv2.FaceDetectorYN.create("onnx", model, np.zeros(0, np.uint8), (wide, tall), 0.7)
    found = [finder.detect(np.ascontiguousarray(p))[1] for p in pictures]
    return [np.zeros((0, 4), np.float32) if f is None else f[:, :4] for f in found]


def people(seen):
    tracks = []
    for i, boxes in enumerate(seen):
        for box in boxes:
            def gap(track):
                return np.hypot(*np.subtract(middle(track[-1][1]), middle(box)))
            near = min((t for t in tracks if t[-1][0] < i), key=gap, default=None)
            if near and gap(near) < 0.9 * box[3]:
                near.append((i, box))
            else:
                tracks.append([(i, box)])
    somebody = []
    for track in sorted((t for t in tracks if len(t) > 0.35 * len(seen)), key=len, reverse=True):
        times = {i for i, _ in track}
        same = next((s for s in somebody if len(times & {i for i, _ in s}) < 0.2 * len(track)), None)
        if same:
            same.extend(track)
        else:
            somebody.append(track)
    tracks = [([i for i, _ in t], np.array([b for _, b in t])) for t in (sorted(s, key=lambda at: at[0]) for s in somebody)]
    tallest = max((np.median(b[:, 3]) for _, b in tracks), default=0)
    return [t for t in tracks if np.median(t[1][:, 3]) > 0.45 * tallest]


def picture(stills):
    bright = stills.max((0, 3))

    def inside_bars(axis):
        lit = np.flatnonzero(np.percentile(bright, 99, axis) > 18)
        size = bright.shape[1 - axis]
        before, after = (lit[0], size - 1 - lit[-1]) if len(lit) else (0, size)
        return (int(before), int(size - before - after)) if abs(before - after) < 0.1 * size else (0, size)
    (x, w), (y, h) = inside_bars(0), inside_bars(1)
    return [x, y, w, h]


def unframed(area, still, most=0.12):
    x, y, w, h = area
    sides = []
    for axis, size in ((0, w), (1, h)):
        moving = np.flatnonzero(still[y:y + h, x:x + w].mean(axis) < 0.8)
        before, after = (int(moving[0]), int(size - 1 - moving[-1])) if len(moving) else (0, 0)
        sides.append((before, size - before - after) if max(before, after) < most * size else (0, size))
    (left, w), (top, h) = sides
    return [x + left, y + top, w, h]


def unlit(stills, cam):
    dark = stills.max((0, 3)) <= 18
    l, t, w, h = (int(v) for v in cam)
    dark[t:t + h, l:l + w] = True
    return dark


def edges(still, spread=(5, 5)):
    grey = cv2.cvtColor(still, cv2.COLOR_BGR2GRAY).astype(np.int16)
    drawn_in = np.maximum(np.abs(np.diff(grey, axis=1, prepend=grey[:, :1])), np.abs(np.diff(grey, axis=0, prepend=grey[:1]))) > 5
    return cv2.dilate(drawn_in.astype(np.uint8), np.ones(spread)) > 0


def writing(stills, cam, always):
    across, down, _ = borders(stills)
    change = np.abs(np.diff(stills.astype(np.int16), axis=0)).mean((0, 3)) > 3
    ink = (np.maximum(across, down) > 5) + 2 * change.astype(np.float32)
    if cam:
        l, t, w, h = (int(v) for v in cam)
        ink[t:t + h, l:l + w] = 0
    if always:
        fresh = ink * ~always().drawn
        ink = fresh if fresh.sum() > 0.15 * ink.sum() else ink
    return cv2.blur(ink, (9, 9))


def letters(still, cam):
    grey = cv2.cvtColor(still, cv2.COLOR_BGR2GRAY).astype(np.float32)
    marks = (np.abs(grey - cv2.blur(grey, (31, 31))) > 30).astype(np.uint8)
    if cam:
        l, t, w, h = (int(v) for v in cam)
        marks[t:t + h, l:l + w] = 0
    w, h = cv2.connectedComponentsWithStats(marks)[2][1:, 2:4].T
    tall = h[(h > 3) & (h < 80) & (w < 8 * h)]
    return np.median(tall) if len(tall) > 20 else 80


def tidy(still, crop, area, cam):
    words, (x, y, w, h), options = edges(still, (1, 9)), crop, []
    down, along = np.pad(words, ((1, 0), (0, 1))).cumsum(0), np.pad(words, ((0, 1), (1, 0))).cumsum(1)
    ends = area[0] + area[2], area[1] + area[3]

    def places(at, size, new, low, high):
        first, last = max(low, at - 0.1 * size), min(high, at + 1.1 * size) - new
        return np.unique(np.r_[np.arange(first, last, 2), last].astype(int))
    for size in (1, 0.95, 0.9, 0.85):
        cw, ch = int(w * size), int(h * size)
        l, t = (v.ravel() for v in np.meshgrid(places(x, w, cw, area[0], ends[0]), places(y, h, ch, area[1], ends[1])))
        r, b = l + cw, t + ch
        cut = sum(np.where(edge == wall, 0, (m[b, at] - m[t, at]) / ch) for m, at, edge, wall in ((down, l, l, area[0]), (down, r - 1, r, ends[0])))
        cut = cut + sum(np.where(edge == wall, 0, (along[at, r] - along[at, l]) / cw) for at, edge, wall in ((t, t, area[1]), (b - 1, b, ends[1])))
        kept = (np.minimum(r, x + w) - np.maximum(l, x)) * (np.minimum(b, y + h) - np.maximum(t, y)) / (w * h)
        if cam:
            over = (np.minimum(r, cam[0] + cam[2]) - np.maximum(l, cam[0])).clip(0) * (np.minimum(b, cam[1] + cam[3]) - np.maximum(t, cam[1])).clip(0)
            cut = cut + 9 * (over > 0.005 * cam[2] * cam[3])
        cost = cut + 0.3 * (1 - kept)
        i = cost.argmin()
        options.append((cost[i], [int(l[i]), int(t[i]), cw, ch]))
    return min(options, key=lambda o: o[0])[1]


def reading(stills, area, cam, shapes, always):
    ink, widest = writing(stills, cam, always), letters(stills[len(stills) // 2], cam) * WIDE / READABLE
    taken = np.zeros_like(ink)
    if cam:
        l, t, w, h = (int(v) for v in cam)
        taken[t:t + h, l:l + w] = 1 / (w * h)
    sums, blocked = cv2.integral(ink), cv2.integral(taken)
    x, y, w, h = area

    def best(cw, ch):
        xs, ys = (np.unique(np.r_[np.arange(a, a + s - c, 8), a + s - c]).astype(int) for a, s, c in ((x, w, cw), (y, h, ch)))
        window = [np.ix_(ys + int(b), xs + int(a)) for b, a in ((ch, cw), (0, cw), (ch, 0), (0, 0))]
        inside, over = (m[window[0]] - m[window[1]] - m[window[2]] + m[window[3]] for m in (sums, blocked))
        inside = np.where(over > 0.03, 0, inside)
        good = np.argwhere(inside >= 0.995 * inside.max())
        i, j = good[np.abs(good - np.median(good, 0)).sum(1).argmin()]
        return inside[i, j] / max(sums[-1, -1], 1), [int(xs[j]), int(ys[i]), cw, ch]

    tried = []
    for shape in shapes:
        cw = min(w, h * shape, widest)
        ch = cw / shape
        options = [best(cw * s, ch * s) for s in (1, 0.9, 0.8, 0.7, 0.6)]
        most = max(cover for cover, _ in options)
        tried.append((most, [crop for cover, crop in options if cover >= 0.98 * most][-1]))
        if most >= 0.9 or cw == widest:
            break
    return tidy(stills[len(stills) // 2], max(tried, key=lambda o: o[0])[1], area, cam)


def clearest(places, spans, room, hair=0.3):
    return min(places, key=lambda y: sum(max(0, min(y + room, b) - max(y - room, a - hair * (b - a)) - 25) for a, b in spans))


def words_at(crops, faces, layout=""):
    tall, spans = [height(c) for c in crops], []
    for i, c in enumerate(crops):
        top = sum(tall[:i]) + max(TALL - sum(tall), 0) / 2
        for f in faces:
            x, y = middle(f)
            if c[0] <= x <= c[0] + c[2] and c[1] <= y <= c[1] + c[3]:
                spans.append([top + (v - c[1]) * WIDE / c[2] for v in (f[1], f[1] + f[3])])
    if len(crops) > 1:
        line = tall[0]
        on_the_line = [line, line - 110, line + 130] if line > 900 else [line - 80, line, line + 130]
        text = clearest([line + 110, *on_the_line] if layout == "cam_under" else on_the_line, spans, 90)
        return {"title": text, "text": text}
    if tall[0] < TALL - 8:
        top = (TALL - tall[0]) // 2
        return {"title": max(400, top - 130), "text": top + tall[0] + 130}
    return {"title": clearest([380, 330, 1190], spans, 130, 0), "text": clearest([1190, 1080, 1300, 1350, 420, 330, 520, 620], spans, 90)}


def suits(area, faces, cams):
    if area[2] / area[3] < 0.7:
        return "as_is"
    if len(cams) == 1 or cams and sum(c.covers[2] * c.covers[3] for c, _ in cams) < 0.25 * area[2] * area[3]:
        return "cam_top"
    apart = faces and max(f[0] + f[2] for f in faces) - min(f[0] for f in faces) > 0.85 * area[3] * FULL
    return "stack" if len(cams) > 1 or len(faces) > 1 and apart else "full"


def around(boxes):
    boxes = np.array(boxes)
    left, top = boxes[:, :2].min(0)
    right, bottom = (boxes[:, :2] + boxes[:, 2:]).max(0)
    return left, top, right - left, bottom - top


def one_crop(area, found):
    group = around([np.median(b, 0) for _, b in found])
    crop, moves = portrait(area, group, FULL, 0.3), []
    if len(found) == 1:
        index, seen = found[0]
        spot, moves = follow(np.array(index) / FPS, seen[:, 0] + seen[:, 2] / 2, max(0.46 * crop[2] - group[2] / 2, 0.1 * crop[2]))
        low, high = area[0], area[0] + area[2] - crop[2]
        crop[0] = clamp(spot - crop[2] / 2, low, high)
        moves = [[t, clamp(x - crop[2] / 2, low, high)] for t, x in moves]
    return [crop], moves


def holds(cam, face):
    (x, y), (l, t, w, h) = middle(face), cam.covers
    return l < x < l + w and t < y < t + h and face[3] < h


def at_home(cam, seen):
    return np.array([any(holds(cam, face) for face in faces) for faces in seen])


def cameras(stills, area, faces, found, known, lively):
    if known is not None:
        def there(k):
            cam = facecam(stills, k.face, lively)
            return cam and shared(cam.covers, k.covers) > 0.8
        held = [[f for f in faces if holds(k, f)] for k in known]
        return [(k, around(h) if h else k.face) for k, h in zip(known, held) if h or there(k)]
    cams = []
    for face, (_, boxes) in zip(faces, found):
        cam = face[3] < 0.32 * area[3] and (facecam(stills, face, lively) or lively and cutout(stills, boxes))
        cam = cam if cam and rooms(area, with_border(cam)) else None
        same = next((i for i, (c, _) in enumerate(cams) if cam and shared(c.covers, cam.covers) > 0.8), None)
        if same is not None:
            cams[same] = cams[same][0], around([cams[same][1], face])
        elif cam:
            cams.append((cam, face))
    return sorted(cams, key=lambda c: -c[1][3])


def reach(boxes):
    top, bottom = np.percentile(boxes[:, 1], 10), np.percentile(boxes[:, 1] + boxes[:, 3], 90)
    return boxes[:, 0].mean(), top, boxes[:, 2].mean(), bottom - top


def view(pictures, seen, want="auto", always=None, known=None, lively=None):
    stills = pictures[::max(1, len(pictures) // 32)]
    area, lively = picture(stills), restless(stills) if lively is None else lively
    found = [(i, boxes) for i, boxes in people(seen) if np.median(boxes[:, 3]) > 0.04 * area[3]]
    if lively and always:
        area = unframed(area, always().still)
    faces = [np.median(boxes, 0) for _, boxes in found]
    cams = cameras(stills, area, faces, found, known, lively)
    if want.startswith("cam") and not cams or want == "stack" and len(faces) < 2:
        want = "auto"
    layout, moves = suits(area, faces, cams) if want == "auto" else want, []
    if layout.startswith("cam"):
        cam, face = cams[0]
        area = unframed(area, unlit(stills, with_border(cam)), 0.25)
        if want == "auto" and lively and cam.box != cam.covers:
            layout = "cam_float"
        if layout == "cam_float":
            crops = [beside(area, with_border(cam), FULL), disc(cam, face)]
        else:
            if lively:
                crops = over_under(area, cam, face)
            else:
                screen = reading(stills, area, with_border(cam), SCREEN_SHAPES, always)
                crops = [panel(cam, face, WIDE / (TALL - height(screen)), 0.45, 1), screen]
            if want == "auto":
                layout = "cam_top" if lively or height(crops[0]) < 800 else "cam_under"
            crops = crops if layout == "cam_top" else crops[::-1]
    elif layout == "stack":
        faces, cams = sorted(faces, key=lambda f: -f[3])[:3], cams[:3]
        framed = sorted(cams, key=lambda c: c[1][0])
        crops = [panel(c, f, WIDE * len(cams) / TALL, 0.36, 2) for c, f in framed] if len(cams) > 1 and len(cams) >= len(faces) else stack(area, faces)
    elif layout == "fit":
        crops = [area]
    elif layout == "as_is" or not faces and lively:
        crops = [largest(area, FULL, middle(area))]
    elif faces:
        layout = "full"
        crops, moves = one_crop(area, found)
    else:
        crops = [reading(stills, area, None, [FULL, 3 / 4, 1, 4 / 3, 16 / 9][:1 if want == "full" else 5], always)]
        layout = "full" if height(crops[0]) > TALL - 8 else "fit"
    words = {"title": 1190, "text": 1190} if layout == "cam_float" else words_at(crops, [reach(b) for _, b in found], layout)
    return {"layout": layout, "crops": crops, "moves": moves, "faces": len(faces), "lively": lively, "cams": [c for c, _ in cams], "seen": faces} | words


def cuts(clip, start, end):
    printed = media.ffmpeg("-ss", start, "-t", end - start, "-i", clip["file"], "-an", "-vf",
                           "scale=320:-2,scdet=t=10,metadata=print:key=lavfi.scd.time:file=-", "-f", "null", "-").decode()
    return [start + float(t) for t in re.findall(r"scd\.time=([\d.]+)", printed)]


@cache
def furniture(file, duration, width):
    clip = {"file": file, "hdr": False, "untagged": False}
    spots = [media.ffmpeg(*media.opened(clip, duration * (i + 0.5) / 8), "-frames:v", 1, "-vf", f"{media.steady(clip, 4)}scale={width}:-2:flags=area", "-f", "image2pipe", "-c:v", "png", "-")
             for i in range(8)]
    pictures = np.stack([cv2.imdecode(np.frombuffer(s, np.uint8), cv2.IMREAD_COLOR) for s in spots])
    return Fixed(np.mean([edges(p) for p in pictures], 0) > 0.7, np.ptp(pictures, 0).max(2) < 16)


def appears(pictures, seen, cam):
    l, t, w, h = (int(max(v, 0)) for v in cam.covers)
    room = pictures[:, t:t + h:2, l:l + w:2].astype(np.int16)
    usual = np.median(room[at_home(cam, seen)], 0)
    same = np.median(np.abs(room - usual).mean(3), (1, 2)) < 30
    return np.convolve(np.pad(same, 2, mode="edge"), np.ones(5), "valid") > 2.5


def scenes(start, end, hard, there):
    turns = [start + i / FPS for i in np.flatnonzero(np.diff(there)) + 1]
    marks = [min([m for m in hard if abs(m - t) < 0.4] or [t], key=lambda m: abs(m - t)) for t in turns]
    for m in hard:
        if not there[min(int((m - start) * FPS), len(there) - 1)] and all(abs(m - o) > 0.6 for o in (start, end, *marks)):
            marks.append(m)
    return sorted(marks)


def smaller(clip):
    scale = max(clip["width"], clip["height"]) / LONG
    return scale, round(clip["width"] / scale / 2) * 2


def glance(clip, start, end):
    pictures = np.stack(list(media.frames(clip, start, end, FPS, smaller(clip)[1])))
    return [view(pictures, detect(pictures), "fit")]


def frame(clip, start, end, want="auto", known=None, lively=None):
    scale, width = smaller(clip)
    pictures = np.stack(list(media.frames(clip, start, end, FPS, width)))
    seen, every = detect(pictures), np.arange(len(pictures))

    def look(at, known, lively=None):
        return view(pictures[at[::max(1, len(at) // 32)]], [seen[i] for i in at], want, lambda: furniture(clip["file"], clip["duration"], width), known, lively)
    whole = look(every, known, lively)
    cam = next((k for k in known or whole["cams"] if at_home(k, seen).sum() > FPS), None)
    there = appears(pictures, seen, cam) if cam else np.full(len(every), bool(whole["cams"]))
    on_camera = whole if there.all() or not there.any() else look(every[there], known, lively)
    others = known and [k for k in known if k is not cam]
    marks = [] if whole["layout"] == "as_is" else scenes(start, end, cuts(clip, start, end), there)
    shots = []
    for a, b in zip([start] + marks, marks + [end]):
        at = every[int((a - start) * FPS):][:max(2, int((b - a) * FPS))]
        shot = on_camera if there[at].mean() > 0.5 else look(at, others)
        crops, moves = ([[round(float(v) * scale) for v in c] for c in shot["crops"]], [[round(a + t, 2), round(float(x) * scale)] for t, x in shot["moves"]])
        shots.append({"at": round(float(a), 2)} | shot | {"crops": crops, "moves": moves})
    return shots


def agree(takes):
    with_cam = [s for shots in takes for s in shots if s["cams"]]
    cams, known = [c for s in with_cam for c in s["cams"] if c.covers[2] > LONG / 10], []
    alike = [[s for s in (shared(c.covers, o.covers) for o in cams) if s > 0.8] for c in cams]
    for same, cam in sorted(zip(alike, cams), key=lambda v: (-len(v[0]), -sum(v[0]))):
        n = len(same)
        looks = sum(any(holds(cam, face) for s in shots for face in s["seen"]) for shots in takes)
        likely = n > 1 or cam.box == cam.covers or len(takes) < 3
        if likely and n * (3 if n > 1 else 2) >= looks and all(shared(cam.covers, k.covers) < 0.3 for k in known):
            known.append(cam)
    return known, sum(s["lively"] for s in with_cam) * 2 >= len(with_cam)


def usual_place(takes):
    places = [s["layout"] for shots in takes for s in shots if s["layout"] in PLACES]
    return max(sorted(set(places)), key=places.count) if len(set(places)) > 1 else None


def scouts(clip, seconds=6):
    count = min(6, int(clip["duration"] / seconds / 2))
    starts = [clip["duration"] * (i + 0.5) / count for i in range(count)]
    return [(s, s + seconds) for s in starts]


def frames(clip, picks):
    known, lively = agree([glance(clip, *span) for span in [(p["start"], p["end"]) for p in picks] + scouts(clip)])
    takes = [frame(clip, p["start"], p["end"], p["layout"], known, lively if known else None) for p in picks]
    if place := usual_place(takes):
        odd = [p["layout"] == "auto" and any(s["layout"] in PLACES and s["layout"] != place for s in shots) for p, shots in zip(picks, takes)]
        takes = [frame(clip, p["start"], p["end"], place, known, lively) if o else shots for p, shots, o in zip(picks, takes, odd)]
    return [[{k: v for k, v in s.items() if k not in ("cams", "lively", "seen")} for s in shots] for shots in takes]
