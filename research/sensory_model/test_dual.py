"""Separate physical measurements and synaptic sources through shared temporal selection."""

from unittest import TestCase, skipUnless

import numpy as np

from sensory_organization.temporal import (
    inspect,
    readout,
    second_field,
    simulate,
    trace,
)
from sensory_organization.visual_routes import routes

from . import dual_transfer
from .budget_replay import FLOOR, project, verify
from .dual_pilot import ROUTING, SEEDS, designs, eye
from .model import executable
from .retention import verify_caps, verify_limits
from .selectivity import request


class Projections(TestCase):
    def test_held_out_groups_and_identical_primary_measurement(self):
        study = dual_transfer
        self.assertEqual(len(set(study.SEEDS)), 98)
        self.assertTrue(set(SEEDS).isdisjoint(study.SEEDS))
        with self.assertRaises(ValueError):
            study.lesson(SEEDS[0], {})
        for n in (31101, 31200, 31240):
            conditions = study.designs()
            banks = {k: study.eye(study.lesson(n, v)) for k, v in conditions.items()}
            self.assertEqual(banks["flipped"], banks["selected"])
            self.assertNotEqual(banks["clone"], banks["selected"])
            for k, v in banks["clone"].items():
                self.assertEqual(
                    tuple(i for i in v if i < 128), tuple(i - 128 for i in v if i >= 128)
                )
                self.assertEqual(
                    tuple(i for i in v if i < 128),
                    tuple(i for i in banks["selected"][k] if i < 128),
                )
            self.assertEqual(
                conditions["selected"]["config"]["dual"], {"reverse": True, "routing": "segregated"}
            )

    def test_complementary_contacts_and_global_reversal(self):
        maps = set()
        for name in ROUTING:
            for n in SEEDS:

                def make(reverse, n=n, name=name):
                    return routes(n, {"routing": name, "reverse": reverse})

                mask = make(False)
                opposite = make(True)
                self.assertEqual(len(mask), 128)
                for x, y in zip(mask, opposite, strict=True):
                    self.assertEqual(len(x), 32)
                    self.assertEqual(sum(x), 16)
                    self.assertEqual(x, tuple(not v for v in y))
                    self.assertTrue(all(x[i] != x[i + 1] for i in range(0, 32, 2)))
                    self.assertEqual(x, x[:8] * 4)
                row_sizes = [sum(col) for col in zip(*mask, strict=True)]
                self.assertEqual(row_sizes, [0, 128] * 16 if name == "segregated" else [64] * 32)
                maps.add(mask)
        self.assertEqual(len(maps), len(SEEDS) + 3)
        with self.assertRaises(ValueError):
            routes(0, {"routing": "other", "reverse": False})

    def test_contact_budget_is_local_to_a_visual_cell(self):
        cfg = designs()["interleaved"]["config"]
        selected = np.array(routes(1, cfg["dual"]))
        w = [np.full((128, 32), FLOOR, dtype=np.float32) for _ in range(3)]
        w[1][1, :4] = [0.2, 0.13, 0.2, 0.08]
        w[1][2, :2] = [0.17, 0.19]
        before = w[1].copy()
        report = {"step": 48, "cells": 256, "limited": 1, "changed": 2, "removed": 0.1614}
        project(w, {"code": 0.24}, 48, report, selected)
        self.assertAlmostEqual(w[1][1, ::2].sum(dtype=float), 0.24)
        np.testing.assert_array_equal(before[1, 1::2], w[1][1, 1::2])
        np.testing.assert_array_equal(before[2:], w[1][2:])
        packed = [a.T.ravel().tolist() for a in w]
        verify_caps(packed, {"code": 0.24}, selected)
        with self.assertRaises(ValueError):
            verify_caps(packed, {"code": 0.24})
        with self.assertRaises(ValueError):
            project(w, {"code": 0.0015}, 48, report, selected)

    def test_buffers_do_not_count_a_held_signal_as_a_new_image(self):
        cfg = designs()["mixed"]["config"]
        for clock, expected in [({}, 675), ({"clock": {}}, 937), ({"clock": {"onset": {}}}, 1321)]:
            config = cfg | clock
            self.assertEqual(second_field(config), expected)
            buffered = bool(clock)
            src = expected + 512 * int(buffered)
            stimulus = (5 << (675 if buffered else 0)) | (9 << src)
            event = {"events": [(1, format(stimulus, "x")), (2401, format(stimulus, "x"))]}
            interior = 6 << (expected + 384) | (3 << 480)
            if buffered:
                event["events"].insert(1, (401, format((3 << expected) | (1 << (src + 128)), "x")))
            event["events"].append((7901, format(interior, "x")))
            bits, frames = trace(
                event, src + (256 if buffered else 512), buffered=buffered, second=src
            )
            self.assertEqual(frames, {1: 5 | (9 << 128), 2401: 5 | (9 << 128)})
            self.assertEqual(readout(bits, config), 3 | (6 << 128))
            event["events"].append((8101, format(interior, "x")))
            with self.assertRaises(ValueError):
                trace(event, src + (256 if buffered else 512), buffered=buffered, second=src)

    @skipUnless(executable().is_file(), "build sensory_organization first")
    def test_two_fields_and_outgoing_projection_replay_native_activity(self):
        spec = designs()["mixed-reverse"]
        spec["config"]["maintenance"]["caps"]["code"] = 0.045
        spec["retrieval"] = {"code": 0.03}
        job = request(SEEDS[0], 0, spec, eye=eye(spec))
        job["lessons"] = job["lessons"][:48]
        job["probes"] = job["probes"][:8] + job["probes"][-1:]
        data = simulate(executable(), job)["response"]
        inspect(job, data)
        verify_limits(job, data)
        self.assertEqual(verify(data)["episodes"], 57)
        data["timed_visual"]["dual"]["reverse"] = False
        with self.assertRaises(ValueError):
            verify(data)
