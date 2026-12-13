"""H251. No unearned next image or foreign feedback beyond the first changed tap."""
import unittest
from .role_retention import prefix, describe


def example():
    previous = []
    for slot in range(17):
        sent = {1:["l"],2:["s"],3:["ret"],9:["a"]}.get(slot,[])
        yield dict(slot=slot, i=136+slot, role="own" if slot else "preview", executed=previous,
                   sensor=slot, sent=sent, perturb=[], external=[],
                   net=net(sent if slot else ["p"]))
        previous = sent


def net(keys):
    return dict(keys=keys, bins=[], motor=[int(bool(keys))], quiet=dict(connected=False))


class PrefixTest(unittest.TestCase):
    def test_preview_blocked_and_command_reaches_answer(self):
        rows = list(example())
        seen = []
        def decide(image, previous):
            seen.append(previous)
            return rows[image]["net"]
        steps, change = prefix(rows, decide, True)
        self.assertIsNone(change)
        self.assertEqual(len(seen), 17)
        self.assertEqual(seen[:5], [[],[],["l"],["s"],["ret"]])
        self.assertEqual(seen[10], ["a"])
        self.assertTrue(describe(steps, change, "a")["retained"])

    def test_disagreeing_preview_ignored(self):
        rows = list(example())
        steps, change = prefix(rows, lambda i,p: net([]) if not i else rows[i]["net"])
        self.assertIsNone(change)
        self.assertEqual(steps[1]["executed"], [])

    def test_no_next_frame_on_pause_replacement_or_extra_action(self):
        rows = list(example())
        for stop,new in [(1,[]),(3,["s"]),(4,["d"]),(9,["x"]),(16,["ret"])]:
            with self.subTest(stop=stop):
                def available():
                    yield from rows[:stop+1]
                    self.fail("read beyond changed action")
                observed, change = prefix(available(), lambda i,p: net(new) if i==stop else rows[i]["net"])
                self.assertEqual(len(observed), stop+1)
                self.assertEqual(change, dict(slot=stop, old=rows[stop]["sent"],new=new))
                score = describe(observed, change, "a")
                self.assertEqual(score["same_command"], stop>=9)
                self.assertFalse(score["retained"])

    def test_corrupted_history_rejected_before_presenting_image(self):
        for field,value in (("role","preview"),("executed",["d"]),("external",["a"]),
                            ("perturb",["backspace"]),("slot",5)):
            rows = list(example())
            rows[9][field] = value
            def decide(i,p):
                self.assertLess(i, 9)
                return rows[i]["net"]
            with self.assertRaises(ValueError):
                prefix(rows,decide)
        with self.assertRaises(ValueError):
            prefix(rows[:8],decide)

    def test_reference_checks_even_unreleased_proposals(self):
        with self.assertRaises(ValueError):
            prefix(example(),lambda i,p: net([]), True)
