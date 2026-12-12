from unittest import TestCase
from unittest.mock import patch

from . import partner, teaching_audit as t


class AlignmentTests(TestCase):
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
