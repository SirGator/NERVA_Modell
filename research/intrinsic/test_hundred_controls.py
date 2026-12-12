"""Small H100 control checks without compiling or creating a network."""
from copy import deepcopy
from tempfile import TemporaryDirectory
from pathlib import Path
import unittest

from .hundred_controls import ROOT, compare, cpu, require_exact, validate, variants


def window():
    return dict(start=1, end=40000, neurons=100260, synapses=500384, keys=[], motor=[0, 0],
                bins=[dict(core=[0]*8, traffic=[0]*64, copy=[False, False], motor=[0, 0],
                           motor_arrivals=[0, 0], integrated=0, ever=0, visual=0, visual_arrivals=0,
                           signature=["0"]*8, movement=0., increase=0, decrease=0, us=1)
                      for _ in range(4)])


class Controls(unittest.TestCase):
    def test_isolated_changes(self):
        src = (ROOT / "examples/hundred.rs").read_text()
        models = variants(src)
        self.assertEqual(len(set(models.values())), 6)
        self.assertEqual(models["base"], src)
        for name, text in models.items():
            self.assertEqual("thread::scope(" in text, name != "serial")
            self.assertEqual("cell.plastic.weights = weights;" in text, name == "frozen")
            self.assertEqual("let long = 17;" in text, name == "short")
            self.assertEqual(".into_iter().take(2).enumerate()" in text, name == "near")
            self.assertEqual("VisionEncoder::new(8, 8," in text, name == "coarse")
        with self.assertRaises(ValueError):
            variants(src.replace("let long = n / AREAS + 17;", "let long = 15;"))

    def test_timing_and_choices_are_distinct(self):
        original = [window(), window()]
        changed = deepcopy(original)
        changed[0]["bins"][1]["us"] += 1
        require_exact(original, changed)
        changed[1]["bins"][2]["motor"] = [1, 0]
        with self.assertRaises(ValueError):
            require_exact(original, changed)
        report = compare(original, changed)
        self.assertEqual(report["changed_choices"], [])
        self.assertEqual(report["differences"]["motor"], dict(count=1, first_window=2, first_tick=7))

    def test_degree_and_copy(self):
        net = window()
        net["synapses"] = 300384
        net["bins"][0].update(core=[1]+[0]*7, integrated=1, copy=[False, True])
        net["bins"][1]["traffic"][0] = 2
        for b in net["bins"]:
            b["ever"] = 1
        rows = [dict(executed=["d"])]
        validate([net], rows, 100000, 2)
        with self.assertRaises(ValueError):
            validate([net], [dict(executed=[])], 100000, 2)
        net["bins"][1]["traffic"][0] += 1
        with self.assertRaises(ValueError):
            validate([net], rows, 100000, 2)

    def test_cpu_checks_state_even_when_outputs_match(self):
        class Fake:
            def run(self, label, binary, n, rows, save):
                save.write_bytes(binary)
                return [window()], 1

        with TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError, "CPU end state mismatch"):
                cpu(Fake(), {"base": b"A", "serial": b"B"}, [], 100000, 3, Path(tmp))
