import json
import re

BRAND = {"handle": "", "mark": "", "mark_at": "top left", "closing": "", "bleep": [], "names": [], "hashtags": []}
BRIEF = {"campaign": "", "link": "", "platforms": ["tiktok", "reels", "shorts"], "seconds": [], "sources": [], "hashtags": [], "mentions": [],
         "say": [], "disclosure": "", "watermark": "", "watermark_at": "top right", "avoid": [], "per_1000_views": 0, "payout": [], "by_hand": []}
CAMERAS = *(whole * 1000 / 1001 for whole in (24, 30, 48, 60, 120, 240)), 24, 25, 30, 48, 50, 60, 100, 120, 240
BLANK = {"video": "", "moment": "", "title": "", "text": "", "hashtags": [], "cover": {"at": None, "title": ""}}


def stamp(seconds, comma=","):
    ms = round(seconds * 1000)
    return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02}{comma}{ms % 1000:03}"


def srt(lines, fps):
    return "\n".join(f"{i}\n{stamp(l['from'] / fps)} --> {stamp(l['to'] / fps)}\n{l['text']}\n" for i, l in enumerate(lines, 1))


def counted(clip):
    return min(CAMERAS, key=lambda rate: abs(rate - clip["fps"]))


def first(timecode, rate):
    if not timecode:
        return 0
    whole, (h, m, s, f) = round(rate), map(int, re.split("[:;]", timecode))
    minutes = h * 60 + m
    return (minutes * 60 + s) * whole + f - (whole // 15 * (minutes - minutes // 10) if ";" in timecode else 0)


def label(frame, rate, skips=False):
    whole = round(rate)
    if skips:
        skipped = whole // 15
        minute = whole * 60 - skipped
        tens, rest = divmod(frame, minute * 10 + skipped)
        frame += skipped * (9 * tens + max(rest - skipped, 0) // minute)
    s, f = divmod(frame, whole)
    return f"{s // 3600 % 24:02}:{s // 60 % 60:02}:{s % 60:02}{';' if skips else ':'}{f:02}"


def edl(name, parts, fps, clips):
    rate, skipping = fps // 2 if fps > 30 else fps, False
    lines = [f"TITLE: {name} {rate} fps", "FCM: NON-DROP FRAME", ""]
    for i, p in enumerate(parts, 1):
        clip = clips[p["clip"]]
        own, timecode = counted(clip), clip.get("timecode", "")
        skips = ";" in timecode and rate == 30
        source = round((first(timecode, own) + p["from"] * own) * rate / (own if ";" in timecode and not skips else round(own)))
        begin, end = (round(at * rate / fps) for at in (p["at"], p["at"] + p["frames"]))
        if begin == end:
            continue
        if skips != skipping:
            lines.append("FCM: DROP FRAME" if skips else "FCM: NON-DROP FRAME")
            skipping = skips
        lines += [f"{i:03}  AX       AA/V  C        {label(source, rate, skips)} {label(source + end - begin, rate, skips)} {label(begin, rate)} {label(end, rate)}",
                  f"* FROM CLIP NAME: {p['clip']}"]
    return "\n".join(lines) + "\n"


def kind(schema, **fields):
    return {"OTIO_SCHEMA": schema} | fields


def otio(name, parts, fps, clips, link):
    def span(start, long, rate):
        return kind("TimeRange.1", start_time=kind("RationalTime.1", value=start, rate=rate), duration=kind("RationalTime.1", value=long, rate=rate))

    def track(name, sort, cuts):
        return kind("Track.1", name=name, kind=sort, children=cuts, source_range=None, enabled=True, effects=[], markers=[], metadata={})

    def cut(p, long):
        clip, common = clips[p["clip"]], {"enabled": True, "effects": [], "markers": [], "metadata": {}}
        rate = counted(clip)
        begin = first(clip.get("timecode"), rate)
        media = kind("ExternalReference.1", name=p["clip"], target_url=link(clip["file"]), available_range=span(begin, round(clip["duration"] * rate), rate),
                     available_image_bounds=None, metadata={})
        shown = kind("Clip.2", name=p["clip"], source_range=span(begin + round(p["from"] * rate), long, rate), media_references={"DEFAULT_MEDIA": media},
                     active_media_reference_key="DEFAULT_MEDIA", **common)
        return shown, shown if clip["sound"] else kind("Gap.1", name="", source_range=span(0, long, rate), **common)

    cuts, placed = [], 0
    for p in parts:
        rate = counted(clips[p["clip"]])
        if long := round(((p["at"] + p["frames"]) / fps - placed) * rate):
            cuts.append(cut(p, long))
            placed += long / rate
    picture, sound = map(list, zip(*cuts))
    stack = kind("Stack.1", name="", children=[track("Video 1", "Video", picture), track("Audio 1", "Audio", sound)], source_range=None, enabled=True, effects=[], markers=[], metadata={})
    begin = kind("RationalTime.1", value=3600 * fps, rate=fps)
    return json.dumps(kind("Timeline.1", name=name, global_start_time=begin, tracks=stack, metadata={}), ensure_ascii=False, indent=1)


def trim(text, most):
    return text if len(text) <= most else text[:most + 1].rsplit(" ", 1)[0]


def filled(post, picks):
    opening = picks[0]["title"] or re.split(r"(?<=[.?!])\s", picks[0]["says"])[0]
    return post | {"title": post["title"] or opening, "text": post["text"] or opening}


def tags(words):
    return [f"#{w.lstrip('#')}" for w in words]


def has(text, wanted):
    return re.search(rf"(?<!\w){re.escape(wanted.lower())}(?!\w)", text.lower()) is not None


def opens(text, label):
    return re.match(rf"{re.escape(label)}(?!\w)", text, re.I) is not None


def written(p, post, brand, brief):
    limits, text = p["limits"], post["text"].strip()
    if brief["disclosure"] and not opens(text, brief["disclosure"]):
        text = f"{brief['disclosure']} {text}"
    text = " ".join([text, *(m for m in brief["mentions"] if not has(text, m))])
    wanted = {t.lower(): t for t in reversed(tags([*brief["hashtags"], *post["hashtags"], *brand["hashtags"]])) if not has(text, t)}
    room = limits["hashtags"] - len(re.findall(r"#\w", text))
    chosen = " ".join(list(wanted.values())[::-1][:max(room, 0)])
    return trim(post["title"], limits["title"]) if "title" in limits else "", "\n\n".join(filter(None, [text, chosen]))


def wording(p, title, text, brief, shown=""):
    limits, name, whole = p["limits"], p["name"], f"{title} {text} {shown}"
    found = [(len(text) <= limits["caption"], f"{name} text is {len(text)} characters, the most is {limits['caption']}"),
             (len(re.findall(r"#\w", text)) <= limits["hashtags"], f"{name} text has at most {limits['hashtags']} hashtags")]
    if brief["disclosure"]:
        found.append((opens(text, brief["disclosure"]), f"{name} text starts with {brief['disclosure']}"))
    found += [(has(text, w), f"{name} text has {w}") for w in [*tags(brief["hashtags"]), *brief["mentions"], *brief["say"]]]
    return found + [(not has(whole, w), f"{name} leaves out {w}") for w in brief["avoid"]]


def payout(brief):
    rate, span = brief["per_1000_views"], brief["payout"]
    if not rate or len(span) != 2:
        return ""
    least, most = (f"{-(-money * 1000 // rate):,.0f}" for money in span)
    return f"Pays {rate:g} per 1,000 views: the first payout ({span[0]:g}) needs {least} views, the most ({span[1]:g}) is reached at {most}."


def report(checked, by_hand):
    broken = [f"{video}: {line}" for video, lines in checked.items() for ok, line in lines if not ok]
    told = [f"fail: {'; '.join(broken)}" if broken else "pass"]
    for video, lines in checked.items():
        told += ["", f"## {video}", ""] + [f"- [{'x' if ok else ' '}] {line}" for ok, line in lines]
    if by_hand:
        told += ["", "## For a person to check", ""] + [f"- [ ] {line}" for line in by_hand]
    return "\n".join(told) + "\n"
