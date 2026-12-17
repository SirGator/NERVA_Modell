"""Reject missing steps, fabricated evidence and attempts to turn a wait into a key."""

from copy import deepcopy
from itertools import product
from unittest import TestCase

from neural_scaling import runner

from . import capture as c, export, verify


class PhysicalBank(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bundle = runner.load(c.ARCHIVE)
        cls.first = cls.bundle["sessions"][0]

    def test_complete_reversed_priority_walks(self):
        self.assertNotEqual(c.route("forward"), c.route("reverse"))
        for order in c.ORDERS:
            route = c.route(order)
            pose = c.CENTER
            seen = set()
            for key in route:
                self.assertNotIn((pose, key), seen)
                if key != "wait":
                    self.assertIn((pose, "wait"), seen)
                seen.add((pose, key))
                pose = c.target(pose, key)
            self.assertEqual(pose, c.CENTER)
            self.assertEqual(seen, set(product(c.POSES, c.plane.MOVES)))

    def test_incomplete_or_duplicated_step(self):
        session = deepcopy(self.first)
        session["rows"][3] = session["rows"][0]
        with self.assertRaises(ValueError):
            export.audit(session)
        with self.assertRaises(ValueError):
            export.audit(self.first | {"waits": self.first["waits"][:-1]})

    def test_unconfirmed_key_or_changed_position(self):
        for name, value in (("after_pose", [1, 0]), ("reports", [["left"]]), ("event", None)):
            session = deepcopy(self.first)
            session["rows"][0][name] = value
            with self.assertRaises(ValueError):
                export.audit(session)

    def test_wait_must_be_passive(self):
        session = deepcopy(self.first)
        session["waits"][0]["reports"] = [["down"], []]
        with self.assertRaises(ValueError):
            export.audit(session)

    def test_extra_pair_and_out_of_bounds_address(self):
        with self.assertRaises(ValueError):
            verify.check_inputs(self.bundle | {"phasic": self.bundle["phasic"] * 2})
        coarse = dict(self.bundle["coarse"])
        coarse[next(iter(coarse))] = [[1000, 384]]
        with self.assertRaises(ValueError):
            verify.check_inputs(self.bundle | {"coarse": coarse})
