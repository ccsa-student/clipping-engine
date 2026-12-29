import json
import re
import subprocess
import tempfile
from functools import cache
from pathlib import Path

import numpy as np

RATE = 48000
KNEE, PEAK = 0.6, 4.93
BEND = (-KNEE ** 2 * (PEAK - 1) / (KNEE ** 2 - 2 * KNEE + PEAK), (KNEE ** 2 - 2 * KNEE * PEAK + PEAK) / (PEAK - 1))
LIGHT = "st(0,pow(val/maxval,1/78.84375));st(1,10000/203*pow(max(ld(0)-0.8359375,0)/(18.8515625-18.6875*ld(0)),1/0.1593017578125))"
SHOWN = (f"{LIGHT};maxval*pow(min(if(lte(ld(1),{KNEE}),ld(1),{(BEND[1] + KNEE) ** 2 / (BEND[1] - BEND[0]):.6f}*(ld(1)+{BEND[0]:.6f})/(ld(1)+{BEND[1]:.6f})),1),1/2.4)")
TO_SDR = {"out_transfer": f"scale=out_primaries=bt709:out_transfer=smpte2084,format=gbrp16le,lutrgb=r='{SHOWN}':g='{SHOWN}':b='{SHOWN}',setparams=color_trc=bt709,scale=out_color_matrix=bt709:out_range=tv",
          "zscale": f"zscale=t=linear:npl=203,format=gbrpf32le,zscale=p=bt709,tonemap=mobius:param={KNEE}:desat=0:peak={PEAK},zscale=t=bt709:m=bt709:r=tv"}


def ffmpeg(*args, feed=None):
    done = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-v", "error", "-y", *map(str, args)],
                          input=feed, capture_output=True)
    if done.returncode:
        raise RuntimeError(done.stderr.decode(errors="replace").strip()[-800:])
    return done.stdout


def ask(path, *wanted):
    return subprocess.run(["ffprobe", "-v", "error", *wanted, str(path)], capture_output=True).stdout.decode(errors="replace")


def ratio(text, usual):
    top, bottom = map(int, re.split("[:/]", text))
    return top / bottom if top and bottom else usual


def last_picture(path):
    return max(float(t) for t in re.findall(r"[\d.]+", ask(path, "-select_streams", "v:0", "-show_entries", "packet=pts_time", "-of", "csv=p=0")))


def probe(path):
    info = json.loads(ask(path, "-show_streams", "-show_format", "-of", "json") or "{}")
    video = next((s for s in info.get("streams", []) if s["codec_type"] == "video" and not s["disposition"]["attached_pic"]), None)
    if not video:
        raise ValueError(f"{Path(path).name} has no picture that can be read")
    fps = int(video["nb_frames"]) / float(video["duration"]) if "nb_frames" in video else ratio(video["avg_frame_rate"], 30)
    w, h = round(video["width"] * ratio(video.get("sample_aspect_ratio", "1:1"), 1) / 2) * 2, video["height"]
    if any(abs(s.get("rotation", 0)) % 180 == 90 for s in video.get("side_data_list", [])):
        w, h = h, w
    return {
        "file": str(path), "width": w, "height": h,
        "fps": fps if fps > 23 else 30,
        "duration": float(info["format"].get("duration") or last_picture(path)),
        "sound": any(s["codec_type"] == "audio" for s in info["streams"]),
        "hdr": video.get("color_transfer") in ("smpte2084", "arib-std-b67"),
        "untagged": video.get("color_space", "unknown") == "unknown" and h >= 720,
    }


def chapters(path):
    found = json.loads(ask(path, "-show_chapters", "-of", "json") or "{}").get("chapters", [])
    return [[round(float(c["start_time"]), 2), c.get("tags", {}).get("title") or "no name"] for c in found]


def timecode(path):
    found = re.search(r"\d\d:\d\d:\d\d[:;]\d\d+", ask(path, "-show_entries", "stream_tags=timecode:format_tags=timecode", "-of", "csv=p=0"))
    return found[0] if found else ""


def lengths(path):
    return [float(ask(path, "-select_streams", kind, "-show_entries", "stream=duration", "-of", "csv=p=0")) for kind in "va"]


@cache
def abilities():
    asked = ["ffmpeg", "-hide_banner"]
    return b"".join(subprocess.run([*asked, *about], capture_output=True).stdout for about in (["-filters"], ["-h", "filter=scale"])).decode(errors="replace")


@cache
def to_sdr():
    way = next((w for w in TO_SDR if w in abilities()), None)
    if not way:
        raise SystemExit("There is an HDR clip here, and this ffmpeg cannot read those. Install ffmpeg 8 or newer, then try again.")
    return f"setparams=color_primaries=bt2020:colorspace=bt2020nc,{TO_SDR[way]},format=yuv420p,"


def colour(clip):
    return to_sdr() if clip["hdr"] else "setparams=colorspace=bt709," if clip["untagged"] else ""


def opened(clip, start):
    return ["-noaccurate_seek", "-ss", str(start), "-i", clip["file"]]


def steady(clip, fps):
    return f"tpad=stop=-1:stop_mode=clone,fps={fps}:start_time=0,{colour(clip)}"


def frames(clip, start, end, fps, width):
    height = round(width * clip["height"] / clip["width"] / 2) * 2
    asked = ["ffmpeg", "-v", "error", *opened(clip, start), "-vf", f"{steady(clip, fps)}scale={width}:{height}:flags=area",
             "-frames:v", str(max(round((end - start) * fps), 1)), "-an", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"]
    size = width * height * 3
    with subprocess.Popen(asked, stdout=subprocess.PIPE, bufsize=size) as p:
        while len(raw := p.stdout.read(size)) == size:
            yield np.frombuffer(raw, np.uint8).reshape(height, width, 3)


def sound(clip, start, length, rate=RATE, channels=2):
    want = round(length * rate)
    if not clip["sound"]:
        return np.zeros((want, channels), np.float32)
    raw = ffmpeg("-ss", start, "-t", length, "-i", clip["file"], "-vn", "-af", "aresample=async=1:first_pts=0", "-ac", channels, "-ar", rate, "-f", "f32le", "-")
    got = np.frombuffer(raw, np.float32).reshape(-1, channels)[:want]
    return np.pad(got, ((0, want - len(got)), (0, 0)))


def blocks(clip, seconds, rate):
    asked = ["ffmpeg", "-v", "error", "-t", str(clip["duration"]), "-i", clip["file"], "-vn", "-af", "aresample=async=1:first_pts=0",
             "-ac", "1", "-ar", str(rate), "-f", "f32le", "-"]
    with tempfile.TemporaryFile() as said, subprocess.Popen(asked, stdout=subprocess.PIPE, stderr=said) as p:
        while raw := p.stdout.read(seconds * rate * 4):
            yield np.frombuffer(raw, np.float32)
        if p.wait():
            said.seek(0)
            raise RuntimeError(said.read().decode(errors="replace").strip()[-800:])


def loudness(audio):
    asked = ["ffmpeg", "-hide_banner", "-nostats", "-f", "f32le", "-ar", str(RATE), "-ac", "2", "-i", "-",
             "-af", "ebur128=peak=true", "-f", "null", "-"]
    report = subprocess.run(asked, input=audio.tobytes(), capture_output=True).stderr.decode()
    summary = report[report.rindex("Summary:"):]
    return [float(re.search(rf"{k}:\s+(-?[\d.]+|-inf)", summary)[1]) for k in ("I", "Peak")]
