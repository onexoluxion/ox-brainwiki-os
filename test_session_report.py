"""The session-report builder warns about home-folder paths and still builds the page."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

BUILDER = Path(__file__).resolve().parent/'skills'/'session-report'/'scripts'/'build_report.py'


def build(detail):
    data = {'id': 'demo', 'title': 'Demo', 'brand': 'neutral', 'owner': 'Sam', 'headline': 'One item done',
            'lede': 'Invented data.', 'figures': [{'value': '1', 'label': 'item'}], 'sources': ['invented'],
            'groups': [{'id': 'a', 'title': 'Work', 'items': [['done', 'Item', detail]]}]}
    with tempfile.TemporaryDirectory() as tmp:
        src, out = Path(tmp)/'data.json', Path(tmp)/'out.html'
        src.write_text(json.dumps(data), encoding='utf-8')
        run = subprocess.run([sys.executable, str(BUILDER), str(src), str(out)], capture_output=True, text=True)
        return run.returncode, run.stderr, out.is_file()


class HomePathWarning(unittest.TestCase):
    def test_home_paths_warn_but_build(self):
        for path in ('C:\\Users\\sam\\notes.md', 'C:/Users/sam/notes.md', '/Users/sam/notes.md', '/home/sam/notes.md',
                     '/c/Users/sam/notes.md', '/mnt/c/Users/sam/notes.md', 'file:///Users/sam/notes.md',
                     'path:/Users/sam/notes.md'):
            with self.subTest(path=path):
                code, err, built = build(f'Saved to `{path}`.')
                self.assertEqual((code, built), (0, True), err)
                self.assertIn('WARNING: home-folder path', err)

    def test_other_paths_stay_quiet(self):
        for path in ('docs/report.html', 'https://example.com/home/page', 'D:/Work/notes.md',
                     '/Users/Shared/notes.md', 'C:\\Users\\Public\\notes.md', 'C:/Users/<name>/notes.md'):
            with self.subTest(path=path):
                self.assertEqual(build(f'See `{path}`.'), (0, '', True))


if __name__ == '__main__':
    unittest.main()
