"""Put the runtime folders on sys.path for the repo-root tests, acceptance scripts and benchmarks.

The connector lives in apps/brainwiki (entry points) and packages/retrieval_core (shared
modules). Modules keep their top-level names, so tests patch them by bare name.
"""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
APP_DIR = ROOT/'apps'/'brainwiki'
CORE_DIR = ROOT/'packages'/'retrieval_core'

for _folder in (CORE_DIR, APP_DIR):
    if str(_folder) not in sys.path:
        sys.path.insert(0, str(_folder))
