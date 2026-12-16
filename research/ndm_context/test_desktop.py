"""Small artificial records exercise decision boundaries. They are never published."""

import json
import unittest

from baby0.vm import FUNCTIONS
from ndm_choice.desktop import checksum

from .desktop import STEPS, contrasts, validate


def dummy(arm):
    cfg = {
        "arm": arm,
        "seed": 87401,
        "sensor": 8741,
        "step_us": 100000,
        "version": 1,
        "dimensions": [1280, 800],
        "functions": list(FUNCTIONS),
        "environment": dict.fromkeys(
            ["binary", "boot", "guest", "iso", "qemu"], "1" * 64
        ),
    }
    image = "a" * 64
    lines = []

    def add(**row):
        lines.append(json.dumps(row, separators=(",", ":")) + "\n")

    add(
        kind="start",
        us=0,
        step=0,
        resume=False,
        mode="run",
        target=STEPS,
        every=STEPS,
        interval_ms=100,
        rgb=image,
    )
    for t in range(1, STEPS + 1):
        fields = [0] * 7
        fields[4] = int(arm == "joint" and t > 1)
        result = {
            "action": "click",
            "active": 1,
            "changes": 0,
            "edges": 100,
            "fields": fields,
            "growth": 0,
            "hash": 0,
            "limited": 0,
            "mode": arm,
            "pixels": 0,
            "response": {"missing": 0.0, "novel": 0.0, "current": 0.0},
            "spikes": 1,
            "stable": 0,
            "step": t,
        }
        add(
            kind="live",
            us=t,
            step=t,
            start_us=t,
            applied_us=t,
            captured_us=t,
            reads=2,
            rgb=image,
            after=image,
            changed=False,
            applied="click",
            result=result,
            seen=1 << 6,
            new="book" if t == 1 else None,
            xy=[640, 400],
            clipped=False,
            blocked=False,
            event={"click": "book", "used": True},
        )
    add(
        kind="checkpoint",
        us=STEPS + 1,
        step=STEPS,
        slot="a",
        model="b" * 64,
        guest="c" * 64,
        after=image,
    )
    return {"config": cfg, "lines": lines, "digest": checksum(lines)}


def replace(record, index, **changes):
    lines = record["lines"]
    row = json.loads(lines[index])
    row.update(changes)
    lines[index] = json.dumps(row, separators=(",", ":")) + "\n"
    record["digest"] = checksum(lines)


def design(frozen, random):
    return [
        {"start": i, "arm": arm, "functions": value}
        for i, (f, r) in enumerate(zip(frozen, random, strict=True), start=1)
        for arm, value in (("joint", 5), ("frozen", f), ("random", r))
    ]


class Desktop(unittest.TestCase):
    def test_exact_gate(self):
        pairs, gates = contrasts(design([3, 4, 4, 5], [4, 4, 4, 4]))
        self.assertEqual(len(pairs), 8)
        self.assertEqual(gates[0]["wins"], 3)
        self.assertEqual(gates[0]["mean_delta"], 1)
        self.assertEqual([x["overall"] for x in gates], [1, 1])

    def test_both_criteria_and_both_controls(self):
        _, gates = contrasts(design([3, 3, 5, 5], [4, 4, 4, 5]))
        self.assertEqual([x["passed"] for x in gates], [0, 0])
        _, gates = contrasts(design([4, 4, 4, 4], [4, 4, 4, 5]))
        self.assertEqual([x["passed"] for x in gates], [1, 0])
        self.assertEqual([x["overall"] for x in gates], [0, 0])
        with self.assertRaisesRegex(ValueError, "pairing"):
            contrasts(design([4] * 3, [4] * 3))

    def test_field_history(self):
        record = dummy("joint")
        self.assertEqual(
            validate(record, 87401, 8741, "joint")[1], [0, 0, 0, 0, 1, 0, 0]
        )
        result = json.loads(record["lines"][2])["result"]
        result["fields"] = [0, 1, 0, 0, 0, 0, 0]
        replace(record, 2, result=result)
        with self.assertRaisesRegex(ValueError, "field counts"):
            validate(record, 87401, 8741, "joint")

    def test_no_control_growth(self):
        for arm in ("frozen", "random"):
            record = dummy(arm)
            result = json.loads(record["lines"][2])["result"]
            result["fields"][4] = 1
            replace(record, 2, result=result)
            with self.assertRaisesRegex(ValueError, "control fields"):
                validate(record, 87401, 8741, arm)

    def test_no_extra_metadata_or_stale_digest(self):
        record = dummy("joint")
        record["config"]["path"] = "/private"
        with self.assertRaisesRegex(ValueError, "telemetry fields"):
            validate(record, 87401, 8741, "joint")
        del record["config"]["path"]
        replace(record, 1, event={"click": "book", "used": True, "text": "not allowed"})
        with self.assertRaisesRegex(ValueError, "telemetry fields"):
            validate(record, 87401, 8741, "joint")
        record["digest"] = "d" * 64
        with self.assertRaisesRegex(ValueError, "archive integrity"):
            validate(record, 87401, 8741, "joint")


if __name__ == "__main__":
    unittest.main()
