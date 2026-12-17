"""Drawing isolation, measured room graph and pixel alignment."""

import ast
import unittest

from . import analysis, capture


class TransferTests(unittest.TestCase):
    def test_only_renderer_changed(self):
        def without_draw(source):
            root = ast.parse(source)
            functions = [node for node in ast.walk(root)
                         if isinstance(node, ast.FunctionDef) and node.name == "draw"]
            self.assertEqual(len(functions), 1)
            functions[0].body.clear()
            return ast.dump(root)
        original = (capture.fixture.HERE / "guest.py").read_text()
        for variant in capture.VARIANTS:
            rendered = capture.guest_source(variant)
            self.assertNotEqual(rendered, original)
            self.assertEqual(without_draw(rendered), without_draw(original))
        with self.assertRaises(ValueError):
            capture.guest_source("other")

    def test_shift_detects_changed_border_or_content(self):
        width, height = 8, 8
        data = bytearray((17, 34, 41) * (width * height))
        data[3 * (2 * width + 2)] = 127
        translated = bytearray((17, 34, 41) * (width * height))
        translated[3 * (3 * width + 3)] = 127
        def error_count():
            return analysis.translation_errors(data, translated, width, height, 1, 1, 1)
        self.assertEqual(error_count(), 0)
        translated[0] += 1
        self.assertEqual(error_count(), 1)
        translated[3 * (3 * width + 3)] = 16
        self.assertEqual(error_count(), 2)

    def test_no_observer_ids_in_replay(self):
        import csv
        with (capture.OUT / "transitions.csv").open() as file:
            table = list(csv.DictReader(file))
        for variant in capture.VARIANTS:
            start, tonic, transitions = capture.load_fixture(variant)
            self.assertIn(start, tonic)
            self.assertEqual(len(transitions), 84)
            for row in table:
                if row["variant"] != variant:
                    continue
                after, pulses = transitions[row["before"], row["action"]]
                self.assertEqual(after, row["after"])
                self.assertIn(after, tonic)
                self.assertEqual(len(pulses), int(row["pulse"]))
                self.assertTrue(all(isinstance(x, int) and isinstance(y, int) for x, y in pulses))

    def test_source_data_never_accepts_hardware_swap(self):
        from neural_scaling import runner
        archive = runner.load(capture.ARCHIVE)
        archive["sessions"][0]["records"][0]["event"]["hardware"] = -1
        result = analysis.analyze(archive)["summary.csv"][0]
        self.assertFalse(result["physical_passed"])
