"""Create a new vault and private runtime only when explicitly requested."""
import argparse
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from server import Retrieval, config_file, pinned_directories
from ox_retrieval import windows_alias
if os.name == "nt":
    from state_guard import create_private
else:
    def create_private(path):
        path.mkdir(mode=0o700)


def initialize(vault):
    config = config_file()
    runtime = config.parent
    for path in (vault, config):
        if (not path.is_absolute() or ".." in path.parts or windows_alias(path)
                or str(path).startswith(("//", "\\\\")) or ":" in str(path)[len(path.anchor):]):
            raise ValueError("Choose absolute local paths.")
    if config.name != "retrieval.config.json":
        raise ValueError("Use retrieval.config.json for a new runtime.")
    for left, right in ((vault, ROOT), (runtime, ROOT), (vault, runtime)):
        if left.is_relative_to(right) or right.is_relative_to(left):
            raise ValueError("Keep vault, runtime and plugin separate.")
    with pinned_directories(vault.parent), pinned_directories(runtime.parent):
        if vault.exists() or runtime.exists():
            raise ValueError("Use new folders only.")
        create_private(runtime)
        create_private(vault)
        with pinned_directories(vault), pinned_directories(runtime):
            state = runtime / "state"
            Retrieval(root=vault, state=state, allowed=("01_Wiki",), excluded=())
            for name in ("00_Raw", "01_Wiki", "02_Archive", "03_Operations",
                         "04_Prompts_&_Skills", "05_Identity", "Projects"):
                (vault / name).mkdir(mode=0o700)
            for relative in ("01_Wiki/index.md", "04_Prompts_&_Skills/wiki-note-template.md"):
                template = ROOT / "skills/onboard/assets/wiki" / relative
                with (vault / relative).open("xb") as target:
                    target.write(template.read_bytes())
            with config.open("x", encoding="utf-8") as target:
                json.dump(dict(root=str(vault), state=str(state), allow=["01_Wiki"], exclude=[]), target)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--new-vault", required=True, type=Path)
    args = parser.parse_args()
    try:
        initialize(args.new_vault)
    except (OSError, ValueError, RuntimeError):
        sys.exit("Setup stopped. Check permissions, path lengths and separate unused folders. Inspect any partial setup.")
    print("Open the new vault in Obsidian. Only 01_Wiki is selected. Restart the plugin. Indexing is off.")
