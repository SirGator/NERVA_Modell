import unittest

from .lesson import process
from .spacing import ARMS, LAGS, demonstrations, practice, units


class SpacingTests(unittest.TestCase):
    def test_constant_pairings_with_both_starts(self):
        self.assertEqual(LAGS,(50,150,300,450,600))
        self.assertEqual(len(set(ARMS)),10)
        schedule = iter(units())
        for arm in ARMS:
            self.assertEqual(next(schedule),(arm,"training","lesson",12,"wrong",arm))
            self.assertEqual(next(schedule),(arm,"immediate","blind",12,arm,None))
            seen = []
            practice(arm,12,lambda j,c,d:seen.append((c,d)))
            pair = [("x","a"),("xx","d")]
            self.assertEqual(seen,(pair if arm.startswith("x") else pair[::-1])*6)
        self.assertEqual(list(schedule),[])
        with self.assertRaises(ValueError):
            demonstrations("x100")

    def test_no_spacing_in_free_or_blind_processes(self):
        for phase,save,lag in (("free","dest",150),("blind",None,300),("lesson","dest",900),
                               ("lesson","dest",50.0),("lesson","dest",True)):
            with self.assertRaises(ValueError), process("missing","source",phase,save,lag=lag):
                self.fail()


class AuditTests(unittest.TestCase):
    def test_timing_and_unannounced_changes(self):
        from unittest.mock import patch
        from . import spacing_audit as audit
        from .order_audit_test import fixture
        with patch("echo.order_audit_test.units",units), \
                patch("echo.order_audit_test.demonstrations",demonstrations):
            rows,blocks = fixture()
        for row in rows:
            row.update(shown=1,shown_demo=1+int(row["arm"][1:])*1000 if row["phase"]=="lesson" else 1)
        common = dict(seed=7811,layout="normal",iso="debian",blank="b",templates={},mislead=12)
        prior = dict(**common,binary="old",rows=544,hashes={"journal.jsonl":"journal"},
                     checkpoints=dict(wrong="initial"))
        meta = dict(**common,spacing=True,lesson=True,source="demonstration",model=None,digest=None,
                    parent_binary="old",parent_journal="journal",rows=240,units=blocks,
                    lags={arm:int(arm[1:]) for arm in ARMS},
                    checkpoints={"wrong":"initial",**{a:a for a in ARMS}})
        self.assertEqual(audit.schedule(meta,prior,rows,"initial"),blocks)
        with self.assertRaises(ValueError):
            audit.schedule(dict(meta,lags={**meta["lags"],"x150":300}),prior,rows,"initial")
        rows[0]["shown_demo"] -= 1
        with self.assertRaisesRegex(ValueError,"interval"):
            audit.schedule(meta,prior,rows,"initial")

    def test_reference_compares_both_starts_including_neural_activity(self):
        from .spacing_audit import match
        fields = ("stage","phase","cue","example","before","after","stimulus","demonstration",
                  "answer","port","sent","net")
        now = [dict(arm=c+"300",**dict.fromkeys(fields,j)) for c in "xy" for j in range(24)]
        old = [dict(r,arm=r["arm"][0]+"1") for r in now]
        states = {c+"300":dict(sha256=c) for c in "xy"}
        earlier = {c+"1":c for c in "xy"}
        self.assertEqual(len(match(now,old,states,earlier)),2)
        old[-1]["net"] = -1
        with self.assertRaisesRegex(ValueError,"control"):
            match(now,old,states,earlier)
