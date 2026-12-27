"""Build a session report HTML page from a JSON data file.

Usage: python build_report.py DATA.json OUT.html [--changes CHANGES.json]

Checks the data against the shape in references/data-format.md, then fills
assets/report-template.html. Standard library only, Python 3.8+.

--changes applies a short list of changes to DATA.json first. Nothing is written unless every
change applies and the result passes the checks; the data as it was is kept in DATA.json.bak.
"""
import datetime
import json
import os
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
TEMPLATE = HERE.parent / "assets" / "report-template.html"
STATES = {"done", "pending", "owner"}
STAGE_STATES = {"done", "now", "next"}
SEE = "See references/data-format.md."
# A home-folder path names the person using the computer: worth a warning before a page is shared.
# Covers C:\Users\x, /Users/x, /home/x, /c/Users/x, /mnt/c/Users/x and file:/// forms; skips shared folders and <name>.
HOME_PATH = re.compile(
    r"(?:\b[A-Za-z]:[\\/]+|file:///|(?<![\w./-])/(?:(?:mnt/)?[A-Za-z]/)?)"
    r"(?:Users|home)[\\/]+(?!(?:Public|Shared)\b|<)[^\\/\s`\"']+", re.I)


def strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for v in value.values():
            yield from strings(v)
    elif isinstance(value, list):
        for v in value:
            yield from strings(v)


def fail(msg):
    print(f"ERROR: {msg}", file=sys.stderr)
    sys.exit(1)


def text(value, where, code=False):
    if not isinstance(value, str) or not value.strip():
        fail(f"{where} must be non-empty text. {SEE}")
    if "<code>" in value:
        fail(f"{where} holds <code>: write `backticks` instead; HTML is shown as plain text. {SEE}")
    # Only the lede, item details and sources turn backticks into code spans; anywhere else they show literally.
    if not code and "`" in value:
        fail(f"{where} holds a backtick, which shows literally there; only the lede, item details and sources format `code`. {SEE}")


ZONES = {"UTC": 0, "EST": -5, "EDT": -4}
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
CLOCK = re.compile(r"\b(\d{1,2}):(\d{2})(?::\d{2})?\s*(AM|PM)?\s*(UTC|EST|EDT)\b(?:,?\s+(%s)\s+(\d{1,2})\b)?" % "|".join(MONTHS), re.I)


def check_clock(d):
    """A read time later than now was guessed, not read. Needs the optional 'date' key (YYYY-MM-DD).

    Open items, their delegate briefs and stages still to come may name planned times, so they are not checked."""
    day = d.get("date")
    if day is None:
        return
    try:
        base = datetime.date.fromisoformat(day)
    except (TypeError, ValueError):
        fail(f"date must be YYYY-MM-DD, got '{day}'. {SEE}")
    now_env = os.environ.get("REPORT_NOW")  # for tests only: an ISO time with offset
    now = datetime.datetime.fromisoformat(now_env) if now_env else datetime.datetime.now(datetime.timezone.utc)
    if now.tzinfo is None:
        fail("REPORT_NOW needs a UTC offset, for example 2026-12-14T05:00+00:00.")
    record = dict(d, groups=[[g["title"], [it for it in g["items"] if it[0] == "done"]] for g in d["groups"]],
                  stages=[s for s in d.get("stages") or [] if s.get("state", "done") == "done"])
    for s in strings(record):
        for m in CLOCK.finditer(s):
            h, mi, ampm, zone, mon, dom = m.groups()
            h, mi = int(h), int(mi)
            if ampm:
                h = h % 12 + (12 if ampm.upper() == "PM" else 0)
            if h > 23 or mi > 59:
                continue
            on = base
            if mon:
                mo = MONTHS.index(mon.title()) + 1
                try:  # a month more than 6 ahead of the report date belongs to the year before
                    on = base.replace(year=base.year - (mo - base.month > 6), month=mo, day=int(dom))
                except ValueError:
                    fail(f"'{m.group(0)}' names a day that does not exist. {SEE}")
            tz = datetime.timezone(datetime.timedelta(hours=ZONES[zone.upper()]))
            at = datetime.datetime(on.year, on.month, on.day, h, mi, tzinfo=tz)
            if at > now + datetime.timedelta(minutes=2):
                fail(f"'{m.group(0)}' is later than now ({now.isoformat(timespec='minutes')}): take times from `date` or a tool result. "
                     f"For a time on another day, write the day after it, for example '06:53 EST Dec 14'. {SEE}")


def check_brief(brief, where):
    """What the Copy prompt button copies: a step the agent can do and how to tell it is done, or why there is none."""
    if not isinstance(brief, dict):
        fail(f"{where}: an open item needs a fourth value, the delegate brief. {SEE}")
    unknown = set(brief) - {"do", "done", "ask", "yours", "files", "none"}
    if unknown:
        fail(f"{where} brief: unknown key {sorted(unknown)}. {SEE}")
    if "none" in brief:
        if len(brief) > 1:
            fail(f"{where} brief: 'none' stands alone; drop the other keys or drop 'none'. {SEE}")
        text(brief["none"], f"{where} brief none", code=True)
        return
    for key in ("do", "done"):
        text(brief.get(key), f"{where} brief {key}", code=True)
    for key in ("ask", "yours"):
        if key in brief:
            text(brief[key], f"{where} brief {key}", code=True)
    if "files" in brief:
        for f in items_of(brief["files"], f"{where} brief files"):
            text(f, f"{where} brief files")


def items_of(value, where):
    if not isinstance(value, list) or not value:
        fail(f"{where} must be a non-empty list. {SEE}")
    return value


def check(d):
    if not isinstance(d, dict):
        fail(f"the data file must hold one JSON object, not a {type(d).__name__}. {SEE}")
    for key in ("id", "title", "brand", "owner", "headline", "lede"):
        if key not in d:
            fail(f"missing top-level key '{key}'. {SEE}")
        text(d[key], key, code=(key == "lede"))
    if d["brand"] not in ("ox", "neutral"):
        fail(f"brand must be 'ox' or 'neutral', got '{d['brand']}'.")
    for key in ("folder", "searchHint"):
        if key in d:
            text(d[key], key)
    for i, f in enumerate(items_of(d.get("figures"), "figures")):
        if not isinstance(f, dict) or "value" not in f:
            fail(f"figures[{i}] needs 'value' and 'label'. {SEE}")
        text(f.get("label"), f"figures[{i}].label")
        if isinstance(f["value"], bool) or not isinstance(f["value"], (int, float)):
            text(f["value"], f"figures[{i}].value")
    for i, s in enumerate(items_of(d.get("sources"), "sources")):
        text(s, f"sources[{i}]", code=True)
    ranks = []
    seen = set()
    for g in items_of(d.get("groups"), "groups"):
        if not isinstance(g, dict):
            fail(f"each group must be an object with id, title and items. {SEE}")
        gid = g.get("id", "")
        if not (isinstance(gid, str) and gid.isascii() and gid.isalnum()):
            fail(f"group id '{gid}' must be ASCII letters and digits only (it keys the saved ticks).")
        if gid in seen:
            fail(f"group id '{gid}' is used twice.")
        seen.add(gid)
        text(g.get("title"), f"group '{gid}' title")
        titles = set()
        for i, it in enumerate(items_of(g.get("items"), f"group '{gid}' items")):
            if not (isinstance(it, list) and len(it) in (3, 4)):
                fail(f"group '{gid}' item {i}: expected [state, title, detail], plus a brief when it is open.")
            if not isinstance(it[0], str) or it[0] not in STATES:
                fail(f"group '{gid}' item {i}: state '{it[0]}' is not one of {sorted(STATES)}.")
            text(it[1], f"group '{gid}' item {i} title")
            text(it[2], f"group '{gid}' item {i} detail", code=True)
            if it[0] != "done":
                brief = it[3] if len(it) == 4 else None
                where = f"group '{gid}' item {i}"
                if isinstance(brief, dict):
                    fields = brief.copy()
                    priority = fields.pop("priority", None)
                    order = fields.pop("order", None)
                    if "priority" in brief or "order" in brief:
                        if priority not in ("High", "Medium", "Low") or type(order) is not int or order < 1:
                            fail(f"{where}: use High, Medium or Low and a positive integer order.")
                    ranks.append(order)
                    brief = fields
                check_brief(brief, where)
            elif len(it) == 4:
                fail(f"group '{gid}' item {i}: a done item takes no delegate brief.")
            # A tick is saved under the group id and item title, so it follows the item when a report is updated.
            if it[1] in titles:
                fail(f"group '{gid}' has two items titled '{it[1]}'; titles key the saved ticks.")
            titles.add(it[1])
    if any(ranks) and set(ranks) != set(range(1, len(ranks) + 1)):
        fail("Assign every open item a unique order from 1 through the total number of open items.")
    stages = d.get("stages") or []
    if not isinstance(stages, list):
        fail(f"stages must be a list. {SEE}")
    for s in stages:
        if not isinstance(s, dict):
            fail(f"each stage must be an object with name and note. {SEE}")
        text(s.get("name"), "stage name")
        if "note" in s:
            text(s["note"], f"stage '{s['name']}' note")
        if not isinstance(s.get("state", "done"), str) or s.get("state", "done") not in STAGE_STATES:
            fail(f"stage '{s.get('name')}': state must be one of {sorted(STAGE_STATES)}.")
    chart = d.get("chart")
    if chart is not None:
        if not isinstance(chart, dict):
            fail(f"chart must be an object with title and rows. {SEE}")
        text(chart.get("title"), "chart title")
        for r in items_of(chart.get("rows"), "chart rows"):
            if not isinstance(r, dict):
                fail(f"each chart row must be an object. {SEE}")
            text(r.get("label"), "chart row label")
            for k in ("before", "after"):
                v = r.get(k)
                if (isinstance(v, bool) or not isinstance(v, (int, float))
                        or not 0 <= v <= sys.float_info.max):
                    fail(f"chart row '{r.get('label')}': {k} must be a finite number of 0 or more.")


SETTABLE = {"title", "brand", "owner", "headline", "lede", "date", "folder", "figures", "stages", "chart", "sources", "searchHint"}


def text_slots(node):
    """Every text a reader sees, as (container, key). Ids, brand, states and priorities steer the page, so they are left out."""
    for k, v in list(node.items() if isinstance(node, dict) else enumerate(node)):
        if (isinstance(node, dict) and k in ("id", "brand", "state", "priority")) or (isinstance(node, list) and k == 0 and isinstance(v, str) and v in STATES):
            continue
        if isinstance(v, str):
            yield node, k
        elif isinstance(v, (dict, list)):
            yield from text_slots(v)


def warn_home_paths(data):
    for found in sorted({m.group(0) for s in strings(data) for m in HOME_PATH.finditer(s)}):
        print(f"WARNING: home-folder path in the data: {found} (remove it before sharing or committing the page)", file=sys.stderr)


def change_list(changes, key, allowed, needed):
    entries = changes.get(key, [])
    if not isinstance(entries, list):
        fail(f"changes '{key}' must be a list. {SEE}")
    for i, e in enumerate(entries):
        if not isinstance(e, dict) or set(e) - allowed or needed - set(e) or not isinstance(e["group"], str):
            fail(f"changes {key}[{i}] needs {sorted(needed)} and takes only {sorted(allowed)}. {SEE}")
    return entries


def apply_changes(d, changes):
    """Apply a changes file to checked data. Groups, titles and old texts are read as they stand before any change."""
    if not isinstance(changes, dict) or not any(changes.values()) or set(changes) - {"replace", "items", "add", "set"}:
        fail(f"the changes file must hold an object with any of replace, items, add and set. {SEE}")
    groups = {g["id"]: g for g in d["groups"]}
    targets = []
    for i, e in enumerate(change_list(changes, "items", {"group", "title", "state", "detail", "brief", "order", "priority"}, {"group", "title"})):
        found = [it for it in groups.get(e["group"], {"items": []})["items"] if it[1] == e["title"]]
        if not found:
            fail(f"changes items[{i}]: no item titled '{e['title']}' in group '{e['group']}'.")
        if len(e) == 2 or any(found[0] is t for t, _ in targets):
            fail(f"changes items[{i}]: '{e['title']}' must be named once, with something to change.")
        targets.append((found[0], e))
    added = change_list(changes, "add", {"group", "item"}, {"group", "item"})
    for i, e in enumerate(added):
        if e["group"] not in groups:
            fail(f"changes add[{i}]: no group '{e['group']}'.")
    top = changes.get("set", {})
    if not isinstance(top, dict) or set(top) - SETTABLE:
        fail(f"changes 'set' takes only {sorted(SETTABLE)}. {SEE}")
    # A replacement inside a value that another entry overwrites would vanish without a word.
    doomed = [(it, 2) for it, e in targets if "detail" in e]
    doomed += [(it, 3) for it, e in targets if len(it) == 4 and ("brief" in e or e.get("state") == "done")]
    doomed += [(d, key) for key in top if key in d]
    gone = {(id(node), k) for node, k in doomed}
    gone |= {(id(n), k) for node, key in doomed if isinstance(node[key], (dict, list)) for n, k in text_slots(node[key])}
    pairs = changes.get("replace", [])
    if not isinstance(pairs, list):
        fail(f"changes 'replace' must be a list. {SEE}")
    slots = list(text_slots(d))
    cuts = {}
    for i, p in enumerate(pairs):
        if not (isinstance(p, list) and len(p) == 2 and all(isinstance(x, str) for x in p) and p[0]):
            fail(f"changes replace[{i}] must be [old text, new text]. {SEE}")
        hits = [n for n, (node, k) in enumerate(slots) for at in range(len(node[k])) if node[k].startswith(p[0], at)]
        if len(hits) != 1:
            fail(f"changes replace[{i}]: the old text occurs {len(hits)} times, not once: '{p[0][:80]}'")
        node, k = slots[hits[0]]
        if (id(node), k) in gone:
            fail(f"changes replace[{i}]: another entry overwrites the text that holds '{p[0][:80]}'; put the new wording there.")
        at = node[k].index(p[0])
        cuts.setdefault(hits[0], []).append((at, at + len(p[0]), p[1]))
    for n, spots in cuts.items():
        node, k = slots[n]
        end = len(node[k])
        for start, stop, new in sorted(spots, reverse=True):  # from the back, so earlier positions stay right
            if stop > end:
                fail(f"changes replace: two entries overlap at '{node[k][start:start + 80]}'; merge them into one.")
            node[k] = node[k][:start] + new + node[k][stop:]
            end = start
    for it, e in targets:
        it[0] = e.get("state", it[0])
        it[2] = e.get("detail", it[2])
        if "brief" in e:
            if len(it) == 4 and isinstance(it[3], dict) and isinstance(e["brief"], dict):
                e["brief"] = {**e["brief"], **{k: it[3][k] for k in ("priority", "order") if k in it[3] and k not in e["brief"]}}
            it[3:] = [e["brief"]]
        elif it[0] == "done":
            del it[3:]
        for key in ("order", "priority"):
            if key in e:
                if len(it) < 4 or not isinstance(it[3], dict):
                    fail(f"changes items: '{e['title']}' has no brief to hold '{key}'.")
                it[3][key] = e[key]
    for e in added:
        groups[e["group"]]["items"].append(e["item"])
    for key, value in top.items():
        if value is None:
            d.pop(key, None)
        else:
            d[key] = value


def close_step_gaps(d):
    """A closed item leaves a gap in the step numbers; close it and keep the order. Two equal numbers are left for check() to refuse."""
    briefs = [it[3] for g in d["groups"] for it in g["items"] if isinstance(it, list) and len(it) == 4 and isinstance(it[3], dict)]
    ranked = [b for b in briefs if type(b.get("order")) is int and b["order"] > 0]
    if len({b["order"] for b in ranked}) == len(ranked):
        for n, b in enumerate(sorted(ranked, key=lambda b: b["order"]), 1):
            b["order"] = n


def unique(pairs):
    keys = [k for k, _ in pairs]
    for k in keys:
        if keys.count(k) > 1:
            fail(f"the changes file holds the key '{k}' twice in one object; only the last would count.")
    return dict(pairs)


def load(path, what, hook=None):
    if not path.is_file():
        fail(f"{what} file not found: {path}")
    try:
        return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=hook)
    except json.JSONDecodeError as e:
        fail(f"{path} is not valid JSON: {e}")
    except UnicodeDecodeError:
        fail(f"{path} is not saved as UTF-8.")


def save(files):
    """Write every file or none: all go to temporary files first, and a swap that fails puts the earlier ones back."""
    temps, swapped = [], []
    try:
        for path, content in files:
            path.parent.mkdir(parents=True, exist_ok=True)
            if path.is_file() and not os.access(path, os.W_OK):
                raise PermissionError(f"{path} is read-only")
            temps.append(path.with_name(f"{path.name}.{os.getpid()}.tmp"))
            temps[-1].write_bytes(content)
        for (path, _), temp in zip(files, temps):
            before = path.read_bytes() if path.is_file() else None
            os.replace(temp, path)
            swapped.append((path, before))
    except OSError as e:
        for path, before in swapped:
            if before is None:
                path.unlink()
            else:
                path.write_bytes(before)
        for temp in temps:
            if temp.is_file():
                temp.unlink()
        fail(f"could not save, so every file is as it was: {e}")


def main():
    if len(sys.argv) != 3 and not (len(sys.argv) == 5 and sys.argv[3] == "--changes"):
        fail("usage: python build_report.py DATA.json OUT.html [--changes CHANGES.json]")
    src, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
    changed = len(sys.argv) == 5
    bak = src.with_name(src.name + ".bak")
    paths = [src, out] + ([bak, pathlib.Path(sys.argv[4])] if changed else [])
    if len({os.path.normcase(p.resolve()) for p in paths}) < len(paths):
        fail(f"the data file, the page, the changes file and {bak.name} each need its own path.")
    data = load(src, "data")
    check(data)
    if changed:
        apply_changes(data, load(paths[3], "changes", unique))
        close_step_gaps(data)
        check(data)
    check_clock(data)
    warn_home_paths(data)
    # "</" would end the <script> block early and "<!--" can change how it parses; JSON allows the escaped forms.
    try:
        blob = json.dumps(data, ensure_ascii=False, indent=1, allow_nan=False)
    except ValueError:
        fail(f"the data file contains a non-finite number. {SEE}")
    blob = blob.replace("</", "<\\/").replace("<!--", "<\\u0021--")
    title = data["title"].replace("&", "&amp;").replace("<", "&lt;")
    # The data goes in last, so placeholder words inside it are never replaced.
    html = (TEMPLATE.read_text(encoding="utf-8")
            .replace("__TITLE__", title)
            .replace("__BRAND__", data["brand"])
            .replace("__REPORT_JSON__", blob))
    try:
        files = [(out, html.replace("\r\n", "\n").encode("utf-8"))]
        if changed:
            files = [(bak, src.read_bytes()), *files, (src, (json.dumps(data, ensure_ascii=False, indent=1) + "\n").encode("utf-8"))]
    except UnicodeEncodeError:
        fail("the text holds half a character, such as half an emoji, which cannot be saved.")
    save(files)
    if changed:
        print(f"Updated {src} (as it was: {bak.name})")
    n = sum(len(g["items"]) for g in data["groups"])
    print(f"Wrote {out} ({n} items in {len(data['groups'])} groups, brand {data['brand']})")


if __name__ == "__main__":
    main()
