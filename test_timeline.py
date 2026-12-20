import json
import pathlib
import subprocess
import sys
import tempfile
import unittest
from timeline import merge, parse_event, MAX_LINE

class TimelineTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = pathlib.Path(tmp.name)

    def file(self, name, raw):
        path = self.root / name
        path.write_bytes(raw)
        return path

    def test_offsets_and_stable_ties(self):
        a = self.file("a", b'{"at":"2026-12-20T12:30:00+05:30","label":"first"}\n\n')
        b = self.file("b", b'{"at":"2026-12-20T07:00:00Z","label":"second"}\n{"at":"2026-12-20T06:00:00Z","label":"early"}\n')
        self.assertEqual([label for _, label in merge([a,b])], ["early", "first", "second"])

    def test_rejects_naive_timestamp(self):
        with self.assertRaisesRegex(ValueError, "offset"):
            parse_event(b'{"at":"2026-12-20T12:30:00","label":"test"}')

    def test_limits_lines(self):
        with self.assertRaisesRegex(ValueError, "exceeds"):
            merge([self.file("large", b" " * (MAX_LINE + 1))])

    def test_error_includes_line_and_no_partial_output(self):
        a = self.file("mixed", b'{"at":"2026-12-20T07:00:00Z","label":"ok"}\nnot json\n')
        p = subprocess.run([sys.executable, str(pathlib.Path(__file__).with_name("timeline.py")), str(a)], capture_output=True, text=True)
        self.assertEqual((p.returncode, p.stdout), (2, ""))
        self.assertIn("mixed:2", p.stderr)

    def test_cli_sample(self):
        root = pathlib.Path(__file__).parent
        p = subprocess.run([sys.executable, str(root/"timeline.py"), str(root/"api.jsonl"), str(root/"worker.jsonl")], capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stderr)
        rows = [json.loads(line) for line in p.stdout.splitlines()]
        self.assertEqual([r["label"] for r in rows], ["API received demo job", "Worker picked up demo job", "Worker completed demo job"])

if __name__ == "__main__":
    unittest.main()
