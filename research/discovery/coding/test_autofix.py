from pathlib import Path
import shutil
import tempfile
import unittest

from ..engine import Inconclusive
from .autofix import HERE, diagnose, fix


class Locate(unittest.TestCase):
    def test_numeric_applications_from_tests_only(self):
        for root, name, target in [(HERE, "telemetry", "peak_surplus"), (HERE / "level", "gauge", "loss")]:
            with self.subTest(name=name), tempfile.TemporaryDirectory() as output:
                project = Path(output) / "project"
                shutil.copytree(root / "fixture", project)
                result = fix(project, f"check_{name}.py", Path(output) / "report", apply=True)
                self.assertEqual(result["function"], target)
                original = root / "repaired/project" / f"{name}.py"
                self.assertEqual((project / original.name).read_bytes(), original.read_bytes())
                with self.assertRaises(Inconclusive):
                    diagnose(project, f"check_{name}.py")

    def test_ambiguous_origins_and_invalid_check(self):
        with tempfile.TemporaryDirectory() as output:
            project = Path(output) / "project"
            project.mkdir()
            src = project / "example.py"
            src.write_text("def f(x):\n    return x[0]\n\ndef g(x):\n    return f(x)\n")
            original = src.read_bytes()
            (project / "check.py").write_text(
                "import unittest\nfrom example import g\n"
                "class Check(unittest.TestCase):\n"
                "    def test_g(self):\n        self.assertEqual(g([2]), 3)\n")
            with self.assertRaisesRegex(Inconclusive, "unique"):
                fix(project, "check.py", Path(output) / "report", apply=True)
            with self.assertRaises(ValueError):
                diagnose(project, "../check.py")
            self.assertEqual(src.read_bytes(), original)
