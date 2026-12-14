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
| `date` | no | The session's day, `YYYY-MM-DD`. With it, the script fails on any `HH:MM EST`, `EDT` or `UTC` time on that day that is later than now, since a time not yet reached was guessed rather than read. A time on another day names its day right after it: `06:53 EST Dec 14`. |
| `figures` | yes | 2 to 4 `{ "value": "1,200", "label": "seed packets received" }`. The page adds a fifth, "items still open", counted live. |
| `stages` | no | 3 to 5 `{ "name": "Fix and ship", "note": "PR #12 merged", "state": "done" }`. `state` is `done`, `now` (the stage under way) or `next`. Omit the key when the session had one phase. |
| `chart` | no | `{ "title", "note", "rows": [{ "label", "before", "after", "note" }] }`, a before/after dumbbell. `before` and `after` are numbers of 0 or more; a row `note` is hidden below 420 px, so nothing essential goes there. All rows share one scale: keep them within about 10× of each other, or a small row's two labels collide at phone width; put a small-scale figure in `note` instead. Omit the key when no key number moved. |
| `groups` | yes | `[{ "id": "wo", "title": "Work order WO-2048", "items": [...] }]`. `id` is letters and digits only. |
| `groups[].items` | yes | `[state, title, detail]`. `state` is `done`, `pending` (still ours to do) or `owner` (waits on the owner). `title` is plain text; `detail` is plain text with `backticks` around ids, hashes and paths. Titles are unique within a group, because they key the saved ticks. |
| `sources` | yes | One string per line of the footer: reports, notes, connectors read, with dates, plain text with `backticks`. |
| `searchHint` | no | Placeholder for the search box, for example `Search order, item, shipment…`. |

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
      ["pending", "Shelf labels not reprinted", "Label file still shows the March prices."],
      ["owner", "Approve the replacement for 20 damaged packets", "Reply to the supplier's credit offer by Apr 10."]
    ]}
  ],
  "sources": ["Notes: `Projects/garden-shop/` delivery note and stock sheet, Apr 8.", "Supplier email thread, read Apr 8."],
  "searchHint": "Search order, item, shipment…"
}
```
