from unittest import TestCase

from .inputs import HASHES, SYMBOLS, TRAIN, VIEWS, compare, load, receptors


class VisualInputs(TestCase):
    def test_native_archives_are_replayable(self):
        for name in HASHES:
            data = load(name)
            self.assertEqual(len(data),70)
            for view in VIEWS:
                self.assertEqual(data[view,"-"],())
                self.assertEqual(len({data[view,k] for k in SYMBOLS}),4)
            for k in SYMBOLS:
                self.assertEqual(data["move",k],data["base",k])
            repeats = [r for r in compare(data,data) if r["repeated"]]
            self.assertEqual([r["view"] for r in repeats], ["move"]*4)

    def test_silence_and_ties_are_not_classified(self):
        data = load("still")
        trials = compare(data,dict.fromkeys(data,()))
        self.assertTrue(all(r["tie"] and not r["correct"] for r in trials))
        self.assertEqual(receptors({}),[])
        with self.assertRaises(ValueError):
            receptors({"32":-1})

    def test_any_training_collision_is_a_repeat(self):
        data = load("still")
        test = dict(data)
        test["bold","m"] = data[TRAIN[-1],"i"]
        row, = [r for r in compare(data,test) if r["view"]=="bold" and r["key"]=="m"]
        self.assertTrue(row["repeated"])
        self.assertFalse(row["correct"])
