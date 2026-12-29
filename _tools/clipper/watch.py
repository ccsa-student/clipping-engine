import json
import os
import re
import socket
import subprocess
import sys
import tempfile
from collections import namedtuple
from functools import cache
from pathlib import Path

import numpy as np

from . import media

HOME = Path.home() / ".clipping-engine" / "models"
HOP = 0.05
PUNCTUATED = "Hello, everyone. Shall we begin? Yes, let's go!"
Word = namedtuple("Word", "text start end sure")


def whole_words(parts):
    words = []
    for text, start, end, sure in parts:
        mark = not re.search(r"\w", text)
        if words and (mark or text[:1] != " "):
            if text[:1] != " ":
                last = words[-1]
                words[-1] = Word(last.text + text, last.start, end, last.sure if mark else min(last.sure, sure))
        elif not mark:
            words.append(Word(text.strip(), start, end, sure))
    return words


def settled(word, level):
    first = round(word.start / HOP)
    said = np.array(level[first:round(word.end / HOP) + 1])
    if word.end - word.start < 0.3 + 0.05 * len(word.text) or not len(said):
        return word
    hush = said < said.max() - 15
    before, tail = hush[:said.argmax()], hush[::-1].argmin()
    pauses = np.flatnonzero(before[2:] & before[1:-1] & before[:-2])
    return word._replace(start=(first + pauses[-1] + 3) * HOP if len(pauses) else word.start,
                         end=(first + len(said) - tail) * HOP if tail >= 8 else word.end)


def levels(audio, rate=16000):
    hop = round(rate * HOP)
    blocks = audio[:len(audio) // hop * hop].reshape(-1, hop)
    return np.rint(20 * np.log10(np.sqrt((blocks ** 2).mean(1)) + 1e-5)).astype(int).tolist()


def motion(clip):
    printed = media.ffmpeg("-t", clip["duration"], "-i", clip["file"], "-an", "-vf", "fps=2,scale=160:-2,scdet=t=100,metadata=print:file=-",
                           "-f", "null", "-").decode()
    return [float(v) for v in re.findall(r"scd\.mafd=([\d.]+)", printed)]


def has_card():
    for folder in Path(sys.prefix).glob("Lib/site-packages/nvidia/*/bin"):
        os.environ["PATH"] = f"{folder}{os.pathsep}{os.environ['PATH']}"
    import ctranslate2
    return ctranslate2.get_cuda_device_count() > 0


@cache
def load(model, device, kind):
    os.environ["HF_HUB_DISABLE_SYMLINKS_WARNING"] = "1"
    from faster_whisper import WhisperModel
    return WhisperModel(model, device=device, compute_type=kind, download_root=str(HOME / "whisper"))


def faster_whisper(audio, prompt, *setup):
    found, info = load(*setup).transcribe(audio, word_timestamps=True, vad_filter=True, initial_prompt=prompt)
    return [(w.word, w.start, w.end, w.probability) for s in found for w in s.words], info.language


def openwhispr():
    homes = [Path(os.environ.get("LOCALAPPDATA", "")) / "Programs/OpenWhispr/resources/bin",
             Path("/Applications/OpenWhispr.app/Contents/Resources/bin")]
    servers = [s for h in homes for s in h.glob("whisper-server-*")]
    folders = [Path.home() / ".cache/openwhispr/whisper-models", HOME / "whisper-cpp"]
    models = [m for size in ("small", "base", "medium", "turbo", "tiny") for f in folders for m in f.glob(f"ggml-{size}*.bin")]
    return (servers[0], models[0]) if servers and models else None


def dictate(server, model, audio, prompt):
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    size = re.sub(r"-q\d.*", "", model.stem[5:]).replace("-", ".")
    with tempfile.TemporaryDirectory() as folder:
        wav = Path(folder) / "speech.wav"
        media.ffmpeg("-f", "f32le", "-ar", 16000, "-ac", 1, "-i", "-", wav, feed=audio.tobytes())
        running = subprocess.Popen([server, "--model", model, "--host", "127.0.0.1", "--port", str(port), "--language", "auto",
                                    "--threads", str(os.cpu_count()), "-dtw", size, "-nfa"],
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            asked = ["curl", "-sS", "--retry", "60", "--retry-connrefused", "--retry-delay", "1", "-F", f"file=@{wav}",
                     "-F", "response_format=verbose_json", "-F", "temperature=0", "--form-string", f"prompt={prompt}", f"http://127.0.0.1:{port}/inference"]
            answer = json.loads(subprocess.run(asked, capture_output=True, check=True).stdout)
        finally:
            running.kill()
            running.wait()
    return dictated(answer), answer["language"]


def dictated(answer):
    parts, before = [], 0
    for token in (t for s in answer["segments"] for t in s["words"]):
        now = token["t_dtw"] / 100
        parts.append((token["word"], before, now if re.search(r"\w", token["word"]) or not parts else parts[-1][2], token["probability"]))
        before = now
    return parts


def listen(audio, prompt):
    if has_card():
        try:
            return faster_whisper(audio, prompt, "large-v3-turbo", "cuda", "int8")
        except (RuntimeError, ValueError) as reason:
            print(f"  the graphics card cannot be used here, so this takes longer ({reason})")
    if found := openwhispr():
        return dictate(*found, audio, prompt)
    return faster_whisper(audio, prompt, "small", "cpu", "int8")


def watch(path, names=()):
    clip = media.probe(path)
    audio = media.sound(clip, 0, clip["duration"], 16000, 1)[:, 0]
    parts, language = listen(audio, " ".join([PUNCTUATED, *names])) if clip["sound"] else ([], "")
    level = levels(audio)
    words = [w._replace(start=round(w.start, 2), end=round(w.end, 2), sure=round(w.sure, 2)) for w in (settled(w, level) for w in whole_words(parts))]
    quiet = sum(w.end - w.start for w in words) < 0.15 * clip["duration"]
    return clip | {"language": language, "words": words, "level": level, "motion": motion(clip) if quiet else [], "chapters": media.chapters(path)}
