"""Tiny offline fixtures for the H101/H102 audit. No guest or neural process."""
from copy import deepcopy
from itertools import product
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from . import class_audit as audit


def classroom():
    fork = audit.c.CLASSES[0]
    prior = dict(core=[1]+[0]*7, ever=3)
    meta = dict(clock=0, previous=["d"], last_sent=[])
    rows = []
    actions = [dict(t=i, origin="extern", type=k, values=v)
               for i, (k, v) in enumerate(audit.expected_setup(None))]
    echo = meta["previous"]
    for i in range(fork.steps):
        t = 2_000_000*i+500
        sent = ["a"] if i == 0 else []
        if sent:
            for j, v in enumerate([sent, []]):
                actions.append(dict(t=t+20+45_000*j, origin="neuronal", type="keys", values=v))
        bins = [dict(traffic=[4]+[0]*63, core=prior["core"], integrated=1, ever=3,
                     motor=[int(j == 0 and bool(sent)), 0],
                     copy=[j == 0 and echo == [k] for k in "ad"]) for j in range(4)]
        base = 10_000*(fork.tick+i*4)
        motor = [int(bool(sent)), 0]
        net = dict(bins=bins, keys=sent, motor=motor, neurons=fork.cells+260,
                   synapses=5*fork.cells+384, start=base+1, end=base+40_000)
        rows.append(dict(**fork._asdict(), i=i, slot=i, cells=fork.cells, seed=71, executed=echo,
                         t=t, decided=t+10, released=t+50_000, sent=sent, motor=motor, net=net))
        echo = sent
    rows[-1].update(final_t=rows[-1]["released"]+3_000_000, final_image="still")
    return fork, meta, rows, actions, ["d"], prior


class ScaleAudit(unittest.TestCase):
    def test_six_slots(self):
        for task, expected in (("equal", 90), ("same", 30)):
            hits = sum(audit.score(task, "".join(trace))["primary"]
                       for trace in product(("", "a", "d"), repeat=6))
            self.assertEqual(hits, expected)
        extra = audit.score("equal", "aaddd")
        self.assertTrue(extra["first_four"])
        self.assertFalse(extra["primary"])
        self.assertEqual(audit.score("same", "")["missing"], 4)
        with self.assertRaises(ValueError):
            audit.score("same", "llll")

    def test_coupled_test_needs_sensor_change(self):
        left = [dict(image="one", sent=k) for k in "aadd--"]
        right = [dict(image="two", sent=k) for k in "aaaa--"]
        scores = [audit.score("equal", "aadd"), audit.score("same", "aaaa")]
        self.assertEqual(audit.compare(left, right, scores)["different_slots"], 2)
        for row in left+right:
            row["sensor"] = "filtered"
        with self.assertRaises(ValueError):
            audit.compare(left, right, scores)

    def test_first_bin_clock_and_taps(self):
        fixture = classroom()
        audit.controls(*fixture)
        for damage in ("prior", "ever", "echo", "extra", "launch", "release", "clock", "gap", "motor"):
            with self.subTest(damage=damage):
                fork, meta, rows, actions, echo, prior = deepcopy(fixture)
                if damage == "prior":
                    prior["core"] = [0]*8
                if damage == "ever":
                    prior["ever"] = 4
                if damage == "echo":
                    rows[0]["executed"] = []
                if damage == "extra":
                    actions.append(actions[-1])
                if damage == "launch":
                    actions[1]["values"] = ["f1"]
                if damage == "release":
                    actions.pop()
                if damage == "clock":
                    actions[-1]["t"] = rows[0]["released"]+1
                if damage == "gap":
                    rows[1]["t"] -= 500_000
                if damage == "motor":
                    rows[0]["net"]["bins"][0]["motor"] = [1, 1]
                with self.assertRaises(ValueError):
                    audit.controls(fork, meta, rows, actions, echo, prior)

    def test_offline_file_setup(self):
        for task, text in audit.c.TASKS.items():
            setup = [dict(type=kind, values=values) for kind, values in audit.expected_setup(task)]
            doc = dict(preopened=True, fixed_clock=True, sha256=audit.sha256(text.encode()).hexdigest())
            self.assertEqual(audit.audit_task.audit_document({"document": doc}, setup), text)
            setup[-3]["values"] = ["d"]
            with self.assertRaises(ValueError):
                audit.audit_task.audit_document({"document": doc}, setup)

    def test_sensor_must_be_derived_from_original(self):
        with TemporaryDirectory() as temp:
            path = Path(temp)
            (path/"frames").mkdir()
            raw, dim = path/"raw.ppm", path/"dim.ppm"
            raw.write_bytes(b"P6\n1280 800\n255\n"+bytes([4, 9, 255])*(1280*800))
            audit.exposure.filter_frame(raw, dim)
            key, sensor = [audit.journal.save_frame(path, p) for p in (raw, dim)]
            row = dict(image=key, sensor=sensor)
            images = audit.sensor_images(path, [row], path, True)
            self.assertEqual(images[key].read_bytes()[-3:], bytes([0, 1, 51]))
            for wrong, attenuate in ((dict(image=key, sensor=key), True), (row, False)):
                with self.assertRaises(ValueError):
                    audit.sensor_images(path, [wrong], path, attenuate)

    def test_camera_distinguishes_last_still(self):
        with TemporaryDirectory() as temp:
            path = Path(temp)
            clock = [dict(start=0, captured=100_000*i, fps=10, frame=i, repeated=0) for i in range(3)]
            (path/"clock.jsonl").write_text("\n".join(map(json.dumps, clock)))
            media = dict(streams=[dict(codec_type="video", width=1280, height=800,
                                       avg_frame_rate="10/1", nb_read_packets="3")])
            meta = dict(clock=0, process=dict(saving=320_000))
            rows = [dict(t=20_000, decided=75_000, released=105_000, final_t=260_000)]
            with patch.object(audit.subprocess, "check_output", return_value=json.dumps(media)):
                camera = audit.camera(path, meta, rows)
                self.assertEqual(camera["final_still_minus_camera_us"], 60_000)
                rows[0]["released"] = 230_000
                with self.assertRaises(ValueError):
                    audit.camera(path, meta, rows)
