"""The session-report builder: home-folder warnings, delegate briefs and clock times."""
import copy
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

SKILL = Path(__file__).resolve().parent/'skills'/'session-report'
BUILDER = SKILL/'scripts'/'build_report.py'
BRIEF = {'do': 'Draft the reply.', 'done': 'A draft is ready.'}


def report(*items, **top):
    return {'id': 'demo', 'title': 'Demo', 'brand': 'neutral', 'owner': 'Sam', 'headline': 'One item done',
            'lede': 'Invented data.', 'figures': [{'value': '1', 'label': 'item'}], 'sources': ['invented'],
            'groups': [{'id': 'a', 'title': 'Work', 'items': list(items)}], **top}


def run(data, **env):
    """(exit code, stderr, page or None)"""
    with tempfile.TemporaryDirectory() as tmp:
        src, out = Path(tmp)/'data.json', Path(tmp)/'out.html'
        src.write_text(json.dumps(data), encoding='utf-8')
        done = subprocess.run([sys.executable, str(BUILDER), str(src), str(out)], capture_output=True, text=True,
                              env=dict(os.environ, **env))
        return done.returncode, done.stderr, out.read_text(encoding='utf-8') if out.is_file() else None


def build(detail):
    code, err, page = run(report(['done', 'Item', detail]))
    return code, err, page is not None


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


class DelegateBriefs(unittest.TestCase):
    def test_open_items_need_a_usable_brief(self):
        good = (BRIEF, {**BRIEF, 'ask': 'Before sending.', 'yours': 'Send it.', 'files': ['a.md']}, {'none': 'Waits on a supplier.'})
        bad = ({}, {'do': 'x'}, {'done': 'x'}, {**BRIEF, 'none': 'x'}, {**BRIEF, 'who': 'x'}, {**BRIEF, 'files': []}, {'none': ''}, 'text')
        for state in ('pending', 'owner'):
            for brief in good:
                with self.subTest(state=state, brief=brief):
                    self.assertEqual(run(report([state, 'Item', 'Waits.', brief]))[:2], (0, ''))
            for brief in bad:
                with self.subTest(state=state, brief=brief):
                    self.assertEqual(run(report([state, 'Item', 'Waits.', brief]))[0], 1)
            self.assertEqual(run(report([state, 'Item', 'Waits.']))[0], 1)

    def test_open_items_offer_one_copy_prompt_wording(self):
        code, err, page = run(report(['pending', 'Item', 'Waits.', BRIEF]))
        self.assertEqual(code, 0, err)
        for label in ('Copy prompt', 'Select all shown', 'Preview'):
            self.assertIn(label, page)
        self.assertNotRegex(page, r'>Delegate<|Codex|Claude')  # the page serves any agent

    def test_done_items_take_no_brief(self):
        self.assertEqual(run(report(['done', 'Item', 'Finished.', BRIEF]))[0], 1)

    def test_brief_text_cannot_leave_the_data_block(self):
        page = run(report(['pending', 'Item', 'Waits.', {**BRIEF, 'do': '</script><img src=x onerror=alert(1)>'}]))[2]
        self.assertNotIn('</script><img', page)

    def test_documented_example_builds(self):
        text = (SKILL/'references'/'data-format.md').read_text(encoding='utf-8')
        self.assertEqual(run(json.loads(re.search(r'```json\n(.*?)```', text, re.S)[1]))[:2], (0, ''))


class ClockTimes(unittest.TestCase):
    PLAN = 'The delivery window opens at 18:00 UTC.'

    def check(self, change):
        data = report(['done', 'D', 'Counted 09:30 UTC.'], ['pending', 'P', 'Waits.', dict(BRIEF)], date='2030-04-08')
        change(data)
        return run(copy.deepcopy(data), REPORT_NOW='2030-04-08T10:00:00+00:00')[0]

    def test_future_times_are_refused_only_in_what_is_reported_as_done_or_read(self):
        def item(n, value):
            return lambda d: d['groups'][0]['items'][n].__setitem__(2, value)
        stage = {'name': 'S', 'note': self.PLAN}
        cases = ((lambda d: None, 0), (item(0, self.PLAN), 1), (lambda d: d.update(lede=self.PLAN), 1),
                 (lambda d: d.update(sources=[self.PLAN]), 1), (lambda d: d.update(stages=[{**stage, 'state': 'done'}]), 1),
                 (item(1, self.PLAN), 0), (lambda d: d['groups'][0]['items'][1][3].update(do=self.PLAN), 0),
                 (lambda d: d.update(stages=[{**stage, 'state': 'next'}]), 0))
        for n, (change, code) in enumerate(cases):
            with self.subTest(case=n):
                self.assertEqual(self.check(change), code)


if __name__ == '__main__':
    unittest.main()
