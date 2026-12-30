import hashlib
import json
import mimetypes
import os
import re
import shutil
import subprocess
import sys
import threading
import webbrowser
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

from PIL import ImageFont

import clip
import disk
import preview

ROOT, RUNS = clip.ROOT, clip.RUNS
UPLOADS = clip.HOME / "uploads"
RECORDS = clip.HOME / "records.json"
ENGINE = [sys.executable, str(ROOT / "_tools" / "clip.py")]
PORT, PIECE = 8790, 2 << 20
CHOICES = "02_pick/picks.yaml", "style.yaml"
WATCHED = "run.yaml", *CHOICES, "05_post/check.md", "05_post/review.html"
STEPS = "watch", "pick", "frame", "render", "post"
TYPES = {".js": "text/javascript", ".webm": "video/webm", ".mkv": "video/x-matroska", ".mov": "video/mp4", ".srt": "text/plain; charset=utf-8"}


class Job:
    def __init__(self):
        self.lock, self.saving, self.process, self.reader, self.run, self.lines, self.stopped = threading.Lock(), threading.Lock(), None, None, "", [], False

    def start(self, asked, run=""):
        with self.lock:
            self.free()
            self.run, self.lines, self.stopped = run, [], False
            self.process = subprocess.Popen([*ENGINE, *asked], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8",
                                            errors="replace", env=os.environ | {"PYTHONIOENCODING": "utf-8", "PYTHONUNBUFFERED": "1"})
            self.reader = threading.Thread(target=self.listen, args=[self.process], daemon=True)
            self.reader.start()

    def free(self):
        if self.process and self.process.poll() is None:
            raise Refused(409, "Another job is still running. Wait for it, or stop it first.")

    def listen(self, process):
        for line in process.stdout:
            line = line.rstrip()
            if not self.run and re.match(r"runs[\\/]", line):
                self.run = re.split(r"[\\/]", line)[-1]
            elif line:
                self.lines.append(line)
        process.wait()

    def stop(self):
        if self.process and self.process.poll() is None:
            self.stopped = True
            self.process.terminate()

    def now(self):
        code = self.process.poll() if self.process else None
        if code is not None:
            self.reader.join(1)
        checked = bool(self.lines) and self.lines[-1].startswith("  fail:")
        lines = [line for line in self.lines[:-80] if line in STEPS] + self.lines[-80:]
        return {"running": bool(self.process) and code is None, "run": self.run, "lines": lines,
                "stopped": self.stopped, "failed": bool(code) and not self.stopped and not checked}


class Refused(Exception):
    pass


job, recording = Job(), threading.Lock()


def inside(folder, *parts):
    path = folder.joinpath(*parts).resolve()
    if not path.is_relative_to(folder.resolve()) or path == folder.resolve():
        raise Refused(404, "Not found")
    return path


def rendered(run, name):
    return max((f.stat().st_mtime_ns for f in (run / "04_render" / name).glob("*.mp4")), default=0)


def whole(run, name):
    return 0 < rendered(run, name) <= (run / "05_post" / "review.html").stat().st_mtime_ns


def stamp(run):
    return hashlib.sha1(repr([(run / f).read_bytes() if (run / f).exists() else b"" for f in CHOICES]).encode()).hexdigest()


def blank(run):
    return {"name": run.name, "shape": "", "clips": [], "videos": [], "by_hand": [], "handle": "yourname", "check": "", "made": run.stat().st_ctime, "picks": [], "runners_up": [],
            "layouts": clip.frame.LAYOUTS, "style": {"font": "", "background": "", "titles": False}, "stamp": "", "broken": ""}


def told(run):
    picks, page, check = run / "02_pick" / "picks.yaml", run / "05_post" / "review.html", run / "05_post" / "check.md"
    about, found = clip.read(run / "run.yaml"), re.search(r"^const run = (.*)$", page.read_text("utf-8"), re.M) if page.exists() else None
    shown = json.loads(found[1]) if found else {"videos": [], "by_hand": []}
    moments = clip.read(picks, typed=True) if picks.exists() else {}
    videos = [v | {"moment": clip.moment(v["name"], v.get("picks")), "whole": whole(run, v["name"]), "made": rendered(run, v["name"]) // 10 ** 6} for v in shown["videos"]]
    return blank(run) | {"shape": about["shape"], "clips": [Path(c).name for c in about["clips"]], "videos": videos, "by_hand": shown["by_hand"], "handle": shown.get("handle") or "yourname",
                         "check": check.read_text("utf-8").splitlines()[0] if check.exists() else "",
                         "picks": moments.get("picks") or [], "runners_up": moments.get("runners_up") or [], "style": clip.style(run), "stamp": stamp(run)}


def readable(run):
    try:
        return told(run)
    except SystemExit as no:
        return blank(run) | {"broken": str(no)}
    except Exception as no:
        return blank(run) | {"broken": f"A file in its folder cannot be read. {type(no).__name__}: {no}"}


def runs():
    return sorted(map(readable, disk.runs(RUNS)), key=lambda r: -r["made"])


def changed():
    seen = []
    for run in disk.runs(RUNS):
        page = run / "05_post" / "review.html"
        half = [f.name for f in (run / "04_render").glob("*") if page.exists() and not whole(run, f.name)]
        seen.append((run.name, [(run / f).stat().st_mtime_ns if (run / f).exists() else 0 for f in WATCHED], half))
    return hashlib.sha1(repr(sorted(seen)).encode()).hexdigest()


def begin(asked):
    shape = "clips" if asked.get("shape") == "clips" else "reel"
    folder = inside(UPLOADS, asked["upload"]) if asked.get("upload") else Path(str(asked.get("folder", "")).strip().strip('"'))
    if not asked.get("folder") and not asked.get("upload") or not folder.exists():
        raise Refused(400, f"There is nothing at {asked.get('folder') or 'that place'}. Check the path.")
    job.start([str(folder), "--shape", shape])


def change(name, asked):
    run = inside(RUNS, name)
    with job.saving:
        job.free()
        if asked.get("stamp") not in (None, stamp(run)):
            raise Refused(409, "This video was changed somewhere else while you were editing it. Nothing was written over.")
        if asked.get("style"):
            style = look(asked)
            try:
                clip.looks(style)
            except SystemExit as no:
                raise Refused(400, str(no).removeprefix("style.yaml: "))
            for file in [run / "style.yaml"] + [clip.STYLE] * bool(asked.get("keep")):
                clip.write(file, style, clip.STYLE_NOTE)
        picks = shown(name, preview.kept, asked["picks"])
        clip.write(run / "02_pick" / "picks.yaml", {"picks": picks, "runners_up": asked["runners_up"]}, clip.PICKS_NOTE)
        job.start([str(run)], name)


def shown(name, act, *asked):
    run = inside(RUNS, name)
    try:
        return act(run, *asked)
    except SystemExit as no:
        raise Refused(400, str(no).removeprefix("style.yaml: "))


def records():
    raw = RECORDS.read_bytes() if RECORDS.exists() else b""
    try:
        return {"version": hashlib.sha1(raw).hexdigest() if raw else "", "records": json.loads(raw) if raw else None}
    except ValueError:
        raise Refused(500, f"{RECORDS} cannot be read. Put it right, or move it away to start anew.")


def record(asked):
    if not isinstance(asked.get("records"), dict):
        raise Refused(400, "Those are not records.")
    with recording:
        if asked.get("version") != records()["version"]:
            raise Refused(409, "Something else was saved in the meantime.")
        RECORDS.parent.mkdir(parents=True, exist_ok=True)
        fresh = RECORDS.with_suffix(".new")
        with fresh.open("w", encoding="utf-8") as file:
            json.dump(asked["records"], file, ensure_ascii=False, indent=1)
            file.flush()
            os.fsync(file.fileno())
        fresh.replace(RECORDS)
        return {"version": records()["version"]}


@contextmanager
def alone():
    with job.saving, job.lock:
        job.free()
        try:
            yield
        except PermissionError:
            raise Refused(409, "One of its files is open in another program. Close it there and try again. Nothing was deleted.")


def delete(name):
    run = inside(RUNS, name)
    if not (run / "run.yaml").exists():
        raise Refused(404, "There is no such video any more.")
    with alone():
        disk.delete(run, RUNS, UPLOADS)
        preview.forget(run)


def unload(asked):
    with alone():
        batch = next((b for b in disk.spare(RUNS, UPLOADS) if b.name == asked.get("name")), None)
        if not batch:
            raise Refused(404, "That recording is not there any more, or a video uses it.")
        disk.remove(batch)


def tidy():
    with alone():
        disk.tidy(RUNS)


def look(asked):
    style = asked.get("style") or {}
    return {"font": style.get("font", ""), "background": style.get("background", ""), "titles": bool(style.get("titles"))}


def frame(name, asked):
    if job.now()["running"]:
        raise Refused(409, "Another job is still running. The crop is worked out after it.")
    shown(name, preview.framed, asked["pick"])


def fonts():
    return sorted(f.name for f in clip.FONTS.iterdir() if f.suffix.lower() in (".ttf", ".otf")) if clip.FONTS.exists() else []


class Studio(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *_):
        pass

    def answer(self, data, status=200):
        body = json.dumps(data, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", len(body))
        self.end_headers()
        self.wfile.write(body)

    def picture(self, data):
        if not data:
            raise Refused(404, "Not found")
        self.send_response(200)
        self.send_header("Content-Type", "image/png")
        self.send_header("Content-Length", len(data))
        self.send_header("Cache-Control", "max-age=86400, immutable")
        self.end_headers()
        self.wfile.write(data)

    def give(self, path):
        if not path.is_file():
            raise Refused(404, "Not found")
        size, asked = path.stat().st_size, re.match(r"bytes=(\d+)-(\d*)", self.headers.get("Range", ""))
        first, last = (int(asked[1]), min(int(asked[2] or int(asked[1]) + PIECE - 1), size - 1)) if asked else (0, size - 1)
        self.send_response(206 if asked else 200)
        self.send_header("Content-Type", TYPES.get(path.suffix.lower()) or mimetypes.guess_type(path.name)[0] or "application/octet-stream")
        self.send_header("Content-Length", max(last - first + 1, 0))
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Cache-Control", "no-cache")
        if asked:
            self.send_header("Content-Range", f"bytes {first}-{last}/{size}")
        self.end_headers()
        with path.open("rb") as file:
            file.seek(first)
            left = last - first + 1
            while left > 0 and (part := file.read(min(left, 1 << 20))):
                self.wfile.write(part)
                left -= len(part)

    def handle_one(self, act):
        try:
            if self.headers.get("Host", "").split(":")[0] not in ("127.0.0.1", "localhost"):
                raise Refused(403, "Only this computer may use it")
            if self.command != "GET" and self.headers.get("X-Studio") != "1":
                raise Refused(403, "Only its own page may use it")
            act([p for p in unquote(urlsplit(self.path).path).split("/") if p])
        except Refused as no:
            self.close_connection = True
            self.answer({"error": no.args[1]}, no.args[0])
        except ConnectionError:
            self.close_connection = True
        except (Exception, SystemExit) as no:
            self.close_connection = True
            self.answer({"error": f"The studio could not do that. {no or type(no).__name__}"}, 500)

    def do_GET(self):
        self.handle_one(self.read)

    def do_POST(self):
        self.handle_one(self.act)

    def do_PUT(self):
        self.handle_one(self.keep)

    def read(self, parts):
        match parts:
            case ["api", "runs"]:
                self.answer(runs())
            case ["api", "now"]:
                self.answer(job.now() | {"changed": changed()})
            case ["api", "job"]:
                self.answer(job.now())
            case ["api", "fonts"]:
                self.answer(fonts())
            case ["api", "disk"]:
                self.answer(disk.told(RUNS, UPLOADS))
            case ["api", "records"]:
                with recording:
                    told = records()
                self.answer(told)
            case ["api", "agent"]:
                self.answer({"command": sys.executable, "script": str(ROOT / "_tools" / "agent.py")})
            case ["api", "runs", name, "said"]:
                self.answer(shown(name, preview.said))
            case ["words", name]:
                self.picture(preview.words(name.removesuffix(".png")))
            case ["run", name, *rest]:
                self.give(inside(inside(RUNS, name), *rest))
            case ["source", name, wanted]:
                self.give(next((Path(c) for c in clip.read(inside(RUNS, name, "run.yaml"))["clips"] if Path(c).name == wanted), Path("nothing")))
            case ["fonts", *rest]:
                self.give(inside(ROOT / "_shared" / "fonts", *rest))
            case _:
                self.give(inside(ROOT / "studio", *(parts or ["index.html"])))

    def act(self, parts):
        asked = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or "{}")
        match parts:
            case ["api", "runs"]:
                begin(asked)
            case ["api", "runs", name, "picks"]:
                change(name, asked)
            case ["api", "runs", name, "delete"]:
                delete(name)
            case ["api", "disk", "tidy"]:
                tidy()
            case ["api", "disk", "spare"]:
                unload(asked)
            case ["api", "runs", name, "plan"]:
                return self.answer(shown(name, preview.plan, asked["picks"], look(asked), asked.get("only")))
            case ["api", "runs", name, "frame"]:
                frame(name, asked)
            case ["api", "records"]:
                return self.answer(record(asked))
            case ["api", "job", "stop"]:
                job.stop()
            case _:
                raise Refused(404, "Not found")
        self.answer(job.now())

    def keep(self, parts):
        match parts:
            case ["api", "upload", batch, name]:
                path = inside(inside(UPLOADS, batch), name)
            case ["api", "fonts", name] if name.lower().endswith((".ttf", ".otf")):
                path = inside(clip.FONTS, name)
            case ["api", "fonts", _]:
                raise Refused(400, "Choose a .ttf or .otf file. Unpack a downloaded .zip first.")
            case _:
                raise Refused(404, "Not found")
        path.parent.mkdir(parents=True, exist_ok=True)
        left = int(self.headers.get("Content-Length", 0))
        if left > shutil.disk_usage(path.parent).free:
            raise Refused(507, "There is not enough space on this computer for that clip.")
        with path.open("wb") as file:
            while left and (part := self.rfile.read(min(left, 1 << 20))):
                file.write(part)
                left -= len(part)
        if parts[1] == "fonts":
            try:
                ImageFont.truetype(path, 74)
            except OSError:
                path.unlink()
                raise Refused(400, f"{path.name} is not a font this can use")
        self.answer({"kept": path.name})


class Server(ThreadingHTTPServer):
    allow_reuse_address = os.name != "nt"
    daemon_threads = True

    def handle_error(self, request, client_address):
        if not isinstance(sys.exc_info()[1], ConnectionError):
            super().handle_error(request, client_address)


def serve(port):
    return Server(("127.0.0.1", port), Studio)


def main():
    try:
        server = serve(PORT)
    except OSError:
        webbrowser.open(f"http://localhost:{PORT}")
        raise SystemExit("Studio was open already, so here it is again.")
    print(f"Studio is open at http://localhost:{PORT}. Close this window to stop it.")
    if "--quiet" not in sys.argv:
        webbrowser.open(f"http://localhost:{PORT}")
    server.serve_forever()


if __name__ == "__main__":
    main()
