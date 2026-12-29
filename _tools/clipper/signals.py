import csv
import re
from pathlib import Path

from .notes import seconds

RUN_UP = 30


def number(row, name, usual, where):
    typed = row.get(name, "").rstrip("%")
    value = seconds(typed.replace(",", ".")) if typed else usual
    if value < 0:
        raise SystemExit(f"{where}: {name} is {typed or 'blank'}, which is not a number or a time")
    return value


def rows(note):
    saved = note.read_bytes()
    text = saved.decode("utf-16" if saved[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig", errors="replace")
    head = text.split("\n")[0]
    between = next((d for d in ";\t" if d in head), ",")
    table = csv.reader(text.splitlines(), delimiter=between, skipinitialspace=True)
    names = [name.strip().lower() for name in next(table, [])]
    if "time" not in names:
        raise SystemExit(f"{note.name} needs a column called time")
    for cells in table:
        row = dict(zip(names, map(str.strip, cells)))
        if any(row.values()):
            thousands = "." if between == ";" else ","
            if re.fullmatch(rf"[1-9]\d{{0,2}}(\{thousands}\d{{3}})+", row.get("weight", "")):
                row["weight"] = row["weight"].replace(thousands, "")
            yield f"{note.name}, line {table.line_num}", row


def beside(video, duration=float("inf")):
    note, found = Path(video).with_suffix(".signals.csv"), []
    if not note.exists():
        return []
    for where, row in rows(note):
        time = number(row, "time", -1, where)
        start, end = (time, number(row, "end", 0, where)) if row.get("end") else (max(0, time - RUN_UP), time)
        if end < start:
            raise SystemExit(f"{where}: it ends before it starts")
        if start >= duration:
            print(f"  {where}: {row['time']} is after the end of the video, so it is left out")
            continue
        found.append({"from": start, "to": end,
                      "strength": number(row, "weight", 1, where), "source": row.get("source") or "marker"})
    weights = {s["source"]: [o["strength"] for o in found if o["source"] == s["source"]] for s in found}
    return [s | {"strength": sum(w <= s["strength"] for w in weights[s["source"]]) / len(weights[s["source"]])} for s in found]
