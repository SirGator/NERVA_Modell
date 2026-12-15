import unittest

from .study import design, protocol


class JointProtocol(unittest.TestCase):
    def test_identities(self):
        specs = list(design())
        self.assertEqual(len({s["id"] for s in specs}), 264)
        spec = next(
            s
            for s in specs
            if s["arm"] == "learn"
            and s["overlap"] == 4
            and s["lag"] == 1700
            and s["condition"] == "compound"
        )
        task, tags = protocol(spec, [])
        before, _ = protocol(dict(spec, lag=2000), [])
        clear, _ = protocol(dict(spec, overlap=0), [])
        for f, b, c, t in zip(
            task["job"]["frames"], before["job"]["frames"], clear["job"]["frames"], tags, strict=True
        ):
            p = f["pulses"]
            self.assertEqual(set(f), {"probe", "pulses", "cut"})
            self.assertEqual(p[-2:], c["pulses"][-2:])
            if not t and p:
                self.assertEqual(len(p), 34)
                self.assertEqual(p[:16], b["pulses"][:16])
                self.assertEqual(p[16:32], [(u - 300, j) for u, j in b["pulses"][16:32]])
                self.assertEqual(p[32:], b["pulses"][32:])
                self.assertEqual(len({j for _, j in p[:32]}), 32)
            else:
                self.assertEqual(f, b)
            if f["cut"]:
                self.assertEqual(len(f["cut"]), 12)
                self.assertEqual(f["cut"], c["cut"][:12])
