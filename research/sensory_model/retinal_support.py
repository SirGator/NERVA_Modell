"""Test local connections at a common cell and contact budget, upstream of two spatial maps."""

from collections import Counter
from functools import cache
from itertools import product

from sensory_organization.alignment import shift
from sensory_organization.foreground import VIEWS, active, compress, raw
from sensory_organization.temporal import same_config
from sensory_organization.trials import digest

from .cohort import batches, run
from .model import compute, field
from .retinal_field import KEYS, SEEDS
from .spatial import measure, picture_bank, signed

REVISION = "daf762e3519dd99ded57c6c6484cefda6d2ac5b2"
MODES = (
    "still",
    "move",
    "off",
    "on",
    "two_off",
    "two_on",
    "known_off",
    "known_on",
    "three",
    "line",
    "mixed",
    "square",
)


def designs():
    base = {"center": 0.88, "lateral": 0.08, "restore": True, "learn": False}
    return {
        "relay": base | {"center": 1.0, "lateral": 0.0, "restore": False},
        "one": base | {"center": 0.96},
        "two": base,
        "learn": base | {"learn": True},
        "core": base | {"restore": False},
        "three": base | {"center": 0.8},
    }


def noise(view, mode):
    if mode in ("still", "move"):
        return []
    if mode.startswith("known"):
        # Leftmost pair on the previously exposed moving cursor. The cursor
        # and the probed sign have both moved away from these two pixels.
        x, y = min((p % 1280, p // 1280) for p, rgb in raw("stimuli")[view, "h"] if rgb[0] <= -48)
        pts = [x + 1280 * y, x + 1280 * (y + 1)]
    else:
        locs = {
            "off": (0,),
            "on": (0,),
            "two_off": (0, 1),
            "two_on": (0, 1),
            "three": (0, 1, 1280),
            "line": (0, 1, 2),
            "mixed": (0, 1, 1280),
            "square": (0, 1, 1280, 1281),
        }
        pts = [20496 + step for step in locs[mode]]
    return [
        [p, [-255 if mode.endswith("off") or (i == 2 and mode == "mixed") else 255] * 3]
        for i, p in enumerate(pts)
    ]


@cache
def inputs(view):
    for_mode = {}
    for mode, c in product(MODES, KEYS):
        if mode == "still":
            frame = raw("still")[view, c]
        else:
            image = "still" if mode in ("line", "mixed", "square") else "stimuli"
            frame = shift(raw(image)[view, c], 1, -1) + noise(view, mode)
        if len({p for p, _ in frame}) != len(frame):
            raise ValueError("noise overlaps an original change")
        for_mode[mode, c] = frame
    return list(for_mode.values())


def trial(index, spec):
    view = VIEWS[index]
    items = inputs(view)
    request = field([raw("stimuli")[view, "h"]], items + [[], items[0]])
    request["settings"].update(spatial="paired", support=spec)
    return request


def check(index, spec, records):
    return verify(trial(index, spec), records)


def verify(job, records):
    (record,) = records
    z = record["response"]
    if digest(job) != record["request"] or not same_config(job["settings"], z["settings"]):
        raise ValueError("unmatched settings or images")
    if len(z["exposure"]) != 1 or len(z["tests"]) != len(job["tests"]):
        raise ValueError("missing probes")
    if z["tests"][0] != z["tests"][-1] or any(z["tests"][-2].values()):
        raise ValueError("reference changed or blank evoked a response")
    if len(z["centers"]) != 2 * len(z["pixels"]) or any(item["changes"] for item in z["tests"]):
        raise ValueError("missing center weights or learning in probes")
    for item in z["exposure"] + z["tests"]:
        cue = measure(item["supported"], "paired")
        if z["settings"].get("secondary_local"):
            cue.extend(128 + i for i in measure(item["supported"], "legacy"))
        if active(item).bit_length() > z["cells"] or cue != item["cue"]:
            raise ValueError("wrong spike address or spatial readout")
        if not set(item["supported"]).issubset(item["signal"]):
            raise ValueError("new signed pixel without sensory input")
    return z


def capture(binary, index, spec):
    return run_field(binary, trial(index, spec))


def run_field(binary, job):
    rows = [{"request": digest(job), "response": compress(compute(binary, "--foreground", job))}]
    verify(job, rows)
    return rows


def metrics(view, z, modes=MODES, extra=noise):
    out = {}
    for (mode, k), trace in zip(product(modes, KEYS), z["tests"][:-2], strict=True):
        target = {p - (1279 if mode != "still" else 0) for p in signed(raw("still")[view, k])}
        signal = set(trace["signal"])
        passed = set(trace["supported"])
        electrodes = set(picture_bank("paired")[view, k])
        if z["settings"].get("secondary_local"):
            electrodes.update(128 + j for j in picture_bank("legacy")[view, k])
        out[mode + "-" + k] = {
            "aligned": signal == target.union(signed(extra(view, mode))),
            "pixels": len(target),
            "lost": len(target - passed),
            "added": len(passed - target),
            "field": target == passed,
            "exact": electrodes == set(trace["cue"]),
            "shared": len(electrodes.intersection(trace["cue"])),
        }
    return out


def report(rows):
    return compare(rows, designs(), MODES, check, noise)


def compare(rows, plans, modes, validate, extra):
    views = {}
    totals = {k: {m: Counter() for m in modes} for k in plans}
    for n, block in batches(rows):
        if n != len(views) or len(block) != len(totals):
            raise ValueError("missing treatment or view")
        view = VIEWS[n]
        panel = {}
        ref = set()
        fields = {}
        for row in block:
            meta = row["description"]
            k = meta["name"]
            z = validate(n, meta["spec"], row["records"])
            ref.add(
                digest(
                    [
                        z["pixels"],
                        z["cells"],
                        z["contacts"],
                        z["weights"],
                    ]
                )
            )
            strength = z["settings"]["alignment"]["veto"]
            signature = digest([r["signal"] for r in z["exposure"] + z["tests"]])
            if fields.setdefault(strength, signature) != signature:
                raise ValueError("different residuals at the same alignment strength")
            panel[k] = metrics(view, z, modes, extra)
            for label, item in panel[k].items():
                totals[k][label.split("-")[0]].update(item)
        if len(ref) != 1 or set(panel) != set(totals):
            raise ValueError("different layout, budget or predictor")
        views[view] = panel
    if tuple(views) != tuple(VIEWS):
        raise ValueError("wrong image archive")
    return {"views": views, "means": totals}


if __name__ == "__main__":
    run(SEEDS, designs(), report, REVISION, capture, check)
