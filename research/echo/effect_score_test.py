"""E7b scoring fixtures. No learned vectors or terminal screenshots."""
import json
from unittest import TestCase

from .effect_score import ACTIVE, CHANCE, SIZE, WORDS, overlap, score


def example():
    rows, forecasts, positions = [], [], []
    for trial, word in enumerate((*WORDS, *reversed(WORDS))):
        actions = [*word,"ret"] + [None]*(5-len(word))
        offset = (trial//4*4+WORDS.index(word))*ACTIVE
        active = list(range(offset,offset+ACTIVE))
        for slot,key in enumerate(actions):
            net = dict(active=active if slot == len(word)+1 else [])
            if key == "ret":
                positions.append(len(rows))
                net["choice"] = 26
            rows.append(dict(phase="var", trial=trial, slot=slot, sent=key, net=net, i=256+len(rows)))
            v = [0.]*SIZE
            if key == "ret":
                for c in active:
                    v[c] = 1.
            forecasts.append(v)
    return rows, forecasts, positions


class EffectScoreTests(TestCase):
    def test_strict_wins_across_two_distinct_blocks(self):
        rows,v,positions = example()
        result = score(rows,v)
        json.dumps(result,allow_nan=False)
        self.assertTrue(result["complete"])
        self.assertEqual((result["scored"],result["hits"],result["overlap"]), (8,8,80))
        self.assertEqual(result["valid"]["group_hits"],4)
        self.assertEqual(result["invalid"]["group_hits"],4)
        for block,perms in zip(result["blocks"],result["permutations"],strict=True):
            self.assertEqual((perms["observed"],perms["at_least"],perms["total"]),(4,1,24))
            self.assertEqual(perms["histogram"],[9,8,6,0,1])
            for t in block["trials"]:
                self.assertEqual(t["forecast_row"],256+positions[t["trial"]])
                self.assertEqual(t["observation_row"],t["forecast_row"]+1)
                self.assertEqual(t["margin"],80)
                self.assertEqual(t["scores"],{w:80*(w==t["word"]) for w in WORDS})

    def test_flat_predictions_have_no_strict_hits_or_index_advantage(self):
        rows,v,_ = example()
        result = score(rows,[[.5]*SIZE for _ in v])
        self.assertEqual((result["hits"],result["ties"],result["group_ties"]), (0,8,8))
        self.assertEqual(result["overlap"],CHANCE)
        self.assertEqual(result["permutations"][1]["fraction"],1.)
        self.assertEqual(result["permutations"][1]["histogram"],[24,0,0,0,0])

    def test_partial_cutoff_tie_weights_even_high_indices_fairly(self):
        values = [1.]*79+[0.]*(SIZE-81)+[.1,.1]
        ids = [*range(79),SIZE-1]
        self.assertEqual(overlap(values,ids),79.5)
        self.assertEqual(overlap(values[::-1],[SIZE-1-i for i in ids]),79.5)

    def test_one_constant_vector_can_win_at_most_once_per_block(self):
        rows,v,positions = example()
        for i in positions:
            v[i] = v[positions[0]]
        result = score(rows,v)
        self.assertEqual(result["blocks"][0]["hits"],1)
        self.assertEqual(result["permutations"][0]["histogram"],[0,24,0,0,0])
        self.assertEqual(result["blocks"][1]["hits"],0)
        self.assertEqual(result["blocks"][1]["ties"],4)

    def test_strict_group_comparison_is_against_both_other_words(self):
        rows,v,positions = example()
        a,b,c = positions[:3]
        v[a] = [left+right for left,right in zip(v[a],v[b],strict=True)]
        v[b] = v[c]
        result = score(rows,v)
        first,second = result["blocks"][0]["trials"][:2]
        self.assertTrue(first["tie"] and first["group_hit"])
        self.assertEqual(first["leaders"],["ls","pwd"])
        self.assertEqual((second["margin"],second["group_margin"]),(-80,-80))
        self.assertEqual((result["valid"]["hits"],result["valid"]["group_hits"]),(2,3))
        self.assertEqual(result["group_rate"],7/8)

    def test_scoring_uses_forecast_before_the_effect(self):
        rows,v,positions = example()
        for i in positions:
            v[i],v[i+1] = v[i+1],v[i]
        result = score(rows,v)
        self.assertEqual(result["hits"],0)
        self.assertEqual(result["ties"],8)

    def test_bad_enter_or_image_marks_whole_comparison_missing(self):
        for issue in ("missing_enter","multiple_enter","no_following_window","unverified_enter",
                      "incomplete_image","invalid_active_channels","invalid_forecast","missing_forecast"):
            with self.subTest(issue=issue):
                rows,v,positions = example()
                i = positions[0]
                ids = rows[i+1]["net"]["active"]
                if issue == "missing_enter":
                    rows[i]["sent"] = None
                if issue == "multiple_enter":
                    rows[i+1]["sent"] = "ret"
                if issue == "no_following_window":
                    rows[i]["sent"],rows[5]["sent"] = None,"ret"
                if issue == "unverified_enter":
                    rows[i]["origin"] = "extern"
                if issue == "incomplete_image":
                    ids.pop()
                if issue == "invalid_active_channels":
                    ids[0] = ids[1]
                if issue == "invalid_forecast":
                    v[i][3] = float("nan")
                if issue == "missing_forecast":
                    v[i].pop()
                result = score(rows,v)
                json.dumps(result,allow_nan=False)
                self.assertFalse(result["complete"])
                self.assertEqual(result["blocks"][0]["issues"],[dict(trial=0,reason=issue)])
                self.assertEqual((result["scored"],result["hits"]),(4,4))
                self.assertIsNone(result["blocks"][0]["overlap"])
                self.assertIsNone(result["permutations"][0]["fraction"])

    def test_duplicate_word_or_changed_row_order(self):
        rows,v,_ = example()
        rows[0]["sent"],rows[1]["sent"] = "z","q"
        self.assertEqual(score(rows,v)["blocks"][0]["issues"][0]["reason"],"incomplete_word_set")
        rows[6]["trial"] = 2
        self.assertEqual(score(rows,v)["blocks"][0]["issues"][0]["reason"],"wrong_trial_order")

    def test_mixed_directories_or_truncated_archive(self):
        rows,v,_ = example()
        with self.assertRaisesRegex(ValueError,"48 rows"):
            score(rows[:-1],v)
        rows[24]["phase"] = "home"
        with self.assertRaisesRegex(ValueError,"one terminal"):
            score(rows,v)
