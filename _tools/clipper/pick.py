import re
from functools import cache
from pathlib import Path

import numpy as np
import yaml

from .watch import HOP

GUIDE = Path(__file__).parents[2] / "_shared" / "picking.md"
DEAD_AIR = 0.5
REPEAT_COST = 12


@cache
def guide():
    return yaml.safe_load(GUIDE.read_text("utf-8").split("---")[1])


def sentences(words):
    groups = [[]]
    for w in words:
        last = groups[-1]
        if last and (last[-1].text[-1] in ".?!…" or w.start - last[-1].end > 0.8 and not w.text[0].islower()):
            groups.append([])
        groups[-1].append(w)
    return [g for g in groups if g]


def speech_level(clip):
    spoken = [clip["level"][min(int((w.start + w.end) / 2 / HOP), len(clip["level"]) - 1)] for w in clip["words"]]
    return float(np.median(spoken)) if spoken else float(np.median(clip["level"]))


def between(clip, start, end):
    return clip["level"][max(0, round(start / HOP)):max(round(start / HOP) + 1, round(end / HOP))]


def pieces(clip, start, end):
    words = [w for w in clip["words"] if w.start >= start - 0.01 and w.end <= end + 0.01]
    quiet = speech_level(clip) - 12
    edges = [start]
    for a, b in zip(words, words[1:]):
        if b.start - a.end > DEAD_AIR and np.median(between(clip, a.end + 0.1, b.start - 0.1)) < quiet:
            edges += [round(a.end + 0.15, 2), round(b.start - 0.1, 2)]
    return list(zip(edges[::2], edges[1::2] + [end]))


def hook(texts):
    line = " ".join(texts).lower()
    spoken = [t.lower().strip(".,?!…\"") for t in texts]
    value, reasons = 0.3, []
    for reason, (worth, *cues) in guide()["openings"].items():
        if reason == "asks a question":
            hit = "?" in line
        elif reason == "gives an order":
            hit = spoken[0] in cues
        elif reason == "names a number":
            hit = any(c.isdigit() for c in line)
        else:
            hit = any(s in cues for s in spoken)
        if hit:
            value += worth
            reasons.append(reason)
    if spoken[0] in guide()["leaning"]:
        value -= 0.3
    if len(texts) > 16:
        value -= 0.1
    return min(max(value, 0), 1), reasons


def judge(clip, group, usual, seconds):
    words = [w for s in group for w in s]
    start, end = words[0].start, words[-1].end
    level = np.array(between(clip, start, end))
    heard = np.zeros(len(level), bool)
    for w in words:
        heard[round((w.start - start) / HOP):round((w.end - start) / HOP) + 2] = True
    after = np.array(between(clip, end + 0.15, end + 1.5))
    gaps = [level[~heard], after]
    loud = np.mean(np.sort(level)[-len(level) // 3:]) - usual
    opening, reasons = hook([w.text for w in group[0]])
    later = [w.start for w in clip["words"] if w.start >= end]
    breath = later[0] - end if later else 1
    marks = {
        "opening": opening,
        "energy": np.clip((loud + 1) / 7, 0, 1),
        "finish": (words[-1].text[-1] in ".?!") * (0.6 + 0.4 * (breath > 0.25)),
        "reaction": np.clip(sum((g > usual - 2).sum() for g in gaps) * HOP / 0.8, 0, 1),
        "pace": np.clip(1.2 - abs(len(words) / seconds - 3.2) / 2.5, 0, 1),
        "clear": np.clip((np.mean([w.sure for w in words]) - 0.6) / 0.35, 0, 1),
    }
    line = " ".join(w.text for w in words).lower()
    plug = any(re.search(rf"\b{h}\b", line) for h in guide()["housekeeping"])
    said = {"energy": "louder than usual", "reaction": "gets a reaction", "finish": "ends on a finished sentence", "pace": "good pace"}
    reasons = [f"opens strong: {', '.join(reasons)}"] * bool(reasons) + [t for k, t in said.items() if marks[k] > 0.75]
    reasons += ["marked down for a greeting or a plug"] * plug
    score = round(sum(guide()["weights"][k] * v for k, v in marks.items())) - 25 * plug
    return max(score, 0), "; ".join(reasons) or "clearest run of speech"


def moment(clip, start, end, score, why, says=""):
    start, end = round(float(start), 2), round(float(end), 2)
    return {"clip": Path(clip["file"]).name, "start": start, "end": end, "score": int(score),
            "why": why, "says": says, "says_for": [start, end], "title": "", "layout": "auto"}


def spoken(clip, span):
    words, usual = clip["words"], speech_level(clip)
    groups, found = sentences(words), []
    kept = np.array(pieces(clip, words[0].start, words[-1].end))
    for i in range(len(groups)):
        for j in range(i, len(groups)):
            start, end = groups[i][0].start, groups[j][-1].end
            seconds = (np.minimum(kept[:, 1], end) - np.maximum(kept[:, 0], start)).clip(0).sum()
            if seconds > span[1]:
                break
            if seconds >= span[0]:
                score, why = judge(clip, groups[i:j + 1], usual, seconds)
                before = words[words.index(groups[i][0]) - 1].end if i else 0
                after = groups[j + 1][0].start if j + 1 < len(groups) else clip["duration"]
                says = " ".join(w.text for g in groups[i:j + 1] for w in g)
                found.append(moment(clip, max(start - 0.12, (before + start) / 2), min(end + 0.25, (end + after) / 2), score, why, says))
    return found


def loudest(clip, span):
    length = min(sum(span) / 2, clip["duration"])
    beats = max(1, int(clip["duration"] * 2))
    sound = np.array([max(between(clip, i / 2, i / 2 + 0.5)) for i in range(beats)], float)
    moving = np.interp(np.arange(beats), np.arange(len(clip["motion"])), clip["motion"]) if clip["motion"] else sound * 0
    lift = sum((v - np.median(v)) / (v.std() + 1e-6) for v in (sound, moving))
    found = []
    for i in np.argsort(-lift)[:40]:
        start = min(max(i / 2 - 0.4 * length, 0), clip["duration"] - length)
        words = [w for w in clip["words"] if w.end > start and w.start < start + length]
        edges = [start, start + length] + [t for w in words for t in (w.start, w.end)]
        why = "loudest and busiest part" + ", nobody talking" * (not words)
        found.append(moment(clip, min(edges), max(edges), np.clip(35 + 6 * lift[i], 0, 70), why, " ".join(w.text for w in words)))
    return found


def apart(a, b):
    return a["clip"] != b["clip"] or a["end"] <= b["start"] or b["end"] <= a["start"]


def moments(clips, seconds, span, count=12):
    named = {Path(c["file"]).name: c for c in clips}

    def lasts(m):
        return sum(b - a for a, b in pieces(named[m["clip"]], m["start"], m["end"]))
    ranked = [m for c in clips for m in (c["words"] and spoken(c, span)) or loudest(c, span)]
    pool = []
    for m in sorted(ranked, key=lambda m: -m["score"]):
        if len(pool) < 60 and all(apart(m, p) for p in pool):
            pool.append(m)
    picks, left = [], seconds
    while len(picks) < count:
        fits = [m for m in pool if lasts(m) <= left]
        if not fits:
            break
        best = max(fits, key=lambda m: m["score"] - REPEAT_COST * sum(p["clip"] == m["clip"] for p in picks))
        picks.append(best)
        pool.remove(best)
        left -= lasts(best)
    first = max(picks, key=lambda m: hook(m["says"].split())[0] * 100 + m["score"] if m["says"] else m["score"], default=None)
    picks.sort(key=lambda m: (m is not first, list(named).index(m["clip"]), m["start"]))
    return {"picks": picks, "runners_up": pool[:8]}
