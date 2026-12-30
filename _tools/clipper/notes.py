import json
import re

import yaml

TEXT = "title|text|says|layout|handle|mark|mark_at|closing|campaign|link|disclosure|watermark|watermark_at|font|background"
LIST = "hashtags|mentions|platforms|sources|say|avoid|names|bleep|by_hand"


class Page(yaml.SafeDumper):
    def ignore_aliases(self, data):
        return True


Page.add_representer(dict, lambda d, v: d.represent_mapping("tag:yaml.org,2002:map", v, False))
Page.add_representer(str, lambda d, v: d.represent_scalar("tag:yaml.org,2002:str", v, "|" if "\n" in v else None))
Page.add_representer(type(None), lambda d, _: d.represent_scalar("tag:yaml.org,2002:null", ""))


def quoted(m):
    try:
        ready = m[2][:1] in ("'", '"') and isinstance(yaml.safe_load(m[2]), str)
    except yaml.YAMLError:
        ready = False
    return m[0] if ready or re.fullmatch(r"[|>][-+]?", m[2]) else f"{m[1]} {json.dumps(m[2], ensure_ascii=False)}"


def listed(m):
    try:
        found = yaml.safe_load(m[2])
    except yaml.YAMLError:
        found = None
    if not isinstance(found, list):
        found = re.split(r"[,\s]+" if "hashtags" in m[1] or "mentions" in m[1] else ",", m[2].strip("[]"))
    return f"{m[1]} {json.dumps([str(v).strip(' \t\'\"') for v in found if str(v).strip()], ensure_ascii=False)}"


def parsed(text, name, typed):
    if typed:
        text = re.sub(rf"^( *(?:- )?(?:{TEXT}):)[ \t]*(.*?)[ \t]*$", quoted, text, flags=re.M)
        text = re.sub(rf"^( *(?:- )?(?:{LIST}):)[ \t]*(\S.*?)[ \t]*$", listed, text, flags=re.M)
    try:
        return yaml.safe_load(text)
    except yaml.YAMLError as e:
        raise SystemExit(f"{name} cannot be read. {e}")


def read(path, typed=False):
    return parsed(path.read_text("utf-8-sig"), path.name, typed)


def settings(path, usual):
    top = [*path.read_text("utf-8-sig").split("---"), "", ""][1] if path.exists() else ""
    return usual | {k: v for k, v in (parsed(top, path.name, True) or {}).items() if v not in (None, "", [])}


def write(path, data, note=""):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(note + yaml.dump(data, Dumper=Page, sort_keys=False, allow_unicode=True, width=10 ** 6, default_flow_style=None), "utf-8")
