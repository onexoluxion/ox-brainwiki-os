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
Done looks like: the same edit applied to the live artifact (if any) and the local copy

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

### Should not trigger
Prompt: write the PR description for this branch
Should trigger: no
Done looks like: a PR description, no HTML report

### Checkbox verification

Build a report with two completed items and one pending item. Run the browser checker.
At each width, require PASS for a working toggle that lowers and restores the open count.
Remove the pending item and require SKIP. In separate copies of the original report,
remove the pending checkbox, disable it, or freeze the count. Each broken copy must fail.
