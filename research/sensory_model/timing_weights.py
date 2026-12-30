"""Separate learned timing strength from the assignment of weights to incoming contacts."""

from collections import Counter

from .cohort import run
from .orienting import capture, check, describe, trigger
from .timing_pairs import relay
from .timing_tissue import PROBES

REVISION = "64e26b9188f680b0d496ae9da7a0bf6475c5e466"
SEEDS = list(range(31560, 31568))
MODES = ("nominal", "lead22", "split22", "abort2")


def designs():
    return {k: relay(modes=MODES) | {"timing_probe": k} for k in PROBES}


def mask(z, mode):
    offset = MODES.index(mode) * 156
    bits = 0
    for j, t in enumerate(z["tests"][offset : offset + 156]):
        times = [i for i, b in t["events"] if int(b, 16) >> 675 & ((1 << 128) - 1)]
        if trigger(t) == times[4 if mode == "split22" else 3] + 50:
            bits |= 1 << j
    return bits


def pairs(data):
    totals = {k: Counter() for k in PROBES}
    for block in data.values():
        reference = block["unchanged"]
        if set(block) != set(PROBES):
            raise ValueError("incomplete set of weight interventions")
        for k, r in block.items():
            totals[k].update(input=r["changed"][0], inner=r["changed"][1])
            for mode in ("lead22", "split22"):
                a, b = reference[mode], r[mode]
                totals[k].update(
                    {
                        mode + "_gain": (b & ~a).bit_count(),
                        mode + "_loss": (a & ~b).bit_count(),
                        mode + "_wins": int(b.bit_count() > a.bit_count()),
                    }
                )
    return totals


def report(rows):
    data = {}

    def measured():
        for item in rows:
            d = item["description"]
            n, k = str(d["seed"]), d["name"]
            a, b = [r["response"] for r in item["records"]]
            if a["timing_probe"] != b["timing_probe"]:
                raise ValueError("timing intervention depends on the demonstration")
            data.setdefault(n, {})[k] = {
                "changed": a["timing_probe"]["changed"],
                "lead22": mask(a, "lead22"),
                "split22": mask(a, "split22"),
            }
            yield item

    x = describe(measured())
    return x | {"triggers": data, "pairs": pairs(data)}


if __name__ == "__main__":
    run(SEEDS, designs(), report, REVISION, capture, check)
