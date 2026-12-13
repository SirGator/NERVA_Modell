"""H199. Physical copies, exact glyph matches and paired damping checks."""
from pathlib import Path
import unittest
from unittest.mock import patch

from . import damped_audit
from . import feedback_exploration as study


EXAMPLES = {"l":[1, 7], "s":[2, 8], "r":[5]}


def window(role, *, copy=None, sent=None, active=(), raw=0, damped=False, slot=0):
    executed = [] if copy is None else [copy]
    sent = [] if sent is None else [sent]
    mask = [key == copy for key in study.k.PORTS]
    drive = [raw-128*int(damped) if flag else 0 for flag in mask]
    local = dict(active=list(active), drive=drive, fired=[i for i, v in enumerate(drive) if v >= 8])
    return dict(role=role, executed=executed, sent=sent, trial=9, task=8, slot=slot,
                image="image", sensor="sensor", external=[],
                net=dict(keys=sent, local=local, bins=[dict(copy=mask)]))


class ExplorationTests(unittest.TestCase):
    def test_incoming_key_and_external_proposal_are_not_own_exploration(self):
        first = window("observe", copy="r", active=EXAMPLES["r"], raw=8)
        first["external"] = ["l"]
        first["net"]["keys"] = ["r"]
        rows = [first, window("observe", active=EXAMPLES["l"]),
                window("own", sent="s"), window("feedback", copy="s", active=EXAMPLES["s"])]
        self.assertEqual(study.keys(rows, EXAMPLES),
                         dict(sent=["s"], matched=["s"], copies=0, repeated=0,
                              occurrences={"s":1}, matching={"s":1}))
        # The incoming physical copy can affect the cell despite being outside
        # the count of new free decisions in this arm.
        self.assertEqual(study.check_frozen(rows, False), {"r":1})

    def test_match_uses_prior_key_and_exact_active_set(self):
        rows = [window("own", sent="l", active=EXAMPLES["l"]),
                window("own", copy="l", sent="s", active=EXAMPLES["s"]),
                window("own", copy="s", sent="l", active=EXAMPLES["s"]),
                window("own", copy="l", sent="l", active=[1, 7, 9]),
                window("own", copy="l", sent="ret", active=[1]),
                window("feedback", copy="ret", active=EXAMPLES["l"])]
        self.assertEqual(study.keys(rows, EXAMPLES),
                         dict(sent=["l","s"], matched=["s"], copies=4, repeated=1,
                              occurrences={"l":3,"s":1,"ret":1}, matching={"s":1}))

    def test_closing_match_counts_but_is_not_a_repeat_opportunity(self):
        closing = window("feedback", copy="l", active=EXAMPLES["l"])
        closing["net"]["keys"] = ["l"]
        episode = [window("observe"), window("own", sent="l"),
                   window("own", copy="l", sent="l", active=EXAMPLES["l"]), closing]
        result = study.keys(episode*2, EXAMPLES)
        self.assertEqual((result["copies"], result["repeated"]), (2, 2))
        self.assertEqual(result["matching"], {"l":4})
        self.assertEqual(result["occurrences"], {"l":4})

    def test_missing_or_unpaired_outcome_is_rejected(self):
        tap = window("own", sent="l")
        for rows in ([tap], [tap, window("feedback", copy="s")],
                     [tap, window("observe", copy="l")],
                     [tap, window("feedback", copy="l", sent="l")],
                     [window("observe", sent="r")], [window("own", copy="r")]):
            with self.subTest(rows=len(rows)), self.assertRaises(ValueError):
                study.keys(rows, EXAMPLES)

    def test_damping_cut_includes_both_edges(self):
        for damped in (False, True):
            for drive in (7, 8, 135, 136):
                r = window("own", copy="l", raw=drive, damped=damped)
                expected = {"l":1} if drive in (8, 135) else {}
                with self.subTest(damped=damped, drive=drive):
                    self.assertEqual(study.check_frozen([r], damped), expected)
        other = window("own", copy="l", raw=136)
        j = study.k.PORTS.index("s")
        other["net"]["local"]["drive"][j] = 8
        other["net"]["local"]["fired"].append(j)
        self.assertEqual(study.check_frozen([other], False), {})

    def test_incorrect_copy_or_firing_is_rejected(self):
        bad = window("own", copy="l", raw=8)
        bad["net"]["local"]["fired"] = []
        with self.assertRaises(ValueError):
            study.check_frozen([bad], False)
        bad = window("own", copy="l", raw=8)
        bad["net"]["bins"][0]["copy"] = [False]*len(study.k.PORTS)
        with self.assertRaises(ValueError):
            study.check_frozen([bad], False)

    def test_report_keeps_arms_and_endpoint_groups_separate(self):
        def experiment(root, phase):
            damped = root.name == "H199"
            arms, rows = {}, []
            if phase == "train":
                for arm, key in (("view","l"), ("reset","s")):
                    episode = [window("observe") for _ in range(6)]
                    episode.extend(window("own") for _ in range(9))
                    episode.extend([window("own", sent=key),
                                    window("feedback", copy=key, active=EXAMPLES[key], raw=8, damped=damped)])
                    rows.extend(dict(r, arm=arm) for r in episode*8)
                    arms[arm] = {"own":{"keys":{key:8}}}
            else:
                for arm in ("view", "reset"):
                    for n in ("4", "8"):
                        key = "l" if n == "4" else "s"
                        episode = [window("preview"), window("own", sent=key),
                                   window("own", sent=key if not damped else None, copy=key, raw=135, damped=damped),
                                   window("own", copy=key if not damped else None)]
                        episode.extend(window("own") for _ in range(13))
                        rows.extend(dict(r, arm=arm+n) for r in episode*6)
                        arms[arm+n] = dict(primary=int(n), transfer=arm, first=key)
            return [], dict(arms=arms, manifest_sha256=phase), rows

        identity = dict(parent="start", iso="debian", setup="views", dims=29)
        with patch.object(study.probe, "probes", return_value=(EXAMPLES,"ref")), \
                patch.object(study.feedback_prepare, "verify", return_value=identity), \
                patch.object(study.damped_feedback, "verify", return_value=identity), \
                patch.object(study, "archive", side_effect=experiment), patch("builtins.print"):
            result = study.measure(Path("synthetic"))["experiments"]
        for name in ("H197", "H199"):
            for arm, key in (("view","l"), ("reset","s")):
                data = result[name]["arms"][arm]
                self.assertEqual(data["matched"], [key])
                self.assertEqual(data["train_cut"], {key:8})
                for n, letter in (("4","l"), ("8","s")):
                    trial = data["tests"][n]
                    self.assertEqual(trial["affected"], {letter:6})
                    self.assertEqual((trial["primary"], trial["transfer"], trial["first"]), (int(n), arm, letter))
                    self.assertEqual((trial["copies"], trial["repeated"]), (12, 6) if name == "H197" else (6, 0))


class FirstChangeTests(unittest.TestCase):
    def test_first_released_change_ends_the_shared_input_prefix(self):
        def prefix(damped):
            preview = window("observe", copy="r", raw=8, damped=damped)
            preview["net"]["keys"] = [] if damped else ["r"]
            return [preview, window("own", sent="l", slot=6),
                    window("own", copy="l", raw=135, sent=None if damped else "l", damped=damped, slot=7),
                    dict(image="post-divergence data must not be read")]
        value = damped_audit.first_change(prefix(True), prefix(False))
        self.assertEqual(value, dict(index=2, slot=7, trial=9, base=["l"], damped=[],
                                     original=[study.k.PORTS.index("l")], remaining=[]))

    def test_equal_output_even_if_one_spike_disappears(self):
        for drive in (7, 8, 135, 136):
            original = window("feedback", copy="s", raw=drive, slot=16)
            damped = window("feedback", copy="s", raw=drive, slot=16, damped=True)
            self.assertIsNone(damped_audit.first_change([damped], [original]))

    def test_unmatched_inputs_or_extra_local_change_at_divergence_are_rejected(self):
        original = window("own", copy="l", raw=8, sent="l")
        for field in ("sensor", "image", "task", "role", "external", "executed"):
            damped = window("own", copy="l", raw=8, damped=True)
            damped[field] = "changed"
            with self.subTest(field=field), self.assertRaises(ValueError):
                damped_audit.first_change([damped], [original])
        for field in ("drive", "fired", "active"):
            damped = window("own", copy="l", raw=8, damped=True)
            damped["net"]["local"][field] = [1]
            with self.subTest(field=field), self.assertRaises(ValueError):
                damped_audit.first_change([damped], [original])
