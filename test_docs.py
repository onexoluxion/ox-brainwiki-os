"""Every script path an operator copies from the docs must exist in this checkout."""
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parent
DOCS = ('README.md', 'OPERATIONS.md', 'cabinet/README.md', 'skills/onboard/SKILL.md')
# `<repo>/x.py`, `python.exe x.py` / `python x.py`, a backticked `x.py <command>` and a relative `../x.py`.
PATTERNS = (
    re.compile(r'<repo>/([\w./-]+\.py)'),
    re.compile(r'python(?:\.exe)?"?\s+([\w./-]+\.py)'),
    re.compile(r'`((?:\.\./)?[\w-]+/[\w./-]+\.py)[\s`]'),
)


def referenced_scripts(doc):
    """(script, resolved path): <repo>/ and interpreter commands run from the repo root,
    backticked paths are relative to the document's folder."""
    text = (ROOT/doc).read_text(encoding='utf-8')
    bases = (ROOT, ROOT, (ROOT/doc).parent)
    return {(script, (base/script).resolve())
            for pattern, base in zip(PATTERNS, bases) for script in pattern.findall(text)}


class DocumentedPaths(unittest.TestCase):
    def test_documented_scripts_exist(self):
        checked = 0
        for doc in DOCS:
            found = referenced_scripts(doc)
            self.assertTrue(found, f'no script path found in {doc}')
            for script, path in sorted(found):
                with self.subTest(doc=doc, script=script):
                    self.assertTrue(path.is_file(), f'{doc} points at {script}, which does not exist')
                checked += 1
        self.assertGreaterEqual(checked, 4)  # the extraction itself must keep finding the entry points


if __name__ == '__main__':
    unittest.main()
