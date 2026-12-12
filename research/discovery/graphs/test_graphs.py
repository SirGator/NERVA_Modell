"""Regenerate the hybrid reference and test its boundaries."""
import json
from pathlib import Path
import random
import shutil
import subprocess
import sys
import tempfile
import unittest

from ..coding.autofix import fix
from ..coding.test_coding import compare_files
from ..engine import Inconclusive
from . import agent, compiler, controls, language, verify

HERE = Path(__file__).parent
FROZEN = HERE / "frozen"


class Graphs(unittest.TestCase):
    def test_from_empty_across_processes(self):
        with tempfile.TemporaryDirectory() as output:
            for i, kind in enumerate(("pairs", "names", "names")):
                subprocess.run([sys.executable, "-B", "-m", "discovery.graphs", output, kind, "--",
                                sys.executable, "-B", "-m", "discovery.graphs.world", str(i)],
                               stdout=subprocess.DEVNULL, check=True, cwd=HERE.parents[1])
            compare_files(self, Path(output), FROZEN)
            first = Path(output) / "task_000"
            original = (first / "solution.py").read_text()
            (first / "solution.py").write_text(original + "\n")
            with self.assertRaisesRegex(ValueError, "script differs"):
                agent.load(Path(output))
            (first / "solution.py").write_text(original)
            file = first / "memory.json"
            file.write_text(json.dumps(dict(json.loads(file.read_text()), parent="changed")))
            with self.assertRaisesRegex(ValueError, "history"):
                agent.load(Path(output))

    def test_actual_repair(self):
        with tempfile.TemporaryDirectory() as output:
            project = Path(output) / "project"
            shutil.copytree(HERE / "fixture", project)
            result = fix(project, "check_build.py", Path(output) / "report", apply=True)
            self.assertEqual((result["module"], result["examples"]), ("planner.py", 16))
            compare_files(self, Path(output), HERE / "repaired")
            with self.assertRaises(Inconclusive):
                fix(project, "check_build.py", Path(output) / "repeat", apply=True)

    def test_observations_and_unseen_cases(self):
        self.assertEqual(controls.compare(), json.loads((HERE / "controls.json").read_text()))
        self.assertEqual(verify.evaluate(), json.loads((HERE / "scores.json").read_text()))

    def test_compiled_readout(self):
        patterns, known, _ = agent.load(FROZEN)
        rng = random.Random(59041)
        inputs = [agent.graph(rng, n) for n in range(1, 8)]
        for i, (kind, program) in enumerate(known):
            space = language.Space(kind, patterns, known[:i])
            solution = FROZEN / f"task_{i:03}" / "solution.py"
            values, = compiler.execute(solution, [program], inputs)
            self.assertEqual(values, [space.evaluate(program, x) for x in inputs])

    def test_word_boundaries_and_validation(self):
        nodes = list("abcdefg")
        self.assertEqual(agent.words("pairs", nodes, [["g", "g"]]), [-32768]*3 + [-32767])
        self.assertEqual(agent.words("names", [], []), [-32768])
        for bad in [["b", "a"], ["a", "a"], ["z"]]:
            with self.assertRaises(ValueError):
                agent.words("names", nodes, bad)
        for wrong in [dict(nodes=nodes + ["x"]), dict(edges=[["a", "z"]]),
                      dict(left=["z"]), dict(nodes=["a", "a"])]:
            data = dict(nodes=nodes, edges=[], left=[], right=[])
            with self.assertRaises(ValueError):
                agent.validate({**data, **wrong})
