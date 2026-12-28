import re

BRAND = {"handle": "", "mark": "", "mark_at": "top left", "closing": "", "bleep": [], "names": [], "hashtags": []}
BRIEF = {"campaign": "", "link": "", "platforms": ["tiktok", "reels", "shorts"], "seconds": [], "sources": [], "hashtags": [], "mentions": [],
         "say": [], "disclosure": "", "watermark": "", "watermark_at": "top right", "avoid": [], "per_1000_views": 0, "payout": [], "by_hand": []}
BLANK = {"video": "", "moment": "", "title": "", "text": "", "hashtags": [], "cover": {"at": None, "title": ""}}


def stamp(seconds, comma=","):
    ms = round(seconds * 1000)
    return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02}{comma}{ms % 1000:03}"


def srt(lines, fps):
    return "\n".join(f"{i}\n{stamp(l['from'] / fps)} --> {stamp(l['to'] / fps)}\n{l['text']}\n" for i, l in enumerate(lines, 1))


def drift(fps):
    return 1000 / 1001 if abs(fps - round(fps) * 1000 / 1001) < 0.01 else 1


def edl(name, parts, fps, clips):
    def at(frame):
        s = frame // fps
        return f"{s // 3600:02}:{s // 60 % 60:02}:{s % 60:02}:{frame % fps:02}"
    lines = [f"TITLE: {name}", "FCM: NON-DROP FRAME", ""]
    for i, p in enumerate(parts, 1):
        source, long = round(p["from"] * fps * drift(clips[p["clip"]]["fps"])), p["frames"]
        lines += [f"{i:03}  AX       AA/V  C        {at(source)} {at(source + long)} {at(p['at'])} {at(p['at'] + long)}", f"* FROM CLIP NAME: {p['clip']}"]
    return "\n".join(lines) + "\n"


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
