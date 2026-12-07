"""Build a section report HTML page from a JSON data file.

Usage: python build_report.py DATA.json OUT.html

Checks the data against the shape in references/data-format.md, then fills
assets/report-template.html. Standard library only, Python 3.8+.
"""
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
TEMPLATE = HERE.parent / "assets" / "report-template.html"
STATES = {"done", "pending", "owner"}
STAGE_STATES = {"done", "now", "next"}
SEE = "See references/data-format.md."


def fail(msg):
    print(f"ERROR: {msg}", file=sys.stderr)
    sys.exit(1)


def text(value, where):
    if not isinstance(value, str) or not value.strip():
        fail(f"{where} must be non-empty text. {SEE}")
    if "<code>" in value:
        fail(f"{where} holds <code>: write `backticks` instead; HTML is shown as plain text. {SEE}")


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
        text(d[key], key)
    if d["brand"] not in ("ox", "neutral"):
        fail(f"brand must be 'ox' or 'neutral', got '{d['brand']}'.")
    for i, f in enumerate(items_of(d.get("figures"), "figures")):
        if not isinstance(f, dict) or "value" not in f:
            fail(f"figures[{i}] needs 'value' and 'label'. {SEE}")
        text(f.get("label"), f"figures[{i}].label")
    for i, s in enumerate(items_of(d.get("sources"), "sources")):
        text(s, f"sources[{i}]")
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
            if not (isinstance(it, list) and len(it) == 3):
                fail(f"group '{gid}' item {i}: expected [state, title, detail].")
            if it[0] not in STATES:
                fail(f"group '{gid}' item {i}: state '{it[0]}' is not one of {sorted(STATES)}.")
            text(it[1], f"group '{gid}' item {i} title")
            text(it[2], f"group '{gid}' item {i} detail")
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
