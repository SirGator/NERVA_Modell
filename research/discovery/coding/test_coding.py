from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from ..engine import Inconclusive
from ..lab.learner import read, decode
from . import agent, check_level, check_patch, compiler, controls, verify
from .program import Space, comparisons
from .repair import RepairSpace, install, repair, replace_function, suite

ROOT = Path(__file__).parent
FROZEN = ROOT / "frozen"
FIXTURE = ROOT / "fixture"


def compare_files(test, actual, stored):
    def files(path):
        return {p.relative_to(path): sha256(p.read_bytes()).digest()
                for p in path.rglob("*") if p.is_file() and "__pycache__" not in p.parts
                and p.name != "SHA256SUMS"}
    test.assertEqual(files(actual), files(stored))


class Coding(unittest.TestCase):
    def test_from_empty_project_across_process_restarts(self):
        with tempfile.TemporaryDirectory() as output:
            for i in range(5):
                subprocess.run([sys.executable, "-B", "-m", "discovery.coding", output, "--",
                                sys.executable, "-B", "-m", "discovery.coding.world", str(i)],
                               stdout=subprocess.DEVNULL, check=True, cwd=ROOT.parents[1])
            compare_files(self, Path(output), FROZEN)

    def test_independent_results_and_plasticity_controls(self):
        self.assertEqual(verify.evaluate(FROZEN), json.loads((ROOT / "scores.json").read_text()))
        ablations = controls.compare(FROZEN)
        self.assertEqual(ablations, json.loads((ROOT / "controls.json").read_text()))
        for task in ablations["tasks"][2:]:
            self.assertFalse(any(row["fitting"] for row in task["without_new_modules"]))

    def test_all_drafts_executions_and_motor_decisions(self):
        tests = comparisons()
        previous = []
        corrected = 0
        for path in sorted(FROZEN.glob("task_*")):
            saved = json.loads((path / "memory.json").read_text())
            space = Space(tests, previous)
            version = 0
            seen = set()
            for row in saved["records"]:
                programs = space.layer(row["before"])
                candidates = [programs[i] for i in row["candidates"]]
                self.assertEqual(row["version"], version)
                file = path / f"draft_{version:02}.py"
                predictions = compiler.execute(file, candidates[0], tests, row["inputs"], candidates[1:])
                self.assertEqual(predictions,
                                 [[space.evaluate(p, xs) for xs in row["inputs"]] for p in candidates])
                votes = list(zip(*predictions, strict=True))
                times = [10 + r + 6 * (8 - len(set(v)))
                         for r, v in zip(row["offsets"], votes, strict=True)]
                self.assertEqual(times, row["times"])
                action = times.index(min(times))
                self.assertEqual(row["action"], action)
                self.assertEqual(row["input"], row["inputs"][action])
                self.assertNotIn(tuple(row["input"]), seen)
                seen.add(tuple(row["input"]))
                self.assertEqual(row["predicted"], predictions[0][action])
                if row["predicted"] != row["observed"]:
                    corrected += 1
                    version += 1
            self.assertEqual((path / "solution.py").read_bytes(),
                             (path / f"draft_{version:02}.py").read_bytes())
            survivors = read(decode(saved["network"]), saved["previous"])
            previous.append(space.layer(saved["depth"])[survivors[0]])
        self.assertEqual(corrected, 20)

    def test_actual_repair_and_application_boundary(self):
        with tempfile.TemporaryDirectory() as out:
            copy = Path(out)
            project = copy / "project"
            shutil.copytree(FIXTURE, project, ignore=shutil.ignore_patterns("__pycache__"))
            result = repair(project / "telemetry.py", "peak_surplus", project / "examples.json",
                            copy / "evidence", check="check_telemetry.py", apply=True)
            self.assertEqual((result["before"], result["after"]), (False, True))
            compare_files(self, copy, ROOT / "repaired")
        scores = check_patch.evaluate(ROOT)
        self.assertEqual(scores, json.loads((ROOT / "patch_scores.json").read_text()))
        self.assertEqual(scores["before"]["public"]["correct"], 6)
        for group in scores["after"].values():
            self.assertEqual(group["correct"], group["total"])

    def test_other_project_reuses_unchanged_repair_agent(self):
        with tempfile.TemporaryDirectory() as out:
            copy = Path(out)
            project = copy / "project"
            shutil.copytree(ROOT / "level/fixture", project,
                            ignore=shutil.ignore_patterns("__pycache__"))
            result = repair(project / "gauge.py", "loss", project / "cases.json",
                            copy / "evidence", check="check_gauge.py", apply=True)
            self.assertEqual((result["before"], result["after"]), (False, True))
            compare_files(self, copy, ROOT / "level/repaired")
        scores = check_level.evaluate(ROOT)
        self.assertEqual(scores, json.loads((ROOT / "level/scores.json").read_text()))
        self.assertEqual(scores["before"]["public"]["correct"], 15)
        for group in scores["after"].values():
            self.assertEqual(group["correct"], group["total"])

    def test_failed_checks_preserve_original(self):
        with tempfile.TemporaryDirectory() as out:
            work = Path(out)
            module = work / "sensor.py"
            original = b"def read(values):\n    return 17\n"
            module.write_bytes(original)
            data = work / "examples.json"
            data.write_text("[[[2,1],1],[[1,2],2],[[3],3],[[2,-1],-1]]")
            test = work / "check.py"
            test.write_text("import unittest\nclass Test(unittest.TestCase):\n"
                            "    def test_reject(self):\n        self.fail('withheld requirement')\n")
            self.assertFalse(suite(module, original, test.name))
            # With only these four cases the last item and the smallest
            # suffix still agree. Refuse an ambiguous edit before testing it.
            with self.assertRaisesRegex(Inconclusive, "distinguishable"):
                repair(module, "read", data, work / "uncertain", check=test.name, apply=True)
            self.assertEqual(module.read_bytes(), original)
            data.write_text("[[[2,1],1],[[1,2],2],[[3],3],[[2,-1],-1],[[-1,3],3]]")
            with self.assertRaisesRegex(Inconclusive, "project checks failed"):
                repair(module, "read", data, work / "report", check=test.name, apply=True)
            self.assertEqual(module.read_bytes(), original)
            module.write_bytes(original + b"# edit\n")
            with self.assertRaisesRegex(ValueError, "changed"):
                install(module, original, b"")
            self.assertEqual(module.read_bytes(), original + b"# edit\n")

    def test_recall_rejects_modified_file(self):
        with tempfile.TemporaryDirectory() as out:
            project = Path(out)
            shutil.copytree(FROZEN / "task_000", project / "task_000")
            (project / "task_000/solution.py").write_text("raise Exception()\n")
            with self.assertRaisesRegex(ValueError, "disagree"):
                agent.load(project)

    def test_repair_keeps_syntax_and_indentation(self):
        original = b'def keep(samples):\r\n\t"""unit"""\r\n\treturn 0\r\n\n# tail\n'
        source = "def solve(values):\n    return values[0]\n"
        edit = replace_function(original, "keep", source)
        self.assertEqual(edit, original.replace(b"return 0", b"values = samples\r\n\treturn values[0]"))
        with self.assertRaises(ValueError):
            replace_function(original, "absent", source)

    def test_dependency_of_patch_on_acquired_programs(self):
        _, ast = check_patch.recover(ROOT)
        context, _ = agent.load(FROZEN)
        self.assertIn(ast[2], context.known)
        cold = RepairSpace(context.tests)
        records = json.loads((ROOT / "repaired/evidence/report.json").read_text())["memory"]["records"]
        self.assertFalse(any(r["fitting"] for r in controls.consistent(cold, records)))


if __name__ == "__main__":
    unittest.main()
