"""A read-only check on the captured model response and a takeover boundary."""

import gzip
import json
import unittest

from .view import interpret, render
from .vm import HERE


class TestView(unittest.TestCase):
    def test_operator(self):
        with gzip.open(HERE / "results/journal.jsonl.gz", "rt") as file:
            events = [json.loads(row) for row in file]
        hundred = next(i for i, e in enumerate(events) if e.get("result", {}).get("step") == 100)
        history = events[: hundred + 1]
        state = interpret(history)
        self.assertEqual(len(state["ticks"]), 100)
        self.assertEqual(state["intent"], "Taste b")
        self.assertEqual(state["applied"], state["intent"])
        manual = interpret(
            history + [{"kind": "control", "state": "take"}, {"kind": "manual", "action": "left"}]
        )
        self.assertEqual((manual["source"], manual["applied"]), ("Bediener", "Links"))
        self.assertEqual(manual["ticks"], state["ticks"])
        cancel = interpret(history[:-1] + [dict(history[-1], applied=None)])
        self.assertEqual(cancel["applied"], "Unterdrückt")
        self.assertEqual(cancel["intent"], state["intent"])
        self.assertEqual(render(cancel, None).size, (1400, 920))


if __name__ == "__main__":
    unittest.main()
