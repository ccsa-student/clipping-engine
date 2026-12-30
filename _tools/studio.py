import json
import mimetypes
import os
import re
import shutil
import subprocess
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qsl, unquote, urlsplit

from PIL import ImageFont

import accounts
import clip

ROOT, RUNS = clip.ROOT, clip.RUNS
UPLOADS = clip.HOME / "uploads"
ENGINE = [sys.executable, str(ROOT / "_tools" / "clip.py")]
PORT = 8790
TYPES = {".js": "text/javascript", ".webm": "video/webm", ".mkv": "video/x-matroska", ".mov": "video/mp4", ".srt": "text/plain; charset=utf-8"}


class Job:
    def __init__(self):
        self.lock, self.process, self.run, self.lines, self.stopped = threading.Lock(), None, "", [], False

    def start(self, asked, run=""):
        with self.lock:
            if self.process and self.process.poll() is None:
                raise Refused(409, "Another job is still running. Wait for it, or stop it first.")
            self.run, self.lines, self.stopped = run, [], False
            self.process = subprocess.Popen([*ENGINE, *asked], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8",
                                            errors="replace", env=os.environ | {"PYTHONIOENCODING": "utf-8", "PYTHONUNBUFFERED": "1"})
            threading.Thread(target=self.listen, args=[self.process], daemon=True).start()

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
        return {"running": bool(self.process) and code is None, "run": self.run, "lines": self.lines[-80:],
                "stopped": self.stopped, "failed": bool(code) and not self.stopped}


class Refused(Exception):
    pass


job, came_from = Job(), {}


def inside(folder, *parts):
    path = folder.joinpath(*parts).resolve()
    if not path.is_relative_to(folder.resolve()) or path == folder.resolve():
        raise Refused(404, "Not found")
    return path


def told(run):
    picks, page, check = run / "02_pick" / "picks.yaml", run / "05_post" / "review.html", run / "05_post" / "check.md"
    about, found = clip.read(run / "run.yaml"), re.search(r"^const run = (.*)$", page.read_text("utf-8"), re.M) if page.exists() else None
    shown = json.loads(found[1]) if found else {"videos": [], "by_hand": []}
    moments = clip.read(picks, typed=True) if picks.exists() else {}
    return {"name": run.name, "shape": about["shape"], "clips": [Path(c).name for c in about["clips"]], "videos": shown["videos"], "by_hand": shown["by_hand"],
            "check": check.read_text("utf-8").splitlines()[0] if check.exists() else "", "made": run.stat().st_ctime,
            "picks": moments.get("picks") or [], "runners_up": moments.get("runners_up") or [], "layouts": clip.frame.LAYOUTS, "style": clip.style(run)}


def runs():
    return sorted((told(r) for r in RUNS.iterdir() if (r / "run.yaml").exists()), key=lambda r: -r["made"]) if RUNS.exists() else []


def begin(asked):
    shape = "clips" if asked.get("shape") == "clips" else "reel"
    folder = inside(UPLOADS, asked["upload"]) if asked.get("upload") else Path(str(asked.get("folder", "")).strip().strip('"'))
    if not asked.get("folder") and not asked.get("upload") or not folder.exists():
        raise Refused(400, f"There is nothing at {asked.get('folder') or 'that place'}. Check the path.")
    job.start([str(folder), "--shape", shape])


def change(name, asked):
    run = inside(RUNS, name)
    if job.now()["running"]:
        raise Refused(409, "Another job is still running. Wait for it, or stop it first.")
    if style := asked.get("style"):
        style = {"font": style.get("font", ""), "background": style.get("background", ""), "titles": bool(style.get("titles"))}
        try:
            clip.looks(style)
        except SystemExit as no:
            raise Refused(400, str(no).removeprefix("style.yaml: "))
        for file in [run / "style.yaml"] + [clip.STYLE] * bool(asked.get("keep")):
            clip.write(file, style, clip.STYLE_NOTE)
    clip.write(run / "02_pick" / "picks.yaml", {k: asked[k] for k in ("picks", "runners_up")}, clip.PICKS_NOTE)
    job.start([str(run)], name)


def account(app, act, asked, home):
    if app not in accounts.APPS:
        raise Refused(404, "Not found")
    if act == "leave":
        accounts.leave(app)
        return {}
    if act == "connect":
        if not asked.get("secret", "").strip() or app != "reels" and not asked.get("id", "").strip():
            raise Refused(400, "Fill in every field first.")
        came_from[app] = home
        accounts.said(app, "")
        if go := accounts.begin(app, asked, f"http://127.0.0.1:{home.partition(':')[2]}"):
            return {"go": go}
    accounts.busy.add(app)
    threading.Thread(target=accounts.refresh, args=[app], daemon=True).start()
    return {}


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

    def give(self, path):
        if not path.is_file():
            raise Refused(404, "Not found")
        size, asked = path.stat().st_size, re.match(r"bytes=(\d+)-(\d*)", self.headers.get("Range", ""))
        first, last = (int(asked[1]), min(int(asked[2] or size - 1), size - 1)) if asked else (0, size - 1)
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
        except accounts.Failed as no:
            self.answer({"error": str(no)}, 502)
        except ConnectionError:
            self.close_connection = True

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
            case ["api", "job"]:
                self.answer(job.now())
            case ["api", "stats"]:
                self.answer(accounts.state())
            case ["api", "stats", app, name]:
                self.answer(accounts.one(app, name))
            case ["api", "fonts"]:
                self.answer(fonts())
            case ["api", "agent"]:
                self.answer({"command": sys.executable, "script": str(ROOT / "_tools" / "agent.py")})
            case ["connected", app]:
                self.signed_in(app)
            case ["own-font", name]:
                self.give(inside(clip.FONTS, name))
            case ["run", name, *rest]:
                self.give(inside(inside(RUNS, name), *rest))
            case ["source", name, wanted]:
                self.give(next((Path(c) for c in clip.read(inside(RUNS, name, "run.yaml"))["clips"] if Path(c).name == wanted), Path("nothing")))
            case ["fonts", *rest]:
                self.give(inside(ROOT / "_shared" / "fonts", *rest))
            case _:
                self.give(inside(ROOT / "studio", *(parts or ["index.html"])))

    def signed_in(self, app):
        try:
            accounts.finish(app, dict(parse_qsl(urlsplit(self.path).query)))
            account(app, "refresh", {}, "")
        except accounts.Failed as no:
            accounts.said(app, str(no))
        self.send_response(302)
        self.send_header("Location", f"http://{came_from.get(app) or self.headers['Host']}/#/analytics/{app}")
        self.send_header("Content-Length", 0)
        self.end_headers()

    def act(self, parts):
        asked = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or "{}")
        match parts:
            case ["api", "runs"]:
                begin(asked)
            case ["api", "runs", name, "picks"]:
                change(name, asked)
            case ["api", "job", "stop"]:
                job.stop()
            case ["api", "accounts", app, act]:
                return self.answer(account(app, act, asked, self.headers["Host"]))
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


def serve(port):
    return Server(("127.0.0.1", port), Studio)


def main():
    try:
        server = serve(PORT)
    except OSError:
        webbrowser.open(f"http://localhost:{PORT}")
        raise SystemExit("Studio was open already, so here it is again.")
    threading.Thread(target=accounts.stay_fresh, daemon=True).start()
    print(f"Studio is open at http://localhost:{PORT}. Close this window to stop it.")
    if "--quiet" not in sys.argv:
        webbrowser.open(f"http://localhost:{PORT}")
    server.serve_forever()


if __name__ == "__main__":
    main()
