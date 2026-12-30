import hashlib
import subprocess
from concurrent.futures import ThreadPoolExecutor
from functools import cache
from pathlib import Path

import cv2
import numpy as np

from . import look, media
from .frame import DISC, height
from .look import H, W

GLIDE = 0.7
TARGET = -14
TAGS = ["-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv"]


@cache
def card():
    trial = ["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=s=256x256:d=0.1", "-c:v", "h264_nvenc", "-f", "null", "-"]
    return subprocess.run(trial, capture_output=True).returncode == 0


def codec(quality):
    if card():
        return ["-c:v", "h264_nvenc", "-preset", "p5", "-rc", "vbr", "-cq", quality, "-b:v", 0, "-maxrate", "40M", "-bufsize", "80M", "-spatial-aq", 1]
    return ["-c:v", "libx264", "-preset", "fast", "-crf", quality]


def glide(shot):
    x, before = str(shot["crops"][0][0]), shot["crops"][0][0]
    for t, to in shot["moves"]:
        u = f"clip((t-{t - shot['from']:.3f})/{GLIDE},0,1)"
        x += f"+{to - before}*{u}*{u}*(3-2*{u})"
        before = to
    return x


def graph(clip, shot, fps):
    crops, tall, floats = shot["crops"], [height(c) for c in shot["crops"]], shot["layout"] == "cam_float"
    if floats:
        tall = [H, W]
    elif abs(H - sum(tall)) < 12:
        tall[-1] += H - sum(tall)
    ids = range(len(crops))
    lines = [f"[0:v]{media.steady(clip, fps)}scale={clip['width']}:{clip['height']},setsar=1,split={len(crops)}" + "".join(f"[s{i}]" for i in ids)]
    for i, (x, y, w, h) in enumerate(crops):
        x = glide(shot) if len(crops) == 1 else x
        lines.append(f"[s{i}]crop={w}:{h}:x='{x}':y={y},scale={W}:{tall[i]}:flags=lanczos:out_color_matrix=bt709:out_range=tv[p{i}]")
    if floats:
        x, y, size = DISC
        lines.append(f"color=s={size}x{size}:d=1:r=1,format=gray,geq=lum='255*clip({size / 2}-hypot(X+0.5-{size / 2},Y+0.5-{size / 2}),0,1)',loop=-1:1[m]")
        lines.append(f"[p1]scale={size}:{size}:flags=lanczos,format=yuva420p[c];[c][m]alphamerge[d];[p0][d]overlay={x}:{y}:shortest=1[j]")
    else:
        lines.append("".join(f"[p{i}]" for i in ids) + (f"vstack={len(crops)}[j]" if len(crops) > 1 else "null[j]"))
    return ";".join(lines) + f";[j]crop={W}:'min(ih,{H})',pad={W}:{H}:0:(oh-ih)/2,setsar=1,format=yuv420p"


def part(clip, shot, fps, out):
    rough = out.with_suffix(".part.mp4")
    media.ffmpeg(*media.opened(clip, shot["from"]), "-filter_complex", graph(clip, shot, fps),
                 "-frames:v", shot["frames"], "-an", *codec(14), "-bf", 0, *TAGS, rough)
    rough.replace(out)


def still(clip, shot, at):
    raw = media.ffmpeg(*media.opened(clip, at), "-filter_complex", graph(clip, shot | {"from": at}, 30) + ",scale=in_color_matrix=bt709,format=bgr24",
                       "-frames:v", 1, "-f", "rawvideo", "-")
    return np.frombuffer(raw, np.uint8).reshape(H, W, 3).copy()


def layered(p, texts):
    placed = []
    for kind, text, y in sorted(texts, key=lambda t: ("mark", "title", "caption").index(t[0])):
        sprite, (left, top, right, bottom) = look.place(p, kind, text, y)
        for other, _, (x, above, end, below) in placed:
            if left < end and right > x and top < below + 24 and bottom > above - 24:
                tall = bottom - top
                top = above - 24 - tall if other == "mark" and above > H / 2 else below + 24
                bottom = top + tall
        placed.append((kind, sprite, (left, top, right, bottom)))
    lowest = max([look.floor(p, y) for kind, _, y in texts if kind != "mark"], default=H)
    over = max([0, *(box[3] - lowest for kind, _, box in placed if kind != "mark")])
    return [(kind, sprite, box if kind == "mark" else (box[0], box[1] - over, box[2], box[3] - over)) for kind, sprite, box in placed]


def sheet(p, texts):
    canvas = np.zeros((H, W, 4), np.float32)
    for _, sprite, (left, top, right, bottom) in layered(p, texts):
        area = canvas[top:bottom, left:right]
        area[:] = area * (1 - sprite[..., 3:]) + sprite
    return canvas


def drawn(p, texts):
    logos = [Path(t).stat().st_mtime_ns for kind, t, _ in texts if kind == "mark" and look.is_picture(t)]
    return f"{p['file']}-{hashlib.sha1(repr((p, texts, logos)).encode()).hexdigest()[:12]}.png"


def track(p, events, fps, folder):
    lines = ["ffconcat version 1.0"]
    for start, end, texts in events:
        name = folder / drawn(p, texts)
        if not name.exists():
            canvas = sheet(p, texts)
            canvas[..., :3] /= np.maximum(canvas[..., 3:], 1e-6)
            cv2.imencode(".png", np.rint(canvas * 255).astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 1])[1].tofile(name)
        lines += [f"file '{name.name}'", f"option framerate {fps}", f"duration {(end - start) / fps:.6f}"]
    listing = folder / f"{p['file']}.txt"
    listing.write_text("\n".join(lines), "utf-8")
    return listing


def pieces(clips, parts, fps):
    seen = [[c.get(k) for k in ("file", "stamp", "width", "height", "untagged")] + [c["hdr"] and media.to_sdr()] for c in clips]
    return [f"{hashlib.sha1(repr((c, *(s[k] for k in ('from', 'frames', 'layout', 'crops', 'moves')), fps)).encode()).hexdigest()[:16]}.mp4" for c, s in zip(seen, parts)]


def styled(looks, name):
    return looks.get(name, looks["tiktok"]) | {"file": name}


def needs(clips, parts, texts, fps, looks):
    return {*pieces(clips, parts, fps), *(drawn(styled(looks, name), shown) for name, events in texts.items() for _, _, shown in events)}


def video(clips, parts, sound, texts, fps, folder, out, looks=look.platforms(), told=lambda share: None):
    folder.mkdir(parents=True, exist_ok=True)
    names = [folder / name for name in pieces(clips, parts, fps)]
    with ThreadPoolExecutor(3) as pool:
        for done, _ in enumerate(pool.map(lambda job: job[2].exists() or part(job[0], job[1], fps, job[2]), zip(clips, parts, names)), 1):
            told(0.6 * done / len(names))
    (folder / "parts.txt").write_text("\n".join(["ffconcat version 1.0", *(f"file '{n.name}'" for n in names)]), "utf-8")
    media.ffmpeg("-f", "f32le", "-ar", media.RATE, "-ac", 2, "-i", "-", folder / "sound.wav", feed=sound.tobytes())
    asked = ["-f", "concat", "-safe", 0, "-i", folder / "parts.txt", "-i", folder / "sound.wav"]
    steps = [f"[0:v]settb=1/{fps},setpts=N,split={len(texts)}" + "".join(f"[v{i}]" for i in range(len(texts)))]
    outputs = []
    for i, (name, events) in enumerate(texts.items()):
        asked += ["-f", "concat", "-safe", 0, "-i", track(styled(looks, name), events, fps, folder)]
        steps.append(f"[{i + 2}:v]scale=out_color_matrix=bt709:out_range=tv,format=yuva420p[t{i}];[v{i}][t{i}]overlay=eof_action=repeat,format=yuv420p[o{i}]")
        outputs += ["-map", f"[o{i}]", "-map", "1:a", *codec(20), "-g", 2 * fps, *TAGS, "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out / f"{name}.mp4"]
    media.ffmpeg(*asked, "-filter_complex", ";".join(steps), *outputs)
    told(1)
    return names


def limited(audio):
    raw = media.ffmpeg("-f", "f32le", "-ar", media.RATE, "-ac", 2, "-i", "-", "-af",
                       f"aresample=192000,alimiter=limit=0.79:level=disabled:latency=1,aresample={media.RATE}", "-f", "f32le", "-", feed=audio.astype(np.float32).tobytes())
    got = np.frombuffer(raw, np.float32).reshape(-1, 2)[:len(audio)]
    return np.pad(got, ((0, len(audio) - len(got)), (0, 0)))


def levelled(audio, most=60):
    loud = media.loudness(audio)[0]
    return audio if loud < -65 else audio * 10 ** (min(TARGET - loud, most) / 20)


def takes(parts, fps):
    joined = []
    for p in parts:
        last = joined[-1] if joined else None
        if last and last["pick"] == p["pick"] and abs(last["from"] + last["frames"] / fps - p["from"]) < 1.5 / fps:
            last["frames"] += p["frames"]
        else:
            joined.append({k: p[k] for k in ("pick", "clip", "from", "frames")})
    return joined


def mix(parts, clips, fps, rude={}, sound=media.sound):
    picks = {}
    for take in takes(parts, fps):
        audio = np.array(sound(clips[take["clip"]], take["from"], take["frames"] / fps))
        clock = take["from"] + np.arange(len(audio)) / media.RATE
        for start, end in rude.get(take["pick"], []):
            word = (clock >= start) & (clock < end)
            audio[word] = 0.1 * np.sin(2 * np.pi * 1000 * clock[word])[:, None]
        edge = np.sin(np.linspace(0, np.pi / 2, media.RATE // 100))[:, None] ** 2
        audio[:len(edge)] *= edge
        audio[-len(edge):] *= edge[::-1]
        picks.setdefault(take["pick"], []).append(audio)
    whole = np.concatenate([levelled(np.concatenate(p), 24) for p in picks.values()])
    return limited(levelled(limited(levelled(whole))))
