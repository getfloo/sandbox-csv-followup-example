from contextlib import redirect_stdout
from hashlib import sha256
import io
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from analyze import analyze
import replay as r


class Replay(unittest.TestCase):
    def setUp(self):
        quiet = redirect_stdout(io.StringIO())
        quiet.__enter__()
        self.addCleanup(quiet.__exit__, None, None, None)

    def test_saved_result_after_workspace_removal(self):
        waits = []
        execute = subprocess.check_output
        with patch.object(subprocess, "check_output", wraps=execute) as calls:
            report = r.local_run(True, waits.append)
        self.assertEqual(waits, [60, 60])
        self.assertEqual(calls.call_count, 3)
        self.assertEqual(calls.call_args.args[0][-2:], ["--customer", "North"])
        dirs = {call.kwargs["cwd"] for call in calls.call_args_list}
        self.assertEqual(len(dirs), 1)
        self.assertFalse(dirs.pop().exists())
        with TemporaryDirectory() as d:
            path = Path(d) / "return.csv"
            r.save(report, path)
            self.assertEqual(sha256(path.read_bytes()).hexdigest(),
                             "ee16ffb8a9d4e4ca5c6d9e0e9e7d77bf6f1932c46bc5ee67719b0aaddbbe523f")

    def test_original_two_turn_command(self):
        waits = []
        self.assertIsNone(r.local_run(False, waits.append))
        self.assertEqual(waits, [])

    def test_same_length_substitution_during_wait(self):
        with TemporaryDirectory() as d:
            path = Path(d) / "sales.csv"
            def write(name, data):
                (path.parent / name).write_bytes(data)

            def change(_):
                path.write_bytes(path.read_bytes().replace(b"50000", b"50001"))

            def run(question, flag, digest):
                return json.dumps(analyze(path, "2026-09", "2026-10", question, digest))

            with self.assertRaisesRegex(ValueError, "CSV changed"):
                r.verify(write, run, self.fail, change, True)

    def test_selection_and_exact_export(self):
        writes = []
        def stub(*args):
            self.assertEqual(args[1:3], ("--sha256", r.SOURCE))
            if args[0] == "without":
                self.assertEqual(args[-1], "North")
            return json.dumps(dict(r.TURNS)[args[0]])
        with self.assertRaisesRegex(ValueError, "invalid CSV output"):
            r.verify(lambda name, data: writes.append(name), stub, lambda name: r.REPORT[:-1],
                     lambda seconds: None, True)
        self.assertEqual(writes, ["sales.csv", "analyze.py"])

    def test_wrong_units_fail_before_wait(self):
        with self.assertRaisesRegex(ValueError, "unexpected result"):
            r.verify(lambda *args: None, lambda *args: '{"North": -500}', self.fail, self.fail, True)

    def test_existing_export_is_preserved(self):
        with TemporaryDirectory() as d:
            path = Path(d) / "prior.csv"
            path.write_bytes(b"prior")
            with self.assertRaises(FileExistsError):
                r.save(r.REPORT, path)
            self.assertEqual(path.read_bytes(), b"prior")


if __name__ == "__main__":
    unittest.main()
