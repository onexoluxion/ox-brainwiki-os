---
name: session-report
description: Create a local BrainWiki session report on request with evidence and copyable next steps.
---

Ask the owner to supply the specific facts for this report in the request. Do not query chat history, conversation summaries, memory, attachments or private files. Separate completed work, pending work and decisions. Check dates and redact sensitive values. Each open item needs a proposed task, observable finish and any approval boundary. Never treat a copied request as permission.

Preview the contents and ask before writing either file. Use references/data-format.md in this skill. Choose two new private paths outside the indexed scope. Refuse existing paths. From this skill folder run `python -I -B scripts/build_report.py DATA.json OUT.html` with those paths as separate arguments. Open locally and verify a Copy prompt against the approved text. If file tools are unavailable, return a text draft. Do not publish, upload, send or change memory.
