"""Build a session report HTML page from a JSON data file.

Usage: python build_report.py DATA.json OUT.html

Checks the data against the shape in references/data-format.md, then fills
assets/report-template.html. Standard library only, Python 3.8+.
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


def warn_home_paths(data):
    for found in sorted({m.group(0) for s in strings(data) for m in HOME_PATH.finditer(s)}):
        print(f"WARNING: home-folder path in the data: {found} (remove it before sharing or committing the page)", file=sys.stderr)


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
    if "folder" in d:
        text(d["folder"], "folder")
    for i, f in enumerate(items_of(d.get("figures"), "figures")):
        if not isinstance(f, dict) or "value" not in f:
            fail(f"figures[{i}] needs 'value' and 'label'. {SEE}")
        text(f.get("label"), f"figures[{i}].label")
    for i, s in enumerate(items_of(d.get("sources"), "sources")):
        text(s, f"sources[{i}]", code=True)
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
            if it[0] not in STATES:
                fail(f"group '{gid}' item {i}: state '{it[0]}' is not one of {sorted(STATES)}.")
            text(it[1], f"group '{gid}' item {i} title")
            text(it[2], f"group '{gid}' item {i} detail", code=True)
            if it[0] != "done":
                check_brief(it[3] if len(it) == 4 else None, f"group '{gid}' item {i} ('{it[1]}')")
            elif len(it) == 4:
                fail(f"group '{gid}' item {i}: a done item takes no delegate brief.")
            # A tick is saved under the group id and item title, so it follows the item when a report is updated.
            if it[1] in titles:
                fail(f"group '{gid}' has two items titled '{it[1]}'; titles key the saved ticks.")
            titles.add(it[1])
    for s in d.get("stages") or []:
        if not isinstance(s, dict):
            fail(f"each stage must be an object with name and note. {SEE}")
        text(s.get("name"), "stage name")
        if s.get("state", "done") not in STAGE_STATES:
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


def main():
    if len(sys.argv) != 3:
        fail("usage: python build_report.py DATA.json OUT.html")
    src, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
    if not src.is_file():
        fail(f"data file not found: {src}")
    try:
        data = json.loads(src.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        fail(f"{src} is not valid JSON: {e}")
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
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", encoding="utf-8", newline="\n") as fh:  # Path.write_text has no newline= before 3.10
        fh.write(html)
    n = sum(len(g["items"]) for g in data["groups"])
    print(f"Wrote {out} ({n} items in {len(data['groups'])} groups, brand {data['brand']})")


if __name__ == "__main__":
    main()
