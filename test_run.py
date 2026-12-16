import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).parent.resolve()


class TestCLI(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def file(self, name, content):
        p = self.root / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(
            content if isinstance(content, str) else json.dumps(content),
            encoding="utf-8",
        )
        return str(p)

    def check(self, status, *args):
        p = subprocess.run(
            [sys.executable, str(HERE / "run.py"), *args],
            cwd=HERE,
            text=True,
            capture_output=True,
            timeout=10,
        )
        self.assertEqual(p.returncode, status, p.stderr + p.stdout)
        return json.loads(p.stdout)

    def test_examples(self):
        result = self.check(1, *["examples/template.env", "examples/staging.env"])
        self.assertIn("duplicate", json.dumps(result["issues"]))

    def test_hidden(self):
        a = self.file("a", "X=\nY=")
        b = self.file("b", "export X='private-value # text'\nY= # missing")
        report = self.check(1, a, b)
        self.assertNotIn("private-value", str(report))
        self.assertEqual(len(report["issues"]), 1)
        self.check(0, a, b, "--optional", "Y")

    def test_strict(self):
        a = self.file("a", "K=")
        self.check(1, a, self.file("b", "K=#abc\nEXTRA=yes"), "--strict")

    def test_invalid(self):
        b = self.file("b", 'X="private-value')
        self.assertNotIn(
            "private-value", str(self.check(2, "examples/template.env", b))
        )
