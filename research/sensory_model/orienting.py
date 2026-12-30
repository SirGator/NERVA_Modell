"""Can learned input and recurrent connections reject an earlier unrelated volley?"""

import random
from statistics import mean

from sensory_organization.forecast_search import run
from sensory_organization.temporal import EYES, inspect, mask, simulate
from sensory_organization.trials import NOVEL, bank, digest

from . import fragments
from .omission import joint
from .pacing import CLOCK, PANEL, downstream, variant
from .retention import job, verify_limits

REVISION = "aedd53f915d1272b6621b5bc3a9c1e4b4d76ee52"
SEEDS = list(range(30961, 30965))
MODES = ("nominal", "clean", "noise", "foil")
TISSUE = {
    "parts": 1,
    "bridges": 0,
    "shape": "mixed",
    "drive": 0.85,
    "threshold": 0.95,
    "recurrent": 0.02,
    "integration": 400.0,
    "learn_input": True,
    "learn_inner": True,
}


def region(parts=1, bridges=None, *, threshold=83.0, modes=MODES, **options):
    if bridges is None:
        bridges = 2 if parts > 1 else 0
    onset = TISSUE | {"parts": parts, "bridges": bridges} | options
    return variant(CLOCK | {"threshold": float(threshold), "onset": onset}, modes)


def designs():
    return {
        "ten": variant(CLOCK | {"threshold": 10.0}, MODES),
        "thirteen": variant(CLOCK | {"threshold": 13.0}, MODES),
        "frozen": region(learn_inner=False, learn_input=False),
        "afferents": region(learn_inner=False),
        "inner": region(learn_input=False),
        "isolated": region(learn_inner=False, recurrent=0.0),
        "strong": region(drive=0.90, recurrent=0.04, threshold=95.0),
        **{f"h{n}": region(n) for n in (1, 2, 3, 4, 6, 8, 16)},
        "cut": region(4, 0),
        "wide": region(4, 4),
        "layers": region(4, shape="layers"),
        "clusters": region(4, shape="clusters"),
    }


def modify(probe, seed, index, mode):
    if mode == "nominal":
        return probe
    if mode in fragments.CHALLENGES + fragments.INTERRUPTED:
        return fragments.perturb(probe, seed, index, mode)
    cue = list(probe["cue"])
    random.Random(f"fragment/{seed}/{index}").shuffle(cue)
    if mode == "clean":
        prefix = []
    elif mode in ("noise", "foil"):
        if mode == "noise":
            source = range(128)
        else:
            source = bank("still")[NOVEL[index % 3], "hry"[(index // 3) % 3]]
        prefix = sorted(random.Random(f"early/{seed}/{index}").sample(source, 12))
    else:
        raise ValueError("unknown prefix")
    # Identical question fragments, independent of the earlier volley.
    # Both subsequent signs arrive 400 us early relative to the question.
    return {
        "cue": prefix,
        "frames": [
            {"at": 1600, "cue": sorted(cue[:10])},
            {"at": 1800, "cue": sorted(cue[10:18])},
            {"at": 2000, "cue": sorted(cue[18:])},
            *[{"at": 1200 + f["at"], "cue": f["cue"]} for f in probe["frames"]],
        ],
    }


def exposure(seed, index, mode):
    """Matched flashes without a movement or other instruction."""
    if mode == "silent":
        cue, frames = [], []
    else:
        field = random.Random(f"flash/{seed}/{index}").sample(range(128), 20)
        if mode == "split":
            cue = sorted(field[:10])
            frames = [{"at": 180, "cue": sorted(field[10:])}]
        elif mode == "together":
            cue, frames = sorted(field), []
        else:
            raise ValueError("unrecognized timing exposure")
    return {"cue": cue, "frames": frames, "effect": None, "frozen": False}


def request(seed, world, spec):
    setup = job(seed, world, spec)
    if "timing_exposure" in spec:
        setup["lessons"].extend(exposure(seed, i, spec["timing_exposure"]) for i in range(96))
    original = setup["probes"]
    setup["probes"] = [modify(original[i], seed, i, k) for k in spec["modes"] for i in PANEL] + [
        {"cue": ()}
    ]
    return setup


def check(seed, spec, records):
    outputs = []
    for w, r in zip((0, 1), records, strict=True):
        query = request(seed, w, spec)
        if digest(query) != r["request"]:
            raise ValueError("changed stimulus")
        outputs.append(inspect(query, r["response"]))
        verify_limits(query, r["response"])
    if records[0]["response"]["weights"][3:] != records[1]["response"]["weights"][3:]:
        raise ValueError("tissue influenced by the demonstration")
    return outputs


def capture(binary, seed, spec):
    records = [simulate(binary, request(seed, w, spec)) for w in range(2)]
    check(seed, spec, records)
    return records


def trigger(trial):
    return next((t for t, b in trial["events"] if int(b, 16) >> 931 & 63), None)


def measure(item):
    d = item["description"]
    seed, spec = d["seed"], d["spec"]
    outputs = check(seed, spec, item["records"])
    original = job(seed, 0, spec)["probes"]
    result = {}
    if spec["modes"][0] != "nominal":
        raise ValueError("missing reference panel")
    for j, key in enumerate(spec["modes"]):
        start = j * len(PANEL)
        traces = [dict(zip(PANEL, z[start : start + len(PANEL)], strict=True)) for z in outputs]
        if key in ("abort1", "abort2"):
            trials = [
                t
                for r in item["records"]
                for t in r["response"]["tests"][start : start + len(PANEL)]
            ]
            result[key] = {
                "triggered": mean(trigger(t) is not None for t in trials),
                "released": mean(bool(downstream(t, 0)) for t in trials),
            }
            continue
        rates = joint(seed, traces, original)
        decisions = []
        for w, (r, state) in enumerate(zip(item["records"], traces, strict=True)):
            z = r["response"]["tests"]
            for i, k in enumerate(PANEL):
                trial = z[start + i]
                t = trigger(trial)
                first = expected = 1651 if j else 51
                if key in fragments.CHALLENGES:
                    steps = modify(original[k], seed, k, key)["frames"]
                    offset = int(key in ("split16", "split22"))
                    first = steps[offset]["at"] + 51
                    expected = steps[offset + spec.get("fragment", 2) - 1]["at"] + 51
                early = t is not None and t < first
                ontime = (
                    (t == expected)
                    if key in fragments.CHALLENGES
                    else t is not None and 0 <= t - expected <= 40
                )
                aligned = t is not None and downstream(trial, t - 51) == downstream(z[i], 0)
                hit = None
                if k >= 240:
                    chosen = (k % 2) ^ w
                    hit = (state[k] >> 480 & EYES) == mask(original[k]["frames"][chosen]["cue"])
                decisions.append((early, ontime, aligned, hit))
        rates.update(
            {
                m: mean(v for v in group if v is not None)
                for m, group in zip(
                    ("early", "timely", "identical", "unseen"),
                    zip(*decisions, strict=True),
                    strict=True,
                )
            }
        )
        result[key] = rates
    return result


def describe(rows):
    starts = {}
    for item in rows:
        meta = item["description"]
        starts.setdefault(str(meta["seed"]), {})[meta["name"]] = measure(item)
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
