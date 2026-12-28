import json
import re
import subprocess
from fractions import Fraction

import numpy as np

RATE = 48000
TO_SDR = ("zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,tonemap=hable:desat=0,"
          "zscale=t=bt709:m=bt709:r=tv,format=yuv420p,")


def ffmpeg(*args, feed=None):
    done = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-v", "error", "-y", *map(str, args)],
                          input=feed, capture_output=True)
    if done.returncode:
        raise RuntimeError(done.stderr.decode(errors="replace").strip()[-800:])
    return done.stdout


def probe(path):
    asked = ["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)]
    info = json.loads(subprocess.run(asked, capture_output=True, check=True).stdout)
    video = next(s for s in info["streams"] if s["codec_type"] == "video")
    w, h = video["width"], video["height"]
    pixel = video.get("sample_aspect_ratio", "1:1").replace(":", "/")
    w = round(w * (Fraction(pixel) if pixel[0] != "0" else 1) / 2) * 2
    if any(abs(s.get("rotation", 0)) % 180 == 90 for s in video.get("side_data_list", [])):
        w, h = h, w
    return {
        "file": str(path), "width": w, "height": h,
        "fps": int(video["nb_frames"]) / float(video["duration"]) if "nb_frames" in video else float(Fraction(video["avg_frame_rate"])),
        "duration": float(info["format"]["duration"]),
        "sound": any(s["codec_type"] == "audio" for s in info["streams"]),
        "hdr": video.get("color_transfer") in ("smpte2084", "arib-std-b67"),
        "untagged": video.get("color_space", "unknown") == "unknown" and h >= 720,
    }


def colour(clip):
    return TO_SDR if clip["hdr"] else "setparams=colorspace=bt709," if clip["untagged"] else ""


def frames(clip, start, end, fps, width):
    height = round(width * clip["height"] / clip["width"] / 2) * 2
    chain = f"{colour(clip)}fps={fps},scale={width}:{height}:flags=area"
    asked = ["ffmpeg", "-v", "error", "-ss", str(start), "-t", str(end - start), "-i", clip["file"],
             "-vf", chain, "-an", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"]
    size = width * height * 3
    with subprocess.Popen(asked, stdout=subprocess.PIPE, bufsize=size) as p:
        while len(raw := p.stdout.read(size)) == size:
            yield np.frombuffer(raw, np.uint8).reshape(height, width, 3)


def sound(clip, start, length, rate=RATE, channels=2):
    want = round(length * rate)
    if not clip["sound"]:
        return np.zeros((want, channels), np.float32)
    raw = ffmpeg("-ss", start, "-t", length, "-i", clip["file"], "-vn", "-ac", channels, "-ar", rate, "-f", "f32le", "-")
    got = np.frombuffer(raw, np.float32).reshape(-1, channels)[:want]
    return np.pad(got, ((0, want - len(got)), (0, 0)))


def loudness(audio):
    asked = ["ffmpeg", "-hide_banner", "-nostats", "-f", "f32le", "-ar", str(RATE), "-ac", "2", "-i", "-",
             "-af", "ebur128=peak=true", "-f", "null", "-"]
    report = subprocess.run(asked, input=audio.tobytes(), capture_output=True).stderr.decode()
    summary = report[report.rindex("Summary:"):]
    return [float(re.search(rf"{k}:\s+(-?[\d.]+|-inf)", summary)[1]) for k in ("I", "Peak")]
