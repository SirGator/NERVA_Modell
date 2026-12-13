import unittest

import numpy as np

from . import panel_drive as d


class PanelDriveTest(unittest.TestCase):
    def test_strict_local_majority_and_population_control(self):
        active = np.array([107, 81, 93, 104, 100, 0])
        z = np.array([[50, 50]]*4 + [[50, 51], [0, 0]])
        fire = np.array([True, False, False, False, True, False])
        v = d.variants(z, active, fire)
        np.testing.assert_array_equal(v["raw"], z)
        np.testing.assert_array_equal(v["majority"], [[0, 0], [1, 1], [1, 1], [0, 0], [0, 1], [0, 0]])
        np.testing.assert_array_equal(v["positive"], [[1, 1]]*5 + [[0, 0]])
        np.testing.assert_array_equal(v["any_fire"], np.column_stack((fire, fire)))
        np.testing.assert_array_equal(v["width_inhibited"][:, 0], [0, 385, 205, 40, 100, 0])
        with self.assertRaises(ValueError):
            d.variants(z+1, active, fire)

    def test_boundary_and_visible_change(self):
        self.assertEqual(d.kind(0, [], "b", 0), "empty")
        self.assertEqual(d.kind(0, [], "b", 220), "transition")
        self.assertEqual(d.kind(1, ["b"], "b", 107), "onset")
        self.assertEqual(d.kind(4, ["backspace"], "q", 104), "erase")
        self.assertEqual(d.kind(3, [], "k", 0), "empty")
        for args in [(0, ["n"], "n", 1), (2, [], "k", 1), (1, ["n"], "n", 0), (1, ["n"], "k", 81)]:
            with self.assertRaises(ValueError):
                d.kind(*args)

    def test_difference_including_zero_query_coordinate(self):
        x = np.array([[0, 1], [1, 1], [2, 4]])
        z = np.array([[3, 2], [1, 2], [5, 4]])
        q = np.array([[0, 2], [2, 1], [3, 3]])
        saved = d.Counts(3, x.sum(0), z.sum(0), z.T @ x)
        factor = d.project(x, q, z, saved)
        np.testing.assert_array_equal(factor, [[3, 0, -6], [0, 3, -3], [-3, -3, 9]])
        np.testing.assert_array_equal((z[:, 0]-z[:, 1]) @ factor, [0, -6, 6])
        # A permutation preserves both marginals. The joint counts must detect it.
        with self.assertRaises(ValueError):
            d.project(x[::-1], q, z, saved)
        for i in range(4):
            with self.assertRaises(ValueError):
                d.endpoint(x, z, d.Counts(*(a+int(i == j) for j, a in enumerate(saved))))

    def test_sign_scores_include_zero_as_slow(self):
        even = np.tile([0, -1], (2, 6))
        good = d.score(even)
        self.assertEqual((good["hits"], good["zero"], good["quartets"]), (24, 12, 6))
        even[1, 11] = 0
        self.assertEqual(d.score(even)["scenes"]["C"], dict(hits=7, quartets=1))
        self.assertEqual(d.score(0*even)["hits"], 12)

    def test_erase_removes_only_the_contribution_not_the_image(self):
        x = np.arange(288).reshape(-1, 1) % 4
        z = np.zeros((288, len(d.PORTS)), dtype=np.int64)
        z[1:3, d.CHANNELS] = [[80, 62], [50, 50]]
        q = np.tile([[3], [0]], (6, 1))
        rows = [dict(kind={1:"onset", 2:"erase"}.get(i, "empty"), letter="n", fired=[1] if i == 1 else [],
                     active=81 if i in (1, 2) else 0, pixels=int(i in (1, 2))) for i in range(288)]
        result = d.branch(list(zip(x, z, rows)), d.Counts(288, x.sum(0), z.sum(0), z.T @ x), q)
        self.assertTrue(result["majority_without_erase_equals_any_fire"])
        self.assertEqual(result["modes"]["raw"]["by_kind"]["erase"], [0]*12)
        self.assertEqual(result["erasures"]["n"]["excitation"], [[50, 50]])
        removed = result["erasures"]["n"]["majority"]
        self.assertEqual(removed["removed"], [[144, -144]*6]*2)
        self.assertEqual(removed["without"]["currents"]["p"], [-144, 144]*6)
        self.assertEqual(removed["flips"], 12)


if __name__ == "__main__":
    unittest.main()
