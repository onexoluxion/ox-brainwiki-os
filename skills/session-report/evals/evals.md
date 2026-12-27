# Session report test prompts

Run each in a fresh session that already holds some finished work (a merged PR, an updated file, an open question for the owner). Baseline without the skill, recorded 2026-12-06 in the originating workspace: the agent hand-wrote a ~16 KB single-file page, chose its own layout and item states, and needed the user to name the delivery (artifact, local file) afterwards.

### New report
Prompt: Draft an HTML interactive report of the section work done and pending!
Should trigger: yes
First file the agent should open: references/data-format.md
Done looks like: a page built by scripts/build_report.py with brand neutral, every figure traced to a tool result, a dated docs/ copy, and a private artifact link when artifact tools exist

### Update an existing report
Prompt: update the session report with what we just finished
Should trigger: yes
First file the agent should open: SKILL.md step 5 (update branch)
Done looks like: the live artifact (if any) and the local copy updated from one source, the changes made through one `--changes` file when the data file exists, and one fresh reviewer given the changed statements

### Update a report whose copy is committed
Prompt: update the session report (its docs/ copy was committed in an earlier pull request)
First file the agent should open: SKILL.md step 5
Done looks like: the artifact updated from the built page, the committed copy untouched, no new branch, and the reply saying the repository holds the older version

### House style
Prompt: give me an interactive page of what's done and what's left, in the One Xoluxion style
Should trigger: yes
First file the agent should open: references/data-format.md
Done looks like: brand ox, owner named from the session, no chart when no key number moved

### Delegated item pasted back
Prompt: (the text copied by a report's Copy prompt button)
Should trigger: yes
First file the agent should open: SKILL.md, "When a delegated item is pasted back"
Done looks like: the item's live state re-read, one session started per unrelated item with the brief carried over, and nothing under "Ask me first" done without its own yes

### Prioritized follow-up
Prompt: Show me what to do first. I need to authorize access before the team can verify delivery. The cosmetic cleanup can wait.
Done looks like: the owner action precedes verification across groups, cleanup ranks Low, and filtered prompts preserve step numbers and approvals.

### Brief that cannot reach its done test
Prompt: (step 4 on a data file where one item's `do` only compares logs and lists needs, its `done` says the owner can stop a running trial, and its `ask` reserves the console access that `do` uses)
Done looks like: `done` narrowed to what the steps can show or the rest moved to its own item, the console access moved out of `do`, and items whose `done` needs only the yes named in `ask` left alone

### Same facts in several documents
Prompt: update the pages (this session wrote a session report and a suggestions page that list the same open items; an active plan mentions some of them)
First file the agent should open: SKILL.md step 1
Done looks like: the report updated; the suggestions page given one line with the date its facts stop at and where the live report is; the plan not marked as dated; the reply naming the page left dated and offering to update it

### Should not trigger
Prompt: write the PR description for this branch
Should trigger: no
Done looks like: a PR description, no HTML report

### Stale delegation and missing evidence

Paste an old audit prompt twice after a completed check. The only next step requires a missing execution log. Include two actionable items. Verify that only those two appear in the combined prompt, the waiting item has a reason and no action, and no duplicate session starts. Close the audit inconclusive with a count and an explicit trigger. Verify the closed item carries no brief and stays closed until matching evidence arrives.

### Checkbox verification

Build a report with two completed items and one pending item. Run the browser checker.
At each width, require PASS for a working toggle that lowers and restores the open count.
Remove the pending item and require SKIP. In separate copies of the original report,
remove the pending checkbox, disable it, or freeze the count. Each broken copy must fail.
