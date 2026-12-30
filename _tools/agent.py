import json
import threading
from pathlib import Path
from typing import Literal, NotRequired, TypedDict
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations

import accounts
import clip
import studio

App = Literal["tiktok", "reels", "shorts"]
READS, CHANGES = ToolAnnotations(read_only_hint=True), ToolAnnotations(read_only_hint=False, destructive_hint=False)
server = MCPServer("clipping-engine", instructions="Turns long recordings on this computer into vertical videos for TikTok, Reels and Shorts, and reads how posted ones did. "
                   "make_videos starts the work and returns at once: call progress until it is done. The engine picks by loudness and wording, so read_videos and choose_moments when judgement would pick better. "
                   "Nothing here posts anything: the person does that.")
own = []


class Moment(TypedDict):
    clip: str
    start: float
    end: float
    title: NotRequired[str]
    says: NotRequired[str]
    layout: NotRequired[str]


def start():
    own.append(studio.serve(studio.PORT))
    threading.Thread(target=own[-1].serve_forever, daemon=True).start()
    threading.Thread(target=accounts.stay_fresh, daemon=True).start()


def stop():
    while own:
        server = own.pop()
        server.shutdown()
        server.server_close()


def ask(path, body=None):
    asked = Request(f"http://127.0.0.1:{studio.PORT}/api/{path}", json.dumps(body).encode() if body is not None else None, {"X-Studio": "1"})
    try:
        with urlopen(asked) as got:
            return json.load(got)
    except HTTPError as e:
        raise ToolError(json.loads(e.read())["error"])
    except URLError:
        start()
        return ask(path, body)


def found(name):
    run = next((r for r in ask("runs") if r["name"] == name), None)
    if not run:
        raise ToolError(f"There is no {name}. list_videos has the names.")
    return run


def brief(run):
    made = clip.RUNS / run["name"] / "04_render"
    files = {v["name"]: {p["name"]: str(made / v["name"] / f"{p['file']}.mp4") for p in v["posts"]} for v in run["videos"]}
    return {k: run[k] for k in ("name", "shape", "clips", "check", "style")} | {"files": files}


@server.tool(annotations=CHANGES)
def make_videos(path: str, shape: Literal["reel", "clips"] = "reel") -> dict:
    """Make vertical videos from a video file or a folder of them on this computer. reel: one video of the best moments. clips: one video per moment. Takes minutes and returns at once."""
    return ask("runs", {"folder": path, "shape": shape})


@server.tool(annotations=READS)
def progress() -> dict:
    """What the engine is doing now, and how the last job ended."""
    return ask("job")


@server.tool(annotations=READS)
def list_videos() -> list[dict]:
    """Everything made so far, newest first, with where the finished files are."""
    return [brief(r) for r in ask("runs")]


@server.tool(annotations=READS)
def read_videos(name: str) -> dict:
    """One entry of list_videos in full: chosen moments, moments nearly chosen, everything said in the recordings with times, post text, checks, and the fonts and layouts there are to choose from."""
    run = found(name)
    said = {f.name.removesuffix(".txt"): f.read_text("utf-8") for f in sorted((studio.RUNS / name / "01_watch").glob("*.txt"))}
    return brief(run) | {"moments": run["picks"], "nearly": run["runners_up"], "said": said, "posts": {v["name"]: v["posts"] for v in run["videos"]},
                         "to_fix": [line for v in run["videos"] for ok, line in v["checks"] if not ok], "to_look_at": run["by_hand"], "fonts": ask("fonts"), "layouts": run["layouts"]}


@server.tool(annotations=CHANGES)
def choose_moments(name: str, moments: list[Moment]) -> dict:
    """Replace the chosen moments, in the order they should play, and make the videos again. start and end are seconds into the clip. title: words on top for the first seconds. says: the captions, left out to use what was heard. Moments left out stay available as nearly chosen."""
    run, kept = found(name), {(m["clip"], m["start"], m["end"]) for m in moments}
    known = {(p["clip"], p["start"], p["end"]): p for p in run["picks"] + run["runners_up"]}
    picks = [known.get((m["clip"], m["start"], m["end"]), {}) | m for m in moments]
    return ask(f"runs/{quote(name)}/picks", {"picks": picks, "runners_up": [p for k, p in known.items() if k not in kept]})


@server.tool(annotations=CHANGES)
def style_captions(name: str, font: str = "", background: str = "", font_on_titles: bool = False, keep_for_new_videos: bool = False) -> dict:
    """Change how captions look and make the videos again. font: one of the names in read_videos. background: a colour such as #ffe14a. Left blank, each app's own look is used."""
    run = found(name)
    return ask(f"runs/{quote(name)}/picks", {"picks": run["picks"], "runners_up": run["runners_up"], "keep": keep_for_new_videos, "style": {"font": font, "background": background, "titles": font_on_titles}})


@server.tool(annotations=READS)
def best_clips(app: App | None = None, count: int = 5) -> list[dict]:
    """The posted clips with the most views, from the accounts connected in the studio. times: views against the median clip in the same app."""
    return accounts.best(app or "", count)


@server.tool(annotations=READS)
def clip_analytics(app: App, id: str) -> dict:
    """One posted clip: its numbers, views per day, and for YouTube the percentage still watching at each hundredth of it."""
    video = next((v for v in accounts.best(app, 10 ** 6) if v["id"] == id), {})
    try:
        return video | accounts.one(app, id)
    except accounts.Failed as e:
        raise ToolError(str(e))


if __name__ == "__main__":
    server.run()
