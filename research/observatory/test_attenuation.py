"""Cross-check treatment identifiability and the published free01 replay."""

from unittest import TestCase

from .attenuation import ARCHIVE, emitted, read, verify


class AttenuationTests(TestCase):
    def test_published_results(self):
        self.assertEqual(verify(read(ARCHIVE)), 38853)

    def test_weight_selected_by_source(self):
        weights = [(i, 0.5 if i == 256 else 1.5) for i in range(256, 361)]
        counts = [(i, 3 if i == 256 else int(i == 257)) for i, _ in reversed(weights)]
        self.assertEqual(emitted(weights, counts), 0.75)
        with self.assertRaises(ValueError):
            emitted(weights, counts + [counts[0]])
        with self.assertRaises(ValueError):
            emitted(weights, [(i, 0) for i, _ in weights])

    def test_changed_couplings_are_detected(self):
        for key in ("donor", "source", "prefix"):
            data = read(ARCHIVE)
            data["ages"][3][key] = "different"
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "lineage"):
                verify(data)

    def test_replay_checks_cut_and_weight_controls(self):
        for key in ("cut_added", "cut_excitatory"):
            data = read(ARCHIVE)
            data["ages"][3]["setup"]["edits"][key]["blocked"] += 1
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "partition"):
                verify(data)
        data = read(ARCHIVE)
        data["ages"][3]["setup"]["weights"]["half"][0] += 1
        with self.assertRaisesRegex(ValueError, "transfer"):
            verify(data)

    def test_balance_is_bound_to_measured_contacts(self):
        data = read(ARCHIVE)
        data["motor"]["segments"][2]["changes"]["inhibitory"] += 1
        with self.assertRaisesRegex(ValueError, "inventory"):
            verify(data)
        data = read(ARCHIVE)
        data["visual"]["segments"][1]["phases"][2]["ltd_raw"] += 1
        with self.assertRaisesRegex(ValueError, "imbalance"):
            verify(data)

    def test_frozen_interventions_must_remain_frozen(self):
        data = read(ARCHIVE)
        data["ages"][2]["blocks"][1]["arms"]["current"]["changes"] += 1
        with self.assertRaisesRegex(ValueError, "learning"):
            verify(data)
