import json
import re

import yaml

TEXT = r"(?:start|end)(?!:[ \t]*[\d:.]+[ \t]*(?:#.*)?$)|title|text|says|layout|handle|mark|mark_at|closing|campaign|link|disclosure|watermark|watermark_at|font|background"
LIST = "hashtags|mentions|platforms|sources|say|avoid|names|bleep|by_hand"


class Plain(yaml.SafeLoader):
    yaml_implicit_resolvers = {first: [r for r in kinds if r[0] != "tag:yaml.org,2002:bool"] for first, kinds in yaml.SafeLoader.yaml_implicit_resolvers.items()}


class Page(yaml.SafeDumper):
    def ignore_aliases(self, data):
        return True


Page.add_representer(dict, lambda d, v: d.represent_mapping("tag:yaml.org,2002:map", v, False))
Page.add_representer(str, lambda d, v: d.represent_scalar("tag:yaml.org,2002:str", v, "|" if "\n" in v else None))
Page.add_representer(type(None), lambda d, _: d.represent_scalar("tag:yaml.org,2002:null", ""))


def as_typed(text):
    try:
        ready = text[:1] in ("'", '"') and isinstance(yaml.safe_load(text), str)
    except yaml.YAMLError:
        ready = False
    return text if ready or re.fullmatch(r"[|>][-+]?", text) else json.dumps(text, ensure_ascii=False)


def several(name, typed):
    try:
        found = yaml.load(typed, yaml.BaseLoader)
    except yaml.YAMLError:
        found = None
    if not isinstance(found, list):
        found = re.split(r"[,\s]+" if "hashtags" in name or "mentions" in name else ",", typed.strip("[]"))
    return [str(v).strip(" \t'\"") for v in found if str(v).strip()]


def listed(m):
    return f"{m[1]} {json.dumps(several(m[1], m[2]), ensure_ascii=False)}"


def one_each(text):
    lines, column = [], None
    for line in text.split("\n"):
        opens, item = re.match(rf"( *(?:- )?)(?:{LIST}):[ \t]*$", line), re.match(r"( *)-(?:[ \t]+(.*))?$", line)
        if opens:
            column = len(opens[1])
        elif column is None or not line.strip():
            pass
        elif item and len(item[1]) >= column:
            lines.append([f"{item[1]}- ", item[2] or ""])
            continue
        elif lines[-1][1] and line.startswith(" " * (column + 1)) and not re.match(r"[|>]", lines[-1][1]):
            lines[-1][1] += f" {line.strip()}"
            continue
        else:
            column = None
        lines.append([line, ""])
    lines = [(head, re.split(r"(?:^|\s+)#(?:\s|$)", item)[0].strip()) for head, item in lines]
    return "\n".join(head + as_typed(item) if item else head.removesuffix("- ") if re.fullmatch(" *- ", head) else head for head, item in lines)


def parsed(text, name, typed):
    if typed:
        text = one_each(text)
        text = re.sub(rf"^( *(?:- )?(?:{TEXT}):)[ \t]*(.*?)[ \t]*$", lambda m: f"{m[1]} {as_typed(m[2])}", text, flags=re.M)
        text = re.sub(rf"^( *(?:- )?(?:{LIST}):)[ \t]*(\S.*?)[ \t]*$", listed, text, flags=re.M)
    try:
        return yaml.load(text, Plain)
    except yaml.YAMLError as e:
        raise SystemExit(f"{name} cannot be read. {e}")


def opened(path):
    try:
        return path.read_text("utf-8-sig")
    except UnicodeDecodeError:
        raise SystemExit(f"{path.name} cannot be read. Save it again as UTF-8")


def read(path, typed=False):
    return parsed(opened(path), path.name, typed)


def settings(path, usual):
    if not path.exists():
        return usual
    whole = opened(path)
    top = re.search(r"^---[ \t]*\n(.*?)(?:^---[ \t]*$|\Z)", whole, re.S | re.M)
    text = "\n" * whole[:top.start(1)].count("\n") + top[1] if top else "no settings"
    text = re.sub(r"^(['\"]?)(\w[\w \t-]*)\1[ \t]*(?=:)", lambda m: re.sub(r"[ \t-]+", "_", m[2].strip()).lower(), text, flags=re.M)
    found, named = parsed(text, path.name, True) or {}, re.findall(r"^(\w+):", text, re.M)
    if not isinstance(found, dict):
        raise SystemExit(f"{path.name} has no settings. They belong at its top, between two lines of ---")
    if twice := {k for k in named if named.count(k) > 1}:
        raise SystemExit(f"{path.name}: {', '.join(sorted(twice))} is in it twice")
    if wrong := [str(k) for k in found if k not in usual]:
        raise SystemExit(f"{path.name}: {', '.join(wrong)} is not one of {', '.join(usual)}")
    found |= {k: several(k, found[k]) for k in LIST.split("|") if isinstance(found.get(k), str)}
    return usual | {k: v for k, v in found.items() if v not in (None, "", [])}


def seconds(typed):
    try:
        return sum(float(part) * 60 ** i for i, part in enumerate(reversed(str(typed).split(":"))))
    except ValueError:
        return -1


def write(path, data, note=""):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(note + yaml.dump(data, Dumper=Page, sort_keys=False, allow_unicode=True, width=10 ** 6, default_flow_style=None), "utf-8")
