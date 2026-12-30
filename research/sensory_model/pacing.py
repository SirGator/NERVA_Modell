"""Neural buffering of independently displaced images and dispersed electrode arrivals."""

import random
from collections import defaultdict
from statistics import mean

from sensory_organization.forecast_search import run
from sensory_organization.temporal import EYES, inspect, mask, simulate
from sensory_organization.trials import digest

from .omission import joint
from .retention import job, verify_limits
from .reversal import practice

SEEDS = list(range(30920, 30924))
REVISION = "21ecbdde830e2ff36d2132f763f92e4244e33e4e"
CLOCK = {"threshold": 12.0, "drive": 0.4, "pulse": 0.87, "cancel": 0.87, "integration": 800.0}
PANEL = (*range(72, 144), *range(192, 276))
MODES = ("nominal", "corners", "spread", "outside")


def variant(clock=None, modes=MODES):
    s = practice("SS")
    if clock is not None:
        s["config"]["clock"] = clock
    return s | {"modes": list(modes)}


def designs():
    return {
        "direct": variant(),
        "buffer": variant(CLOCK),
        "brief": variant(CLOCK | {"integration": 420.0}),
        "lower": variant(CLOCK | {"pulse": 0.80, "cancel": 0.80}),
    }


def perturb(probe, seed, index, mode):
    if mode == "nominal":
        return probe
    rng = random.Random(f"clock/{mode}/{seed}/{index}")
    frames = defaultdict(list)
    for frame in probe["frames"]:
        at = frame["at"]
        slot = int(at == 3600)
        if mode in ("corners", "outside"):
            # Each successive quartet uses all four combinations of signs.
            h = 400 if mode == "corners" else 500
            if h == 500:
                # The two images must still respect the retinal refractory time.
                shift = h if index % 2 else -h
            else:
                token = (index + seed) % 4
                shift = h if token >> slot & 1 else -h
            frames[at + shift].extend(frame["cue"])
        elif mode in ("spread", "offset", "scatter"):
            grid = range(-400, 401, 100 if mode == "spread" else 1)
            delay = rng.choice(grid) if mode != "scatter" else None
            for i in frame["cue"]:
                frames[at + (delay if mode == "offset" else rng.choice(grid))].append(i)
        else:
            raise ValueError("unknown visual schedule")
    return {
        "cue": probe["cue"],
        "frames": [{"at": t, "cue": sorted(values)} for t, values in sorted(frames.items())],
    }


def request(seed, world, spec):
    setup = job(seed, world, spec)
    probes = setup["probes"]
    setup["probes"] = [
        perturb(probes[i], seed, i, mode) for mode in spec["modes"] for i in PANEL
    ] + [{"cue": ()}]
    return setup


def check(seed, spec, records):
    outputs = []
    for w, r in zip((0, 1), records, strict=True):
        query = request(seed, w, spec)
        if digest(query) != r["request"]:
            raise ValueError("different input times")
        verify_limits(query, r["response"])
        outputs.append(inspect(query, r["response"]))
    return outputs


def capture(binary, seed, spec):
    r = [simulate(binary, request(seed, w, spec)) for w in range(2)]
    check(seed, spec, r)
    return r


def downstream(t, offset):
    return [(at - offset, z) for at, h in t["events"] if (z := int(h, 16) % (1 << 675))]


def measure(row):
    d = row["description"]
    seed, spec = d["seed"], d["spec"]
    outputs = check(seed, spec, row["records"])
    original = job(seed, 0, spec)["probes"]
    t0 = 600 if "clock" in spec["config"] else 0
    values = {}
    if spec["modes"][0] != "nominal":
        raise ValueError("first panel must use nominal times")
    for j, key in enumerate(spec["modes"]):
        start = j * len(PANEL)
        traces = [dict(zip(PANEL, z[start : start + len(PANEL)], strict=True)) for z in outputs]
        values[key] = metrics = joint(seed, traces, original)
        passed = []
        for i in range(240, 276, 4):
            passed.append(
                all(
                    (traces[w][k] >> 480 & EYES) == mask(original[k]["frames"][w ^ (k % 2)]["cue"])
                    for w in range(2)
                    for k in range(i, i + 4)
                )
            )
        metrics["transfer"] = mean(passed)
        matches = []
        aligned = []
        for r in row["records"]:
            tests = r["response"]["tests"]
            for i, k in enumerate(PANEL):
                observed = downstream(tests[start + i], t0)
                matches.append(observed == downstream(tests[i], t0))
                goal = [
                    (1, mask(original[k]["cue"])),
                    *((f["at"] + 1, mask(f["cue"])) for f in original[k]["frames"]),
                ]
                aligned.append([(t, b & EYES) for t, b in observed if b & EYES] == goal)
        metrics["aligned"] = mean(aligned)
        metrics["identical"] = mean(matches)
    return values


def describe(rows):
    starts = {}
    for row in rows:
        meta = row["description"]
        starts.setdefault(str(meta["seed"]), {})[meta["name"]] = measure(row)
    means = {
        k: {
            mode: {m: mean(s[k][mode][m] for s in starts.values()) for m in val}
            for mode, val in modes.items()
        }
        for k, modes in next(iter(starts.values())).items()
    }
    return {"starts": starts, "means": means}


if __name__ == "__main__":
    run(SEEDS, designs(), describe, REVISION, capture, check)
