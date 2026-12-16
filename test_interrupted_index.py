"""Notes caught in an interrupted index run must not keep their old search text.

`Backend` models the pinned backend's behaviour that matters here: it records a note's
digests before writing its search text, skips notes whose digests match, completes notes
that have no search text yet, and adds a permalink to its staged copies."""
from contextlib import closing
import hashlib
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from test_runtime import make_app

NOTE = 'notes/target/answer.md'


def sha(data):
    return hashlib.sha256(data).hexdigest()


class Backend:
    def __init__(self, app):
        self.app, self.search, self.passes, self.stop_at = app, {}, 0, None

    def __call__(self, *args):
        self.passes += 1
        stage = self.app.state/'staging'
        files = {p.relative_to(stage).as_posix(): p for p in stage.rglob('*') if p.is_file()}
        changed = set()
        with closing(sqlite3.connect(self.app.state/'bm'/'memory.db')) as db:
            rows = {r[0]: r[1:] for r in db.execute('SELECT file_path, checksum, sync_checksum FROM entity')}
            for name in rows.keys() - files.keys():
                db.execute('DELETE FROM entity WHERE file_path=?', (name,))
                self.search.pop(name, None)
            for name, path in files.items():
                data = path.read_bytes()
                if sha(data) in rows.get(name, ()):
                    continue
                path.write_bytes(b'---\npermalink: main/x\n---\n' + data)
                db.execute('DELETE FROM entity WHERE file_path=?', (name,))
                db.execute('INSERT INTO entity(project_id,file_path,checksum,sync_checksum) VALUES(1,?,?,?)',
                           (name, sha(path.read_bytes()), sha(data)))
                changed.add(name)
            db.commit()
        if self.passes == self.stop_at:
            raise RuntimeError('interrupted')
        for name in files:
            if name in changed or name not in self.search:
                self.search[name] = (self.app.root/name).read_text(encoding='utf-8')
        return ''


class InterruptedIndex(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.app = make_app(tmp.name)
        self.backend = Backend(self.app)
        self.journal = self.app.state/'pending.json'
        self.receipt = self.app.state/'receipt.json'
        for n in range(3):
            self.write(f'notes/other-{n}.md', f'other {n}')
        self.index()

    def write(self, name, text):
        (self.app.root/name).write_text(text, encoding='utf-8', newline='\n')

    def index(self, stop_at=None, health='complete'):
        """Returns the number of backend passes; stop_at interrupts that pass."""
        self.backend.passes, self.backend.stop_at = 0, stop_at
        with patch.object(self.app, 'backend', side_effect=self.backend), \
                patch.object(self.app, 'backend_results', return_value=[]), \
                patch('ox_retrieval.inspect_index', return_value={'status': health, 'reason': 'ready'}):
            if stop_at or health != 'complete':
                with self.assertRaises(RuntimeError):
                    self.app.index()
                self.assertFalse(self.receipt.exists())
            else:
                self.app.index()
                self.assertTrue(self.receipt.exists())
                self.assertFalse(self.journal.exists())
                self.assertEqual(self.backend.search, {name: (self.app.root/name).read_text(encoding='utf-8')
                                                       for name in self.app.inventory()})
        return self.backend.passes

    def digests(self):
        with closing(sqlite3.connect(self.app.state/'bm'/'memory.db')) as db:
            return dict(db.execute('SELECT file_path, rowid FROM entity'))

    def test_normal_runs_take_one_pass(self):
        self.assertEqual(self.index(), 1)
        self.write(NOTE, 'second version')
        self.assertEqual(self.index(), 1)

    def test_interrupted_edit_is_repaired_once(self):
        self.write(NOTE, 'second version')
        before = self.digests()
        self.index(stop_at=1)
        self.assertEqual(self.index(), 2)
        after = self.digests()
        self.assertEqual({n for n in before if before[n] == after[n]}, {f'notes/other-{n}.md' for n in range(3)})
        self.assertEqual(self.index(), 1)

    def test_untouched_notes_survive_repeated_interruptions(self):
        # The staged copies carry an added permalink; that alone must not mark them as edited.
        for n in range(5):
            self.write(f'notes/new-{n}.md', f'new {n}')
        self.index(stop_at=1)
        rows = self.digests()
        for _ in range(3):
            self.assertEqual(self.index(stop_at=1), 1)
            self.assertEqual(self.digests(), rows)
        self.assertEqual(self.index(), 1)

    def test_interrupted_repair_is_repeated(self):
        self.write(NOTE, 'second version')
        self.index(stop_at=1)
        self.index(stop_at=1)
        self.assertEqual(self.index(), 2)

    def test_repair_is_not_repeated_once_the_note_is_out_of_the_index(self):
        self.write(NOTE, 'second version')
        self.index(stop_at=1)
        self.index(stop_at=2)
        self.assertEqual(self.index(), 1)

    def test_edit_after_an_interrupted_first_index_of_that_note(self):
        self.write('notes/new.md', 'first')
        self.index(stop_at=1)
        self.write('notes/new.md', 'second')
        self.index(stop_at=1)
        self.index()

    def test_removed_note_that_returns_is_repaired(self):
        (self.app.root/NOTE).unlink()
        self.index(stop_at=1)
        self.write(NOTE, 'returned with new text')
        self.assertEqual(self.index(), 2)

    def test_both_names_of_a_moved_note_are_repaired(self):
        (self.app.root/NOTE).rename(self.app.root/'notes/moved.md')
        self.index(stop_at=1)
        self.assertIn('notes/moved.md', self.journal.read_text(encoding='utf-8'))
        self.assertEqual(self.index(), 2)

    def test_uppercase_suffix_is_repaired(self):
        self.write('notes/UPPER.MD', 'first')
        self.index()
        self.write('notes/UPPER.MD', 'second')
        self.index(stop_at=1)
        self.assertEqual(self.index(), 2)

    def test_state_left_by_an_older_interrupted_version_is_repaired(self):
        self.write(NOTE, 'second version')
        self.index(stop_at=1)
        self.journal.unlink()
        self.assertEqual(self.index(), 2)

    def test_unreadable_journal_repeats_every_note_and_touches_nothing_else(self):
        outside = self.app.state/'outside.md'
        outside.write_text('keep', encoding='utf-8')
        for raw in ('{', '[]', '{"schema":1,"notes":["../outside.md"]}', '{"schema":1,"notes":[7]}'):
            with self.subTest(raw=raw):
                self.write(NOTE, raw)
                self.index(stop_at=1)
                self.journal.write_text(raw, encoding='utf-8')
                if 'outside' in raw:
                    self.write(NOTE, "edited again")  # a valid record naming only a foreign path
                self.assertEqual(self.index(), 2)
                self.assertEqual(outside.read_text(encoding='utf-8'), 'keep')

    def test_unreadable_journal_with_empty_staging_still_repairs(self):
        self.write(NOTE, 'second version')
        self.index(stop_at=1)
        for path in list((self.app.state/'staging').rglob('*.md')):
            path.unlink()
        self.journal.write_text('{', encoding='utf-8')
        self.assertEqual(self.index(), 2)

    def test_incomplete_result_keeps_the_record(self):
        self.write(NOTE, 'second version')
        self.index(health='incomplete')
        self.assertEqual(self.index(), 2)


if __name__ == '__main__':
    unittest.main()
