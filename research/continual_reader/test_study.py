"""Address, update, isolation, replay and command-line regressions."""

from copy import deepcopy
from fractions import Fraction
import json
import os
from pathlib import Path
import subprocess
import unittest

from capability_lab.choice import call
from role_feedback.ask import parse_text
from role_feedback.corpus import Request
from . import application, assessment, boundaries, cross, fit, prepare, verify


class Study(unittest.TestCase):
    def test_address_prefix(self):
        old = ["b", "a"]
        self.assertEqual(prepare.union(old, ["a", "d", "c"]), ["b", "a", "d", "c"])
        self.assertEqual(old, ["b", "a"])
        for x, y in ((["a", "a"], []), ([], ["b", "b"])):
            with self.assertRaises(ValueError):
                prepare.union(x, y)

    def test_shared_words_keep_support(self):
        first = dict(counts={"A": 4, "B": 2}, groups={"A": [1, 2]}, sizes=[2, 4], source="old")
        second = dict(
            counts={"A": 1, "B": 3, "C": 1},
            groups={"A": [0, 1], "B": [0, 0], "C": [1, 0]},
            sizes=[2, 3],
            source="new",
        )
        before = deepcopy((first, second))
        bank = prepare.extend(first, second)
        self.assertEqual(bank["counts"], {"A": 4, "B": 2, "C": 1})
        self.assertEqual(bank["groups"], {"A": [1, 2], "C": [3, 4]})
        self.assertEqual(bank["sizes"], [4, 7])
        self.assertEqual((first, second), before)

    def test_exposure_counts_teachers_and_restarts(self):
        rows = [[([0, 1], 1), ([0], 0)], [([0], 0)]]
        self.assertEqual(prepare.exposure(rows, [[2], [3], [4]], 6), [3, 1, 0, 1, 2, 0])
        self.assertEqual(prepare.exposure(rows, [], 3), [3, 1, 0])

    def test_rounds_do_not_change_order_of_new_lessons(self):
        active = {"keys": ["a", "b", "c", "d", "4"]}
        replay = {"keys": [str(i) for i in range(prepare.REHEARSE)]}
        plain = fit.schedule(active, None)
        extra = fit.schedule(active, replay)
        self.assertEqual(len(plain), 8)
        for a, b in zip(plain, extra, strict=True):
            self.assertEqual(a, [i for i in b if i < 5])
            self.assertEqual(sorted(b), list(range(261)))
        with self.assertRaises(ValueError):
            fit.schedule(active, active)
        with self.assertRaises(ValueError):
            fit.schedule({"keys": ["a", "a"]}, None)

    def test_equal_languages_and_tie_priority(self):
        scores = {
            k: {m: dict(full=n // 2, n=n) for m in fit.METHODS}
            for k, n in (("de", 10), ("en", 100))
        }
        self.assertEqual(assessment.choice(scores), "direct")
        scores["de"]["locked"]["full"] += 1
        scores["en"]["local"]["full"] += 9
        self.assertEqual(assessment.choice(scores), "locked")
        scores["en"]["local"]["full"] += 1
        self.assertEqual(assessment.choice(scores), "local")

    def test_anonymous_equivalence_classes(self):
        items = [(5, [(1, 2, "A")]), [5, [[1, 2, "A"]]], (None, []), (5, []), (5, [(1, 2, "B")])]
        self.assertEqual(verify.classes(items), [0, 0, 1, 2, 3])

    def test_stage_substitution(self):
        a, b = [0, []], [1, []]
        cross.consistency(dict(DD=[a], LL=[b], DL=[a], LD=[b]))
        with self.assertRaises(ValueError):
            cross.consistency(dict(DD=[a], LL=[a], DL=[[0, [[1, 2, "A"]]]], LD=[a]))

    def test_normalized_ranges(self):
        q = Request("x", "Ko\u0308ln  7am", ("köln", "7am"), ((0, 5), (7, 10)))
        self.assertEqual(boundaries.ranges(q), ((0, 4), (6, 9)))
        self.assertEqual(application.spans(q, [(0, 1, "LOCATION")]), [(0, 4, "LOCATION")])
        r = boundaries.split(parse_text(q.text), {7})
        self.assertEqual(r.terms, ("köln", "7", "am"))
        self.assertEqual(application.spans(r, [(1, 3, "DATE_TIME")]), [(6, 9, "DATE_TIME")])

    def test_character_candidates(self):
        self.assertEqual([j for j, _ in boundaries.candidates("a'B 42pm")], [1, 2, 6])
        self.assertEqual([j for j, _ in boundaries.candidates("Äße 23")], [])
        q = parse_text("Nur Wörter")
        self.assertEqual(boundaries.automatic(None, [q], {"vocab": [""]}), [q])


@unittest.skipUnless(os.getenv("NERVA_LAB"), "native contacts required")
class Native(unittest.TestCase):
    def test_progress_against_rational_model(self):
        cases = []
        for count in (0, 1, 9, 999):
            for value in (0, 0.5, 4):
                for rule in ("direct", "uniform", "local", "locked"):
                    cases.append((count, value, rule))
        jobs = [
            dict(
                op="continue",
                inputs=2,
                lessons=[[[0, 1], 1]],
                rounds=[[0]],
                prior=dict(
                    rule=rule, counts=[n], state=dict(outputs=2, rows=[[[0, x]]] if x else [[]])
                ),
            )
            for n, x, rule in cases
        ]
        replies = call(Path(os.environ["NERVA_LAB"]), "allocate", jobs)
        for (n, x, rule), rep in zip(cases, replies, strict=True):
            a = Fraction(1, 1 + n)
            if rule == "locked":
                a = Fraction(0)
            if rule == "direct":
                a = Fraction(1)
            gap = 1 + Fraction(x)
            mass = 2 * (a + 1)
            progress = min(mass, gap)
            old = progress / 4 if rule == "uniform" else a * progress / mass
            new = progress / 2 - old
            for row, expected in zip(
                rep["state"]["rows"], ((x - old, old), (-new, new)), strict=True
            ):
                for j, target in enumerate(expected):
                    self.assertAlmostEqual(dict(row).get(j, 0), float(target), places=6)
            self.assertEqual(rep["stats"][0]["clipped"], int(gap > mass))

    def test_restored_initial_edge_controls_the_competitor(self):
        state = dict(outputs=3, rows=[[], [], [], [[1, 2.0]]])
        job = dict(
            op="trajectory",
            inputs=5,
            outputs=3,
            sentences=[[[[4], 1]]],
            predecessors=[[0], [1], [2], [3]],
            rounds=[[0]],
            prior=dict(rule="locked", state=state, counts=[0, 0, 0, 3]),
        )
        other = deepcopy(job)
        other["sentences"][0][0][1] = 0
        yes, no = call(Path(os.environ["NERVA_LAB"]), "allocate", [job, other])
        self.assertEqual(yes["state"]["rows"], state["rows"] + [[]])
        self.assertEqual(yes["stats"][0]["updates"], 0)
        self.assertEqual(no["state"]["rows"][:4], state["rows"])
        self.assertEqual(no["stats"][0]["clipped"], 1)
        self.assertEqual(no["state"]["rows"][4], [[0, 1.0], [1, -1.0]])


@unittest.skipUnless(os.getenv("NERVA_CONTINUAL_CLI"), "indexed readers required")
class Interface(unittest.TestCase):
    def ask(self, *args):
        return json.loads(
            subprocess.check_output([os.environ["NERVA_CONTINUAL_CLI"], "--json", *args])
        )

    def test_matching_requests(self):
        for text, order in (
            ("Wie wird das Wetter morgen in Berlin?", ["--umgekehrt"]),
            ("What will the weather be like in Berlin tomorrow?", []),
        ):
            reply = self.ask("--vergleich", *order, text)
            self.assertNotEqual(reply["before"]["intent"], "GET_WEATHER")
            self.assertEqual(reply["after"]["intent"], "GET_WEATHER")
            self.assertEqual(
                sorted(v["role"] for v in reply["after"]["arguments"]), ["DATE_TIME", "LOCATION"]
            )
            for part in reply["after"]["arguments"]:
                self.assertEqual(part["text"], text[part["start"] : part["end"]])
            self.assertNotIn("decision", reply["after"])

    @unittest.skipUnless(
        (Path(os.getenv("NERVA_CONTINUAL", ".")) / "coarse/config.json").is_file(),
        "optional counter required",
    )
    def test_counter_changes_only_role_reader(self):
        question = "What's the weather in London at 7am?"
        for order in ([], ["--umgekehrt"]):
            ordinary = self.ask(*order, "--vergleich", "--erklaeren", question)
            alternate = self.ask(*order, "--vergleich", "--erklaeren", "--schwaecher", question)
            self.assertEqual(ordinary["before"], alternate["before"])
            a, b = ordinary["after"]["decision"], alternate["after"]["decision"]
            self.assertEqual((a["method"], b["method"]), ("local", "coarse"))
            for key in ("first", "alternate", "gap", "tokens"):
                self.assertEqual(a[key], b[key])

    def test_character_reader(self):
        text = "What's the weather in London at 7am?"
        doc = self.ask("--erklaeren", text)
        self.assertEqual(doc["intent"], "GET_WEATHER")
        self.assertEqual(doc["decision"]["tokens"][-3:], ["7", "am", "?"])
        self.assertEqual(doc["decision"]["boundaries"], "learned")
        plain = self.ask("--erklaeren", "--einfach", text)
        self.assertEqual(plain["decision"]["tokens"][-2:], ["7am", "?"])
        manual = self.ask("--tokenisiert", "--erklaeren", "Play some jazz")
        self.assertEqual(manual["decision"]["boundaries"], "manual")

    def test_invalid_queries(self):
        for bad in ["?", "a" * 4097, "x " * 257, "x\x01z"]:
            r = subprocess.run([os.environ["NERVA_CONTINUAL_CLI"], bad], capture_output=True)
            self.assertEqual(r.returncode, 2)
            self.assertNotIn(b"Traceback", r.stderr)


if __name__ == "__main__":
    unittest.main()
