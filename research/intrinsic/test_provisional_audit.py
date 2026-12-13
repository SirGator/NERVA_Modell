import copy
import unittest

from .provisional_audit import first_change


def observation():
    local = dict(active=[1,4],up=1,down=0,coupled=True,contacts=5,drive=[4],fired=[])
    return dict(image="frame",sensor="pixels",executed=[],external=[],sent=[],role="own",task=8,
                net=dict(local=local,keys=[],bins=[dict(us=1,motor=[0])]))


class LiveTest(unittest.TestCase):
    def test_change_only_until_the_first_real_action(self):
        old = [observation() for _ in range(5)]
        new = copy.deepcopy(old)
        new[0]["net"]["local"]["contacts"] = 4
        new[0]["net"]["bins"][0]["us"] = 2
        new[1]["net"]["local"]["drive"] = [-12]
        new[2]["net"]["local"].update(fired=[0],drive=[20])
        new[2]["net"]["keys"] = ["a"]
        new[3]["net"]["keys"] = new[3]["sent"] = ["d"]
        new[4]["image"] = "different history"
        value = first_change(new,old)
        self.assertEqual([value[k]["index"] for k in ("contacts","drive","fired","proposal","sent")],[0,1,2,2,3])

    def test_unrelated_change_is_rejected(self):
        for key in ("image","sensor","executed","external","role","task"):
            r = observation()
            r[key] = None
            with self.assertRaises(ValueError):
                first_change([r],[observation()])
        r = observation()
        r["net"]["keys"] = ["g"]
        with self.assertRaises(ValueError):
            first_change([r],[observation()])
        r = observation()
        r["net"]["local"]["up"] = 3
        with self.assertRaises(ValueError):
            first_change([r],[observation()])

    def test_mask_does_not_imply_a_motor_change(self):
        r = observation()
        r["net"]["local"].update(confirmed=True,contacts=3,drive=[2])
        self.assertEqual(set(first_change([r],[observation()])),{"contacts","drive"})
