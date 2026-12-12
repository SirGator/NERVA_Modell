"""Independent checks for feedback provenance and the matched history contrast."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from .history import compare
from .run import KEYS
from .sequence import verify_actions
from .sequence_audit import BLOCKS, score


class HistoryTests(TestCase):
    def test_equal_goals_and_reordered_foreign_probes_do_not_inflate_switches(self):
        goals = {phase: ["ab", *KEYS[1:]] for phase in BLOCKS}
        alternate = {phase: [*KEYS[1:], "ac"] for phase in BLOCKS}

        def reply(key):
            commands = []
            for phase in BLOCKS:
                for s in goals[phase]:
                    commands.extend([*("a"+key if s == "ab" else s), *[None]*(6-len(s))])
            return score(goals, commands)

        for result in compare(reply("b"), reply("c"), goals, alternate).values():
            self.assertEqual((result["distinct"], result["switched_correctly"]), (1, 1))
        for result in compare(reply("b"), reply("b"), goals, alternate).values():
            self.assertEqual((result["distinct"], result["switched_correctly"]), (1, 0))

    def test_input_must_be_the_actual_preceding_action_and_visible_change(self):
        with TemporaryDirectory() as temp:
            path = Path(temp)
            events = []
            for t, key, origin in [(2,"x","extern"), (6,"backspace","extern"), (9,"r","neuronal")]:
                for delay, values in enumerate(([key], [])):
                    events.append(dict(t=t+delay, origin=origin, type="keys", values=values))
            (path/"actions.jsonl").write_text("".join(json.dumps(e)+"\n" for e in events))
            first = dict(phase="probe", trial=0, slot=0, t=1, seen=4, decided=5, ready=8,
                         captured=12, sampled=14, input_start=1, input_end=4,
                         sent="r", port=17, base="blank", answer="actual")
            second = dict(phase="probe", trial=0, slot=1, t=15, seen=16, decided=17, ready=18,
                          captured=19, sampled=20, input_start=8, input_end=12,
                          sent=None, copy=17, before="blank", after="actual")
            steps = [("probe", 0, 0, "x"), ("probe", 0, 1, "q")]
            with patch("echo.sequence.schedule", return_value=steps):
                def verify(**changes):
                    return verify_actions(path, [first, dict(second, **changes)], dict(clock=0,seed=10))
                self.assertEqual(verify(), 6)
                for bad in (dict(copy=23), dict(after="target"), dict(input_start=4), dict(input_end=16)):
                    with self.assertRaisesRegex(ValueError, "feedback"):
                        verify(**bad)
