"""Small synthetic courses, no guest or recording required."""
import unittest

import numpy as np
from . import panel_boundary as app


def counts(x, z):
    return app.Counts(len(x), x.sum(0), z.sum(0), z.T@x)


def fixture(seed):
    rng = np.random.default_rng(seed)
    x, z = rng.integers(0, 256, (9, 7)), rng.integers(0, 1025, (9, 3))
    blocks = {}
    for arm in app.TRAIN:
        if len(arm) == 1:
            block = app.Block(np.vstack((x[-1], rng.integers(0, 256, (4, 7)))),
                              rng.integers(0, 1025, (5, 3)), rng.integers(0, 256, 7))
        else:
            b = blocks[arm[-1]]
            block = app.Block(np.vstack((blocks[arm[0]].end, b.x[1:])), b.z.copy(), b.end)
        blocks[arm] = block
    return x, z, blocks, rng.integers(0, 256, (12, 7))


class PanelBoundary(unittest.TestCase):
    def test_equal_ends_with_opposite_covariances(self):
        # CheckPanelCourse.beispiel, one coordinate and one motor.
        v, end = np.array([0]), np.array([1])
        d = app.Counts(0, v, v, np.array([[0]]))
        blocks = {a:app.Block(np.array([v if len(a)==1 else end]),
                              np.array([[2 if a[-1]=="A" else 5]]), end) for a in app.TRAIN}
        courses = app.stages(d, blocks)
        stats, values = app.compare(courses, np.array([[1]]), [0])
        self.assertEqual(stats["full"]["Y"]["changed"], 0)
        self.assertEqual(values["full"]["currents"]["AB"].item(), 3)
        self.assertEqual(values["full"]["currents"]["BA"].item(), -3)

    def test_repeated_blocks_and_shifted_inputs(self):
        x, z, blocks, q = fixture(11)
        stages = app.stages(counts(x, z), blocks)
        stats, values = app.compare(stages, q, [1, 2])
        for name in ("entry", "full"):
            self.assertEqual(stats[name]["step_C"]["changed"], 0)
            self.assertEqual(stats[name]["step_Y"]["changed"], 0)
            self.assertFalse(values[name]["step"].any())
        self.assertEqual(stats["full"]["contrast_Y"]["changed"], 0)
        self.assertGreater(stats["full"]["contrast_C"]["changed"], 0)

    def test_first_excitation_and_interior_both_change(self):
        x, z, blocks, q = fixture(177)
        blocks["AB"].z[0, 1] ^= 511
        blocks["BA"].z[0, 1] ^= 23
        blocks["BA"].x[2, 0] ^= 127
        blocks["BA"].z[2, 2] ^= 991
        stages = app.stages(counts(x, z), blocks)
        stats, values = app.compare(stages, q, [1, 2])
        self.assertGreater(stats["entry"]["step_C"]["changed"], 0)
        self.assertEqual(stats["entry"]["step_Y"]["changed"], 0)
        self.assertGreater(stats["full"]["step_C"]["changed"], 0)
        self.assertEqual(stats["full"]["step_Y"]["changed"], 1)
        for arm in app.ARMS:
            a, b = blocks[arm[0]], blocks[arm]
            xs = np.vstack((x, a.x, b.x))
            zs = np.vstack((z, a.z, b.z))
            # Directly center each row to avoid using the marginal decomposition.
            c = (len(zs)*zs-zs.sum(0)).T@xs
            y = (q[:, None, :]-xs).sum(1)
            expected = (np.sign(y)@c.T)[:, [1, 2]]
            np.testing.assert_array_equal(values["full"]["currents"][arm], expected)
        np.testing.assert_array_equal(sum(v["step"] for v in values.values()), values["full"]["delta"])
        for v in values.values():
            np.testing.assert_array_equal(v["delta"], v["covariance"]+v["center"])

    def test_disconnected_entry_rejected(self):
        x, z, blocks, _ = fixture(175)
        blocks["AA"].x[0, 1] ^= 1
        with self.assertRaisesRegex(ValueError, "boundary"):
            app.stages(counts(x, z), blocks)
