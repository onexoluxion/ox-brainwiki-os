# OX BrainWiki OS

Keep your business rules in Markdown files you own. Review a launch rule, ask who approves the launch and open the cited note in Obsidian. Use a project cabinet to identify the right source. Save a local session report with your next task.

This Claude Code integration (0.1.2) uses the [Apache-2.0 v0.4.0 release](https://github.com/onexoluxion/ox-brainwiki-os/releases/tag/v0.4.0). Start on Windows. Mac and on-device Cowork acceptance are pending. Ordinary Claude chat cannot run local retrieval. No hosted vault or OX login. Read the [privacy notice](https://bw.onexoluxion.com/plugin-privacy.html), [terms of use](https://bw.onexoluxion.com/plugin-terms.html) and [removal instructions](PRIVACY.md) before connecting a folder.

From Claude Code, select the local catalog you reviewed. Run `/plugin install ox-brainwiki-os@ox-brainwiki-review` after adding that catalog. For a temporary test, launch `claude --plugin-dir "<absolute-plugin-folder>"` from the activated environment described below.

## Start locally

1. In a clean copy of v0.4.0, install the release prerequisites and run `uv sync --frozen --python 3.12` (add `--managed-python` on Mac). Use the official release lock. The desktop client must inherit this environment's Python as `python` on PATH. Activate the environment in the terminal used to start the client. Check `python -I -c "import sys; print(sys.executable)"` there. Do not change the system PATH. Dependencies and model weights are separate from this review build.
2. For a new installation, choose a new absolute vault path under an existing private local folder. From the plugin folder run `python -I -B workspace.py --new-vault "<absolute-new-vault>"` after reviewing both destinations. This creates the vault and a separate new `.ox-brainwiki` folder in your home directory with `retrieval.config.json`. It leaves existing destinations alone. Choose short paths on Windows. Keep the vault, runtime, code and plugin separate.
3. Already have a vault? Skip creation. Review the allowed folders and exclusions with their contents. Set `OX_BRAINWIKI_CONFIG` in the launching process to the absolute path of your existing v0.4.0 retrieval configuration. For a different new runtime, set it to a file named `retrieval.config.json` inside a new private folder before step 2. Keep it set for the client. Never use a shared or untrusted configuration.
4. Open the vault in Obsidian. Start or restart the local client with this plugin after setup and after any configuration change. Avoid enabling two registrations for the same vault. Ask “Help me set up my first project and review a launch rule.” The local skills guide setup, project routing, corrections and reports. The four read-only tools provide evidence. Host file permissions are separate.
5. After you approve a note and the first model download, run `python -I -B apps/brainwiki/ox_retrieval.py index --config "<absolute-config-file>"` from the plugin folder. Repeat after approved edits. Always pass the config. Check status, then ask in a fresh conversation “Who approves a launch? Cite the original note.” Compare it with Obsidian. Exact search and read are available before indexing. Semantic search requires a fresh, complete index. Scheduling stays off for new setups.

## Try these requests

- Help me set up a launch project. Preview the folders and ask before writing anything.
- Who signs off on a launch? Check the approved Wiki and cite the original note.
- The approval guide points to the wrong note. Propose a correction without saving it.

## Help and removal

If setup is incomplete, check the interpreter, explicit path and private permissions. Never widen scope to resolve a failure. Disable the plugin, close the client and remove the plugin folder to uninstall. Remove only the environment override you added. Keep your vault and runtime. Previously enabled scheduled jobs remain independent. For an upgrade, retain the reviewed configuration, replace the plugin folder, restart and recheck the cited note.

For public questions use [GitHub issues](https://github.com/onexoluxion/ox-brainwiki-os/issues). For private support or security reports email [One Xoluxion](mailto:info@onexoluxion.com). Do not post vault content. See [third-party notices](THIRD_PARTY_NOTICES.md).
