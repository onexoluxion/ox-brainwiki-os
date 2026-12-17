"""What an operator copies from the docs must work: script paths exist, and the backup exclusions exclude."""
from pathlib import Path
import os
import re
import shutil
import subprocess
import tempfile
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



@unittest.skipUnless(shutil.which('git'), 'needs git')
class BackupExclusions(unittest.TestCase):
    def test_guide_lines_keep_agent_folders_out_of_a_git_backup(self):
        guide = (ROOT/'skills/onboard/SKILL.md').read_text(encoding='utf-8')
        section = guide.split('### Keep working folders out of backups', 1)[1].split('\n### ', 1)[0]
        lines = re.search(r'```text\n(.*?)```', section, re.S).group(1)
        left_out = ('chrome-profile/Default/Cookies', 'task/work/chrome-desktop/Default/Cookies', '.claude/worktrees/a/01_Wiki/note.md')
        kept = ('01_Wiki/note.md', '01_Wiki/chrome-profile-setup.md', '.claude/settings.json', '00_Raw/capture.md')
        with tempfile.TemporaryDirectory() as tmp:
            vault = Path(tmp).resolve()
            for name in left_out + kept:
                (vault/name).parent.mkdir(parents=True, exist_ok=True)
                (vault/name).write_text('invented', encoding='utf-8')
            (vault/'.gitignore').write_text(lines, encoding='utf-8')
            env = {k: v for k, v in os.environ.items() if not k.startswith('GIT_')}

            def git(*args):
                return subprocess.run(['git', '-C', str(vault), '-c', 'core.excludesFile=', *args], env=env, check=True, capture_output=True, text=True).stdout
            git('init', '-q')
            git('add', '-A')
            self.assertEqual(sorted(git('ls-files').split()), sorted(kept + ('.gitignore',)))


if __name__ == '__main__':
    unittest.main()
