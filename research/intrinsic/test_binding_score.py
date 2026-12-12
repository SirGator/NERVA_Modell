"""Small exhaustive and adversarial checks of the passive H128 statistics."""
from itertools import permutations
from unittest import TestCase

from .binding_score import TRAIN, PORTS, contrast, initial


class BindingTest(TestCase):
    def test_silence_and_shared_bias(self):
        for slot in (None, "spc", "ret", "l"):
            row = contrast(dict.fromkeys(TRAIN, [slot, "p"]))
            self.assertEqual((row["D"], row["histogram"], row["absolute_at_least"]), (0, {0: 812}, 812))
        self.assertIsNone(initial({"slots": [None]*16}))
        self.assertEqual(initial({"slots": [None, None, "backspace", "l"]}), "backspace")

    def test_extreme(self):
        forward, backward = ["l", "p"], ["p", "l"]
        row = contrast(dict(zip(TRAIN, (forward, backward, backward, forward))))
        self.assertEqual((row["D"], row["absolute_at_least"]), (8, 2))
        self.assertEqual(row["histogram"], {-8: 1, -4: 54, 0: 702, 4: 54, 8: 1})

    def test_only_crossed_changes(self):
        pairs = dict.fromkeys(TRAIN, ["l", "p"])
        pairs["crossed"] = ["p", "l"]
        self.assertEqual(contrast(pairs)["D"], 4)

    def test_independent_expansion(self):
        pairs = dict(zip(TRAIN, (["w", None], ["d", "w"], ["l", "l"], ["p", "ret"])))
        values = []
        for a, b in permutations(PORTS, 2):
            def mark(key):
                return int(key == a)-int(key == b)
            values.append(sum(s*(mark(x)-mark(y)) for s, (x, y) in zip([1, -1, -1, 1], pairs.values())))
        self.assertEqual(contrast(pairs)["histogram"], {k: values.count(k) for k in set(values)})

    def test_invalid_key_or_missing_pair(self):
        with self.assertRaises(ValueError):
            contrast(dict.fromkeys(TRAIN, ["ls", "p"]))
        with self.assertRaises(ValueError):
            contrast(dict.fromkeys(TRAIN[:3], ["l", "p"]))

    def test_parent_uses_visible_preview_and_stops_before_drift(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from observatory import journal
        from .binding_score import calibration

        with TemporaryDirectory() as tmp:
            root = Path(tmp)/"H128"
            for parent in (True, False):
                folder = (root.parent/"H124" if parent else root)/"tests"
                folder.mkdir(parents=True)
                rows = []
                for episode in (range(2, 6) if parent else range(2)):
                    for slot in range(9 if parent else 17):
                        sensor = "blank" if episode >= 4 else "text"
                        if not parent and episode == 1 and slot == 5:
                            sensor = "different"
                        rows.append(dict(i=len(rows), episode=episode, arm="fast" if parent else "start",
                                         task=8+episode%2, slot=slot, role="own" if slot else "preview",
                                         sent=[], executed=[], sensor=sensor,
                                         net=dict(motor=[], keys=[], visual_trace=[])))
                log = folder/"journal.jsonl"
                log.write_text("".join(journal.compact(r)+"\n" for r in rows))
                journal.store(folder/"meta.json", {"hashes": {log.name: journal.fingerprint(log)}})
                report = dict(protocol=folder.parent.name, replayed=True,
                              manifest_sha256=journal.fingerprint(folder/"meta.json"))
                journal.store(folder/"audit.json", report)
            self.assertEqual(calibration(root, report), [9, 5])
