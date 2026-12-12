from unittest import TestCase
from unittest.mock import patch

from . import partner, teaching_audit as t


class AlignmentTests(TestCase):
    def test_conflict_phase_stops_at_last_press_of_eighth_post(self):
        # A silent window separates posts. The fourth key after the time
        # threshold for reply 7 already belongs to post 9.
        posts = ["aadd"]*6 + ["aaaa", "aaad", "dada"]
        rows = [dict(sent=[k] if k else []) for post in posts for k in [*post, ""]]
        turns = []
        for i, post in enumerate(posts):
            step = 5*i+4
            turns.append(t.followup(dict(post=post, submitted=step, visible_step=step+3,
                                         first_100ms=step+3), rows))
        self.assertEqual(turns[6]["post_ack"], "aadd")
        full = t.outcomes(turns)
        phases = t.conflict_phases(turns, rows)
        early = phases["false_label_phase"]
        self.assertEqual(early["after_100ms"], dict(hits=0, complete=0, missing=2))
        self.assertEqual(early["next_post"], dict(hits=0, complete=1, missing=1))
        self.assertEqual(early["already_chosen"], {"1": 1, "None": 1})
        self.assertEqual(early["distance_to_balance"], [None, None])
        self.assertEqual(phases["truthful_phase"], t.outcomes(turns[8:]))
        self.assertEqual(full, t.outcomes(turns))
        self.assertEqual(full["after_100ms"], dict(hits=1, complete=1, missing=1))
        # A partial ninth post is outside the first phase as well.
        self.assertEqual(t.conflict_phases(turns[:8], rows[:41])["false_label_phase"], early)

    def test_first_eligible_window_and_last_in_phase_are_inclusive(self):
        rows = [dict(sent=[k] if k else []) for k in ["a", "", "d", "a", "", "d", "d"]]
        turn = dict(submitted=1, first_100ms=2, visible_step=3)
        result = t.followup(turn, rows)
        self.assertEqual((result["next"], result["post_ack"], result["prior_keys"]),
                         ("dadd", "dadd", 0))
        self.assertEqual(t.followup(turn, rows[:-1])["post_ack"], "dad")
        self.assertEqual(t.followup(dict(turn, first_100ms=None), rows)["post_ack"], "")

    def test_exact_threshold_does_not_borrow_keys_from_free_practice(self):
        rows = [dict(t=i*1_000_000, decided=i*1_000_000+500_000, sent=[] if c=="-" else [c])
                for i, c in enumerate("aaaa-daad", 1)]
        room = dict(model="local", min_reply_ms=1200)
        choices = partner.scaffold("aaaa")
        fields = dict(id=1, mode="external_ad_scaffold")
        events = [dict(type="start", **room),
                  dict(type="request", received=4_700_000, t=4_700_000, text="aaaa", choices=choices, **fields),
                  dict(type="reply", ready=5_000_000, due=5_900_000, t=5_900_000, text=choices[0],
                       fallback=None, **fields),
                  dict(type="shown", id=1, t=5_900_000), dict(type="stop")]
        # Window 9 would complete the draft, but the chat ends after 8.
        with patch.object(t.reply_pixels, "detect", return_value=(7, "guest_then_reply", 5, 40)):
            turn, = t.trace(None, room, rows, events, 8)
            self.assertEqual((turn["first_100ms"], turn["post_ack"], turn["next"]), (6, "daa", "daa"))
            self.assertEqual(turn["prior_keys"], 1)
            events[3]["t"] += 1
            later, = t.trace(None, room, rows, events, 8)
            self.assertEqual((later["first_100ms"], later["post_ack"]), (7, "aa"))
            rows[6]["t"] = rows[5]["decided"] - 1
            with self.assertRaisesRegex(ValueError, "out-of-order"):
                t.trace(None, room, rows, events, 8)

    def test_incomplete_followup_and_elapsed_posts(self):
        def event(post, nxt, later):
            return dict(post=post, next=nxt, post_ack=later, prior_keys=1)
        result = t.outcomes([event("aaaa","aaad","aadd"), event("aaad","dada","ada"),
                             event("dada","dddd","dddd"), event("dddd","a","")])
        self.assertEqual(result["next_post"], dict(hits=1, complete=2, missing=1))
        self.assertEqual(result["after_100ms"], dict(hits=1, complete=1, missing=2))
        self.assertEqual(result["distance_to_balance"], [2,1,None])
        self.assertEqual(result["censored"], 1)

    def test_visibility_post_and_threshold_are_different(self):
        rows = [dict(t=i*1_000_000, decided=i*1_000_000+500_000, sent=[c])
                for i,c in enumerate("aaaddadad",1)]
        room = dict(model="local", min_reply_ms=1200)
        events = [dict(type="start", **room)]
        for n, post in enumerate(["aaad","dada"], 1):
            sent = n*4_000_000+755_000
            fields = dict(id=n, mode="external_ad_scaffold")
            choices = partner.scaffold(post)
            events.extend([dict(type="request", received=sent, t=sent, choices=choices, text=post, **fields),
                           dict(type="reply", ready=sent+900_000, due=sent+1_200_000, t=sent+1_200_000,
                                text=choices[0], fallback=None, **fields),
                           dict(type="shown", id=n, t=sent+1_205_000)])
        events.append(dict(type="stop"))
        with patch.object(t.reply_pixels, "detect", side_effect=[(6,"example",5,40),(None,"cutoff",9,None)]):
            a,b = t.trace(None,room,rows,events,9)
        self.assertTrue(a["between_images"])
        self.assertEqual(a["prior_keys"],1)
        self.assertEqual(a["first_100ms"],7)
        self.assertEqual(a["visible_index"],5)
        self.assertEqual(a["post_ack"],"dad")
        self.assertIsNone(b["visible_index"])
        self.assertIsNone(b["between_images"])
        events[2]["t"] -= 1
        with self.assertRaisesRegex(ValueError, "timing"):
            t.trace(None, room, rows, events, 9)
