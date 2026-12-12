"""Synthetic E8c branch, display and provenance checks. No guest or recorded data."""
from copy import deepcopy
from contextlib import contextmanager
from unittest import TestCase
from unittest.mock import patch

from . import order_audit as audit
from .lesson import blind
from .order import demonstrations, units


def fixture(seed=7811):
    rows,blocks = [],[]
    for pid,(arm,stage,phase,n,parent,child) in enumerate(units(),1):
        block = dict(arm=arm,stage=stage,phase=phase,start=len(rows),count=n,parent=parent,child=child,pid=pid)
        blocks.append(block)
        cues = demonstrations(arm) if child else blind(seed)
        for j,cue in enumerate(cues):
            t = (44+j+(0 if child else 12))*50_000
            net = dict(start=t+1,end=t+50_000,drive=[1.,.2],choice=0)
            target = audit.lesson.TARGET[cue]
            example = target if child else None
            answer = "a" if seed == 7811 else "d"
            rows.append(dict(i=len(rows),j=j,arm=arm,stage=stage,phase=phase,pid=pid,
                             net=net,cue=cue,expected=target,example=example,
                             misleading=False,feedback=None,reply_to=None,port=0,sent=answer,
                             before="",after="",stimulus=cue,demonstration=cue+(example or ""),answer=answer))
    return rows,blocks


class OrderAuditTests(TestCase):
    def test_orders_by_position_and_matching_probes(self):
        for seed in (7811,7813):
            rows,blocks = fixture(seed)
            table = "ad" if seed == 7811 else "da"
            self.assertEqual(audit.check_rows(rows,seed,table),blocks)
            for arm in audit.ARMS:
                train,probe = audit.cues(arm,seed)
                self.assertEqual(train.count("xx"),6)
                self.assertEqual(train[0],"x" if arm.startswith("x") else "xx")
                self.assertEqual(probe,blind(seed))
        self.assertEqual(audit.cues("y3",7811)[0],(["xx"]*3+["x"]*3)*2)

    def test_restart_wrong_start_or_external_intervention(self):
        rows,_ = fixture()
        tests = [(12,dict(pid=1)),(0,dict(cue="xx",example="d",expected="d")),
                 (2,dict(feedback={})),(12,dict(example="a")),(36,dict(noise={})),
                 (24,dict(net=rows[23]["net"])),(50,dict(sent="d"))]
        for index,change in tests:
            altered = rows.copy()
            altered[index] = dict(rows[index],**change)
            with self.subTest(index=index),self.assertRaises(ValueError):
                audit.check_rows(altered,7811,"ad")

    def test_exact_parent_and_checkpoint_are_required(self):
        _,blocks = fixture()
        common = dict(seed=7811,layout="normal",binary="echo",iso="debian",blank="b",
                      templates={"a":"a","d":"d"},mislead=12)
        parent = dict(**common,rows=544,checkpoints={"wrong":"start"},hashes={"journal.jsonl":"old"})
        meta = dict(**common,order=True,lesson=True,rows=192,source="demonstration",model=None,
                    digest=None,units=blocks,parent_journal="old",
                    checkpoints={"wrong":"start",**{k:k for k in audit.ARMS}})
        audit.check_parent(meta,parent,blocks,"start")
        for change in (dict(mislead=4),dict(layout="reverse"),dict(source="ai"),
                       dict(parent_journal="other"),dict(checkpoints={"wrong":"start"})):
            with self.assertRaises(ValueError):
                audit.check_parent(dict(meta,**change),parent,blocks,"start")
        with self.assertRaisesRegex(ValueError,"checkpoint"):
            audit.check_parent(meta,parent,blocks,"base")

    @patch("echo.order_audit.lesson.glyph_grid")
    @patch("echo.order_audit.lesson.check_spikes")
    @patch("echo.order_audit.visual_change",return_value=dict(sensors=[]))
    def test_display_reuse_is_checked_for_every_exposure(self, change, spikes, grid):
        rows,_ = fixture()
        images = {k:k for k in ("","x","xx","xa","xxd","a","d","o","oo")}
        result = audit.check_images(rows,images,images)
        self.assertEqual(result["changed"],dict(cue=192,example=96,answer=192))
        self.assertEqual(spikes.call_count,192)
        for key in ("before","after","stimulus","demonstration","answer"):
            with self.subTest(key=key),self.assertRaisesRegex(ValueError,"image mismatch"):
                audit.check_images([dict(rows[0],**{key:"oo"})],images,images)

    def test_matching_order_requires_full_neural_trajectory_and_checkpoint(self):
        for seed,layout,arm in ((7811,"normal","x1"),(7813,"reverse","y1")):
            rows,_ = fixture(seed)
            original = [dict(deepcopy(r),arm="D") for r in rows if r["arm"] == arm]
            state = {"sha256":"trained"}
            match = audit.match_original(layout,rows,original,{arm:state},state)
            self.assertEqual(match,dict(arm=arm,windows=24,sha256="trained"))
            with self.assertRaisesRegex(ValueError,"checkpoint"):
                audit.match_original(layout,rows,original,{arm:state},{})
            original[-1]["net"]["drive"][0] += .01
            with self.assertRaisesRegex(ValueError,"trajectory"):
                audit.match_original(layout,rows,original,{arm:state},state)

    def test_blind_process_reads_only_its_own_trained_checkpoint(self):
        sessions = []

        @contextmanager
        def capture(binary,source,phase,save):
            sessions.append((source,phase,save))
            yield None,None,1

        packet = dict(neurons=1156,synapses=2,edges=[0,0],drive=[0.,0.],
                      spikes=[],**dict.fromkeys(audit.FROZEN,0))
        history = [packet]
        training = [dict(i=0,net=packet)]
        probe = [dict(i=1,net=dict(packet))]
        args = ("echo","wrong","x1",training,probe,history,{},{}, "ad")
        with patch.object(audit,"process",capture), \
                patch.object(audit.lesson,"replay_turn",lambda r,*_:r["net"]), \
                patch.object(audit.lesson,"independent_drive",return_value=[0.,0.]), \
                patch.object(audit.lesson,"graph",return_value={}), \
                patch.object(audit.journal,"fingerprint",return_value="checksum"):
            audit.replay_arm(*args)
            self.assertEqual(sessions,[("wrong","lesson","x1"),("x1","blind",None)])
            self.assertEqual(history,[packet])
            probe[0]["net"]["movement"] = .01
            with self.assertRaisesRegex(ValueError,"plastic blind"):
                audit.replay_arm(*args)
