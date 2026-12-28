import cv2
import numpy as np

from . import look, media
from .frame import clearest, detect

GRID = 240, 1680


def sharpness(picture):
    return cv2.Laplacian(cv2.cvtColor(picture, cv2.COLOR_BGR2GRAY), cv2.CV_32F).var()


def sharpest(clip, within=10):
    pictures = np.stack(list(media.frames(clip, 0, min(within, clip["duration"]), 4, 540)))
    faces = [max(f, key=lambda b: b[3], default=None) for f in map(list, detect(pictures))]
    marks = [sharpness(p if f is None else p[max(int(f[1]), 0):int(f[1] + f[3]) + 1, max(int(f[0]), 0):int(f[0] + f[2]) + 1]) for p, f in zip(pictures, faces)]
    seen = any(f is not None for f in faces)
    return max(range(len(marks)), key=lambda i: (seen and faces[i] is not None, marks[i])) / 4


def titled(p, picture, title, faces):
    if not title:
        return picture
    sprite = look.draw(p | {"title": p["title"] | {"size": round(1.2 * p["title"]["size"])}}, "title", title)
    h, w = sprite.shape[:2]
    y = clearest([440, 560, 1450, 1350, 1250], [(f[1], f[1] + f[3]) for f in faces], h / 2 + 20)
    top, done = round(min(max(y - h / 2, GRID[0] + 10), GRID[1] - 10 - h)), picture.copy()
    look.blend(done, sprite, ((look.W - w) // 2, top))
    return done


def still(clip, at):
    raw = media.ffmpeg("-ss", at, "-i", clip["file"], "-frames:v", 1, "-f", "rawvideo", "-pix_fmt", "bgr24", "-")
    return np.frombuffer(raw, np.uint8).reshape(look.H, look.W, 3)
