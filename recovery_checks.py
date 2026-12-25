"""Run separately from the original six analysis tests."""
from contextlib import closing
from pathlib import Path
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from recovery import REPORT, SOURCE, initialize, publish, download


class Access(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "app.db"
        self.tokens = initialize(self.path)
        for project in ("north", "south"):
            publish(self.path, project, 1, SOURCE, REPORT)

    def change(self, sql, *args):
        with closing(sqlite3.connect(self.path)) as conn, conn:
            conn.execute(sql, args)

    def test_recover_in_another_process(self):
        script = """import sys
from recovery import download
sys.stdout.buffer.write(download(sys.argv[1], sys.stdin.read(), 'north', 1, 10))
"""
        p = subprocess.run([sys.executable, "-B", "-c", script, str(self.path)],
                           input=self.tokens["ann"].encode(), capture_output=True, timeout=10, check=True)
        self.assertEqual(p.stdout, REPORT)

    def test_same_bytes_do_not_grant_access(self):
        self.assertEqual(download(self.path, self.tokens["ben"], "south", 1, 5), REPORT)
        with self.assertRaises(PermissionError):
            download(self.path, self.tokens["ben"], "north", 1, 5)

    def test_missing_or_unknown_session(self):
        for token in ("", "unknown"):
            with self.assertRaises(PermissionError):
                download(self.path, token, "north", 1, 1)

    def test_expired_at_boundary(self):
        with self.assertRaises(PermissionError):
            download(self.path, self.tokens["ann"], "north", 1, 60)

    def test_revoked_after_success(self):
        self.assertEqual(download(self.path, self.tokens["ann"], "north", 1, 1), REPORT)
        self.change("DELETE FROM grants WHERE user='ann'")
        with self.assertRaises(PermissionError):
            download(self.path, self.tokens["ann"], "north", 1, 2)

    def test_same_revision_changed_source(self):
        self.change("UPDATE current SET source='other' WHERE project='north'")
        with self.assertRaises(PermissionError):
            download(self.path, self.tokens["ann"], "north", 1, 2)

    def test_stale_or_unpublished_revision(self):
        self.change("UPDATE current SET revision=2 WHERE project='north'")
        for revision in (1, 2):
            with self.assertRaises(PermissionError):
                download(self.path, self.tokens["ann"], "north", revision, 2)
        with self.assertRaisesRegex(ValueError, "stale"):
            publish(self.path, "north", 1, SOURCE, REPORT)
        publish(self.path, "north", 2, SOURCE, REPORT)
        self.assertEqual(download(self.path, self.tokens["ann"], "north", 2, 3), REPORT)

    def test_changed_export_same_length(self):
        self.change("UPDATE exports SET body=? WHERE project='north'", REPORT.replace(b"10000", b"10001"))
        with self.assertRaisesRegex(ValueError, "changed export"):
            download(self.path, self.tokens["ann"], "north", 1, 1)


if __name__ == "__main__":
    unittest.main()
