# Report data format

`scripts/build_report.py` reads one JSON object with these keys. Every text field is shown as plain text, never HTML, because it often holds text copied from tool results. `backticks` become code spans in the lede, item details and sources only; the script refuses them anywhere else, where they would show literally. The script rejects a file that breaks the shape and says which key is wrong.

| Key | Required | Value |
|---|---|---|
| `id` | yes | Short slug, unique per report, for example `spring-restock-2030-04-08`. Keys the ticks saved in the reader's browser. |
| `title` | yes | Browser-tab and artifact title, for example `Spring Restock Session Report`. |
| `brand` | yes | `neutral` by default; `ox` for the One Xoluxion house style. |
| `owner` | yes | Who acts on the open items, which is not always the reader (a report sent to an assistant still names the person who decides). Labels the third filter chip "Needs <owner>". |
| `headline` | yes | The finding, one sentence: what changed and what still waits. Plain text. |
| `lede` | yes | Two or three sentences: the project, the date, what is live and what holds. Plain text; wrap ids and paths in `backticks`. |
| `date` | no | The session's day, `YYYY-MM-DD`. With it, the script fails on any `HH:MM EST`, `EDT` or `UTC` time on that day that is later than now, since a time not yet reached was guessed rather than read. Open items, their briefs and stages still to come are exempt, because they may name planned times: check their read times by hand. A time on another day names its day right after it: `06:53 EST Dec 14`. |
| `folder` | no | The project folder a delegated session should start from, for example `Projects/garden-shop`. Plain text, shown only in the copied request. |
| `figures` | yes | 2 to 4 `{ "value": "1,200", "label": "seed packets received" }`. The page adds one more, "remaining", counted live. |
| `stages` | no | 3 to 5 `{ "name": "Fix and ship", "note": "PR #12 merged", "state": "done" }`. `state` is `done`, `now` (the stage under way) or `next`. Omit the key when the session had one phase. |
| `chart` | no | `{ "title", "note", "rows": [{ "label", "before", "after", "note" }] }`, a before/after dumbbell. `before` and `after` are numbers of 0 or more; a row `note` is hidden below 420 px, so nothing essential goes there. All rows share one scale: keep them within about 10× of each other, or a small row's two labels collide at phone width; put a small-scale figure in `note` instead. Omit the key when no key number moved. |
| `groups` | yes | `[{ "id": "wo", "title": "Work order WO-2048", "items": [...] }]`. `id` is letters and digits only. |
| `groups[].items` | yes | `[state, title, detail]`, plus a delegate brief as the fourth value on every `pending` and `owner` item (see below). `done` items take none. `state` is `done`, `pending` (still ours to do) or `owner` (waits on the owner). `title` is plain text; `detail` is plain text with `backticks` around ids, hashes and paths. Titles are unique within a group, because they key the saved ticks. |
| `sources` | yes | One string per line of the footer: reports, notes, connectors read, with dates, plain text with `backticks`. |
| `searchHint` | no | Placeholder for the search box, for example `Search order, item, shipment…`. |

## Priority and work order

Include `"priority": "High", "order": 1` alongside the fields of every pending and owner brief, including a `none` reason. Use High for time-sensitive risks and blockers, Medium for required follow-up and Low for deferrable work. Use one sequence from 1 through the open count across all groups. Put prerequisites first, then prioritize urgency, impact and deadlines. State actual dependencies or independent work in the detail. Treat inferred order as a recommendation. Preserve approval boundaries.

Work order shows all open items in sequence. Pending and owner filters retain their step numbers. All keeps workstream grouping. Older inputs without ranks retain their layout until refreshed. Supply both fields for every open item when updating.

## Delegate brief

For an evidence dependency use the existing reason field, for example `{"priority":"Medium","order":1,"none":"Waiting for an execution log linked to the response. Resume only when it arrives."}` Include the last verified cutoff in the detail. For an investigation closed inconclusive use a three-field `done` item with the gap and reopening condition in the detail.

Each open item ends with one object. The page turns it into a **Copy prompt** button that copies a request for a new agent session, and the owner pastes it in the chat. Backticks are allowed.

| Key | Required | Value |
|---|---|---|
| `do` | yes | The steps the agent can take, with exact ids and paths, written for a session that has not seen this one. |
| `done` | yes | The observable result that closes the item. |
| `ask` | no | What needs the owner's yes first: a send, push, merge, delete, payment or account change. |
| `yours` | no | The part only the owner can do. It also shows on the card. |
| `files` | no | List of paths the session should read first. |
| `none` | alone | Used instead of all the others when the agent can do nothing: the reason, shown in place of the button. |

## Changes file

To update a report, write one changes file and run `build_report.py DATA.json OUT.html --changes CHANGES.json`. It changes the data file and builds the page in one run. Every entry refers to the data as it stands before the run, and one entry that does not fit stops the run with nothing written. The data as it was before the last such run stays in `DATA.json.bak`. Use any of these keys:

| Key | Value |
|---|---|
| `replace` | `[["old text", "new text"]]`. The old text must occur exactly once in the text a reader sees, and not in a value that `items` or `set` overwrites in the same file. A figure or chart value stored as a number changes through `set`. An item title can change this way too, which resets its saved tick. |
| `items` | `[{ "group": "wo", "title": "the item's title", "state": "done", "detail": "…" }]`. Also takes `brief` (the whole new brief; it keeps the old `order` and `priority` unless it names its own), `order` and `priority`. An item set to `done` loses its brief. |
| `add` | `[{ "group": "wo", "item": ["pending", "title", "detail", { …brief }] }]`, added at the end of the group. |
| `set` | `{ "headline": "…", "figures": […] }`: whole values of the other top-level keys, never `id` or `groups`. `null` removes an optional key. |

Step numbers close up by themselves when an item is done. To put an item in the middle, give the later ones their new `order` in the same file.

## Example

All names, dates and numbers below are invented.

```json
{
  "id": "spring-restock-2030-04-08",
  "title": "Spring Restock Session Report",
  "brand": "neutral",
  "owner": "Avery",
  "headline": "WO-2048 is received and counted; one supplier reply still waits",
  "lede": "Spring restock session, Monday Apr 8, 2030. The `WO-2048` delivery is counted and the stock sheet is updated.",
  "figures": [
    { "value": "1,200", "label": "seed packets received" },
    { "value": "2", "label": "stock sheets updated, backed up" }
  ],
  "stages": [
    { "name": "Inspect", "note": "Delivery note against the order", "state": "done" },
    { "name": "Verify", "note": "Shelf count after restock", "state": "now" }
  ],
  "chart": {
    "title": "Stock on hand",
    "note": "Before and after receiving WO-2048.",
    "rows": [
      { "label": "TOMATO-01", "before": 80, "after": 680, "note": "WO-2048 +600" },
      { "label": "BASIL-02", "before": 40, "after": 640, "note": "WO-2048 +600" }
    ]
  },
  "groups": [
    { "id": "wo", "title": "Work order WO-2048", "items": [
      ["done", "Stock sheet updated", "2 rows changed; backup `stock-2030-04-08.bak`."],
      ["pending", "Shelf labels not reprinted", "Label file still shows the March prices.",
        { "priority": "Medium", "order": 2, "do": "Update the label file from the stock sheet and prepare the print copy.", "done": "Every label price matches the stock sheet.", "ask": "Before sending anything to the printer.", "files": ["Projects/garden-shop/labels.csv"] }],
      ["owner", "Approve the replacement for 20 damaged packets", "Reply to the supplier's credit offer by Apr 10.",
        { "priority": "High", "order": 1, "do": "Compare the credit offer with the order price and draft a reply.", "done": "A draft reply and the price difference are ready to review.", "yours": "Accept or refuse the offer, and send the reply." }]
    ]}
  ],
  "sources": ["Notes: `Projects/garden-shop/` delivery note and stock sheet, Apr 8.", "Supplier email thread, read Apr 8."],
  "searchHint": "Search order, item, shipment…"
}
```
