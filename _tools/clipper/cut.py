import difflib
import re
from collections import Counter
from fnmatch import fnmatch

import numpy as np

from .look import beside, split, wrap
from .pick import pieces, struck
from .watch import Word

RATES = 24, 25, 30, 50, 60
PUNCH = 1.08
PHRASE = 34
TITLE = 3.5
CLOSING = 2.5
BLEEP = 0.15


def rate(picks, clips):
    seconds = Counter()
    for p in picks:
        seconds[min(RATES, key=lambda r: abs(r - clips[p["clip"]]["fps"]))] += p["end"] - p["start"]
    return seconds.most_common(1)[0][0]


def span(pick):
    return pick["start"], pick["end"], pick.get("without") or []


def closer(shot):
    x, y, w, h = shot["crops"][0]
    right, down = 0.5 * w * (1 - 1 / PUNCH), 0.4 * h * (1 - 1 / PUNCH)
    return shot | {"crops": [[round(x + right), round(y + down), round(w / PUNCH), round(h / PUNCH)]],
                   "moves": [[t, round(at + right)] for t, at in shot["moves"]]}


def timeline(picks, frames, clips, fps):
    parts, at = [], 0
    for i, (pick, shots) in enumerate(zip(picks, frames)):
        for j, (start, end) in enumerate(pieces(clips[pick["clip"]], *span(pick))):
            first = [s for s in shots if s["at"] <= start + 0.01][-1]
            later = [s for s in shots if start + 0.01 < s["at"] < end]
            marks = [0] + [round((s["at"] - start) * fps) for s in later] + [round((end - start) * fps)]
            for shot, a, b in zip([first] + later, marks, marks[1:]):
                if j % 2 and shot["layout"] == "full" and shot["faces"] == 1:
                    shot = closer(shot)
                parts.append(shot | {"pick": i, "clip": pick["clip"], "from": start + a / fps, "frames": b - a, "at": at + a})
            at += marks[-1]
    return parts


def plain(text):
    return re.sub(r"[^\w']", "", text.lower())


def places(words, says):
    said, wanted = [plain(w.text) for w in words], [plain(t) for t in str(says or "").split()]
    return [(i, i + len(wanted) - 1) for i in range(len(said)) if wanted and said[i:i + len(wanted)] == wanted]


def aligned(words, says):
    return difflib.SequenceMatcher(None, [plain(w.text) for w in words], [plain(t) for t in says.split()], autojunk=False)


def changed(words, says):
    return len(words) + len(says.split()) - 2 * sum(b.size for b in aligned(words, says).get_matching_blocks())


def retell(words, says):
    wanted, told, match = says.split(), [], aligned(words, says)
    for kind, a, b, c, d in match.get_opcodes():
        if kind == "equal":
            told += [w._replace(text=t) for w, t in zip(words[a:b], wanted[c:d])]
        elif kind == "replace":
            edges = np.linspace(words[a].start, words[b - 1].end, d - c + 1).tolist()
            told += [Word(t, s, e, 1) for t, s, e in zip(wanted[c:d], edges, edges[1:])]
        elif kind == "insert" and told:
            told[-1] = told[-1]._replace(text="\u00a0".join([told[-1].text, *wanted[c:d]]))
        elif kind == "insert":
            told.append(Word("\u00a0".join(wanted[c:d]), words[0].start, words[0].start, 1))
    return told


def bleep(words, banned):
    def rude(text):
        return any(fnmatch(plain(text), b.lower()) for b in banned)

    def star(text):
        return re.sub(r"\w+", lambda m: m[0][0] + "*" * (len(m[0]) - 1), text) if rude(text) else text
    parts = [w.text.split("\u00a0") for w in words]
    return [w._replace(text="\u00a0".join(map(star, p))) for w, p in zip(words, parts)], [(w.start, w.end) for w, p in zip(words, parts) if any(map(rude, p))]


def starred(text, banned):
    return " ".join(w.text for w in bleep([Word(t, 0, 0, 1) for t in text.split()], banned)[0])


def runs(words):
    found = [[]]
    for i, w in enumerate(words):
        now = found[-1]
        if now:
            gap, last = w.start - now[-1].end, now[-1].text[-1]
            comma = last in ",;:" and len(now) > 2 and i < len(words) - 2
            if last in ".?!…" or gap > 0.6 or len(now) > 1 and gap > 0.22 or comma:
                found.append([])
        found[-1].append(w)
    return [r for r in found if r]


def phrases(words, p=None):
    def fits(line):
        return len(line) <= PHRASE and not (p and len(wrap(beside(p), "caption", line)) > 2)

    def at_commas(run):
        inner = [i for i in range(2, len(run) - 1) if run[i - 1].text[-1] in ",;:"]
        if not inner or fits(" ".join(w.text for w in run)):
            return [run]
        i = min(inner, key=lambda i: abs(2 * i - len(run)))
        return at_commas(run[:i]) + at_commas(run[i:])

    lines = []
    for run in [part for r in runs(words) for part in at_commas(r)]:
        for text in split([w.text for w in run], fits, len):
            said, run = run[:text.count(" ") + 1], run[text.count(" ") + 1:]
            lines.append([re.sub(r"[.,;:…-]+$", "", text), said[0].start, said[-1].end])
    for line, after in zip(lines, lines[1:] + [["", 1e9, 0]]):
        line[2] = after[1] if after[1] - line[2] < 1 else line[2] + 0.4
    return lines


def clock(parts, pick, fps):
    own = [p for p in parts if p["pick"] == pick]

    def frame(t):
        p = min(own, key=lambda p: max(p["from"] - t, t - p["from"] - p["frames"] / fps, 0))
        return p["at"] + min(max(round((t - p["from"]) * fps), 0), p["frames"])
    return frame


def heard(clip, start, end, without=()):
    return [w for w in clip["words"] if w.start >= start - 0.01 and w.end <= end + 0.01 and not struck((w.start + w.end) / 2, without)]


def spoken(pick, clips):
    nobody = [Word("", pick["start"], pick["end"], 1)] * bool(pick["says"])
    return heard(clips[pick["clip"]], *span(pick)) or nobody


def rude(pick, clips, banned):
    near = [w for w in clips[pick["clip"]]["words"] if w.end > pick["start"] - BLEEP and w.start < pick["end"] + BLEEP]
    said = {*bleep(near, banned)[1], *bleep(retell(spoken(pick, clips), pick["says"]), banned)[1]}
    return [(round(start - BLEEP, 2), round(end + BLEEP, 2)) for start, end in sorted(said)]


def times(pick):
    start, end, without = span(pick)
    return [start, end, *without]


def fitted(pick, clip, sure=False):
    start, end, without = span(pick)
    if "says" in pick and pick["says_for"] == times(pick):
        return pick["says"]
    now, (since, until, *but) = heard(clip, start, end, without), pick["says_for"] if "says" in pick else (0, 0)
    was = heard(clip, since, until, but)
    if pick.get("says") and (not was or not sure and changed(now, pick["says"]) < changed(was, pick["says"])):
        return pick["says"]
    kept = [w for w in retell(was, pick["says"]) if start <= (w.start + w.end) / 2 <= end and not struck((w.start + w.end) / 2, without)] if was else []
    return " ".join(w.text for w in sorted([*kept, *(w for w in now if w not in was)], key=lambda w: w.start))


def captions(picks, parts, clips, fps, p=None, banned=()):
    lines = []
    for i, pick in enumerate(picks):
        at, last = clock(parts, i, fps), max(p["at"] + p["frames"] for p in parts if p["pick"] == i)
        told, _ = bleep(retell(spoken(pick, clips), pick["says"]), banned)
        timed = [w._replace(start=at(w.start) / fps, end=at(w.end) / fps) for w in told]
        lines += [{"pick": i, "text": t, "from": round(a * fps), "to": min(round(b * fps), last)} for t, a, b in phrases(timed, p)]
    return lines


def events(parts, lines, titles, fps, always=(), closing=""):
    total = parts[-1]["at"] + parts[-1]["frames"]
    begun = {p["pick"]: p["at"] for p in reversed(parts)}
    shown = [(begun[i], begun[i] + round(TITLE * fps), i, t) for i, t in enumerate(titles) if t]
    if closing:
        shown.append((total - round(CLOSING * fps), total, len(titles) - 1, closing))
    edges = {0, total, *(p["at"] for p in parts), *(e for l in lines for e in (l["from"], l["to"])), *(e for s in shown for e in s[:2])}
    edges = sorted(e for e in edges if 0 <= e <= total)
    found = []
    for a, b in zip(edges, edges[1:]):
        shot = [p for p in parts if p["at"] <= a][-1]
        texts = list(always)
        texts += [("title", t, shot["title"]) for start, end, pick, t in shown if start <= a < end and pick == shot["pick"]]
        texts += [("caption", l["text"], shot["text"]) for l in lines if l["from"] <= a < l["to"]]
        if found and found[-1][2] == texts:
            found[-1] = (found[-1][0], b, texts)
        else:
            found.append((a, b, texts))
    return found
