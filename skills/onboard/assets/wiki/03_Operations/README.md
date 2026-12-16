# Operations

Keep authorized decisions, validation receipts and handoffs dated. Use `handoffs/` for a compact continuation record: current task, source/version, completed work, evidence, remaining gaps and next action.

Name everything a handoff passes on by its exact identifier: file path, commit id, pull request number or document version. Never use its place in a list the next session cannot see, such as "candidate 3". Call a command working only if it ran in the session writing the handoff, and give the date. Label a remembered command as untested.

These records are outside retrieval's default scope. An onboarding log lives in the separate private runtime folder. Manual checks do not prove unattended automation; configure recurring work only when requested.
