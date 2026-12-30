"""Learn a visual question on single signs, then transfer it to unseen two-frame inputs."""

import json
import random
import subprocess
from collections import Counter, defaultdict
from itertools import combinations, product
from statistics import mean

from .forecast_search import run
from .position import PAIRS, QUESTIONS
from .selection import build as previous
from .selection_search import variant
from .trials import NOVEL, TRAIN, bank, digest, encode, targets

REVISION = "94a1b087c8c9916e07da63a843562a54ce572731"
SEEDS = list(range(30360, 30366))
UNSEEN = "hry"
BITS = (0, 1)
EYES = (1 << 128) - 1
DEFAULTS = {
    "timing": "paired",
    "paths": [2400, 3600],
    "threshold": 1.28,
    "presence": 0.87,
    "support": 0.89,
    "integration": 340.0,
    "image": 0.75,
    "drive": 0.75,
    "low": 0.105,
    "high": 0.41,
    "rate": 0.002,
    "depression": 0.0,
    "learn_gate": True,
    "learn_response": True,
}


def design(program="SS", vary=False, **options):
    return {"program": program, "vary": vary, "config": DEFAULTS | options}


def designs():
    return {
        "paired": design(),
        "mixed": design(timing="mixed"),
        "cross": design(timing="cross"),
        "long": design(timing="long"),
        "short": design(timing="short"),
        "no_gate": design(learn_gate=False),
        "no_motor": design(learn_response=False),
        "fixed": design(learn_gate=False, learn_response=False),
        "NS": design("NS"),
        "SN": design("SN"),
        "PP": design("PP"),
        "FF": design("FF"),
        "variable": design(vary=True),
        "variable_low": design(vary=True, threshold=1.09),
    }


def additional(seed, spec):
    eye = bank("still")
    rng = random.Random(f"visual-noise/{seed}")
    fake = [tuple(sorted(rng.sample(range(128), 24))) for _ in range(6)]
    for name in ("unfamiliar", "noise"):
        for v, (i, j), rev, q in product(NOVEL, combinations(range(3), 2), BITS, BITS):
            a, b = (j, i) if rev else (i, j)
            pair = (
                [eye[v, UNSEEN[p]] for p in (a, b)]
                if name == "unfamiliar"
                else [fake[2 * NOVEL.index(v) + side] for side in (rev, 1 - rev)]
            )
            if name == "noise" and (i, j) != (0, 1):
                continue
            yield {
                "cue": eye[v if spec["vary"] else TRAIN[0], QUESTIONS[q]],
                "frames": [
                    {"at": at, "cue": image} for at, image in zip((2400, 3600), pair, strict=True)
                ],
            }


def build(seed, world, spec):
    if world not in BITS:
        raise ValueError("unknown query meaning")
    v = variant(spec["program"]) | {"vary_question": spec["vary"]}
    obj = previous(seed, world, v)
    tests = obj["probes"]
    tests[-1:-1] = additional(seed, spec)
    return {
        "seed": seed,
        "timed_visual": spec["config"],
        "lessons": obj["lessons"],
        "probes": tests,
    }


def pack(record):
    # A reversible bit set per timestamp keeps all cell identities, including
    # repeated field activity, without duplicating an integer timestamp per spike.
    phases = [record["training"], record["tests"]]
    phases.extend(entry["tests"] for entry in record.get("trajectory", []))
    phases.extend(entry["tests"] for entry in record.get("threshold_probes", []))
    for phase in phases:
        for t in phase:
            observed = defaultdict(int)
            for cell, when in t.pop("spikes"):
                if not 0 <= cell < record.get("cells", 640) or observed[when] & (1 << cell):
                    raise ValueError("invalid or duplicate spike")
                observed[when] |= 1 << cell
            t["events"] = [[when, format(bits, "x")] for when, bits in sorted(observed.items())]
    return record


def mask(ids):
    return sum(1 << int(i) for i in ids)


def trace(t, size=640, *, buffered=False, second=None, inhibitory_copy=False):
    cells = 0
    repeated = 0
    last = 0
    patterns = {}
    copies = {}
    for when, code in t["events"]:
        active = int(code, 16)
        if not (
            type(when) is int
            and last < when <= 64000
            and 0 < active < 1 << size
            and code == format(active, "x")
        ):
            raise ValueError("invalid time, cell range or format")
        last = when
        entered = (active >> (675 if buffered else 0)) & EYES
        if second is not None:
            entered |= ((active >> second) & EYES) << 128
        if entered:
            patterns[when] = entered
        if inhibitory_copy and (copy := active >> 937 & EYES):
            copies[when] = copy
        repeated |= active & cells
        cells |= active
    # Both the raw and hold fields can fire again at the next image.
    allowed = EYES | (((1 << 32) - 1) << 160)
    if buffered:
        allowed |= ((1 << 256) - 1) << 675
    if inhibitory_copy:
        if not buffered or copies != {t + 20: x & EYES for t, x in patterns.items() if x & EYES}:
            raise ValueError("inhibitory relay differs from its primary electrode")
        allowed |= EYES << 937
    if second is not None:
        allowed |= EYES << second
        if buffered:
            allowed |= (EYES << (second + 128)) | (EYES << (second - 512))
    if repeated & ~allowed:
        raise ValueError("unexpected repeated activation")
    return cells, patterns


def same_config(v, w):
    if isinstance(v, dict):
        return (
            isinstance(w, dict)
            and v.keys() == w.keys()
            and all(same_config(x, w[k]) for k, x in v.items())
        )
    if isinstance(v, list):
        return (
            isinstance(w, list)
            and len(v) == len(w)
            and all(same_config(x, y) for x, y in zip(v, w, strict=True))
        )
    if type(v) is float:
        return type(w) in (float, int) and abs(v - w) <= 1e-6
    return type(v) is type(w) and v == w


def second_field(config):
    if "dual" not in config:
        return None
    if "regulator" not in config:
        raise ValueError("two visual fields require regulated selection")
    if "clock" not in config:
        return 675
    if "onset" in config["clock"]:
        return 1513 if config["clock"]["onset"].get("paired_relay") else 1321
    return 1065 if "inhibitory_copy" in config["clock"] else 937


def readout(bits, config):
    code = bits >> 480 & EYES
    if (start := second_field(config)) is not None:
        code |= (bits >> (start + 384) & EYES) << 128
    return code


def inspect(job, result):
    config = job["timed_visual"]
    size, edges = (675, 20160) if "regulator" in config else (640, 15904)
    if "practice" in config.get("regulator", {}):
        edges += 32
    buffered = "clock" in config
    latency = 600 if buffered else 0
    if buffered:
        size += 262
        edges += 1792
    tissue = config.get("clock", {}).get("onset")
    if "inhibitory_copy" in config.get("clock", {}):
        size += 128
        edges += 896
    if tissue is not None:
        size += 384
        edges += 7680
        if tissue.get("paired_relay"):
            size += 192
        elif "suppression" in tissue:
            edges += 768
    second = second_field(config)
    if second is not None:
        size += 768 if buffered else 512
        edges += 5632 if buffered else 4608
        if buffered:
            second += 512
    if result["seed"] != job["seed"] or result["cells"] != size or result["contacts"] != edges:
        raise ValueError("wrong network")
    plastic = [config["learn_gate"], config["learn_response"]]
    if "regulator" in config:
        plastic.append(config["regulator"]["learn"])
    banks = [(4096, 0.0001)] * len(plastic)
    if tissue is not None:
        plastic.extend((tissue["learn_input"], tissue["learn_inner"]))
        banks.extend((3072, tissue[k]) for k in ("drive", "recurrent"))
    if not same_config(config, result["timed_visual"]):
        raise ValueError("wrong setting")
    if len(result["weights"]) != len(plastic):
        raise ValueError("missing weights")
    for group, learn, (count, start) in zip(result["weights"], plastic, banks, strict=True):
        if (
            len(group) != count
            or any(not 0 <= x <= 1 for x in group)
            or (not learn and any(abs(x - start) > max(1e-8, start * 1e-7) for x in group))
        ):
            raise ValueError("missing or changed weights")
    measured = []
    for phase, field in (("training", "lessons"), ("tests", "probes")):
        for t, stimulus in zip(result[phase], job[field], strict=True):
            cells, patterns = trace(
                t,
                size,
                buffered=buffered,
                second=second,
                inhibitory_copy="inhibitory_copy" in config.get("clock", {}),
            )
            entry = [
                (1, stimulus["cue"]),
                *((1 + p["at"], p["cue"]) for p in stimulus.get("frames", ())),
            ]
            if patterns != {at: mask(cues) for at, cues in entry if cues}:
                raise ValueError("input did not reach the graph")
            goal = stimulus.get("effect")
            demo = 0 if goal is None else 255 << (goal * 8)
            if cells >> 128 & 0xFFFFFFFF != demo:
                raise ValueError("leaked or missing demonstration")
            if demo and not any(
                when == 6201 + latency and int(code, 16) >> 128 & 0xFFFFFFFF == demo
                for when, code in t["events"]
            ):
                raise ValueError("incorrect demonstration time")
            for n, learn in zip(t["changes"], plastic, strict=True):
                if (
                    type(n) is not int
                    or n < 0
                    or (n > 0 and (phase == "tests" or not learn or stimulus.get("frozen")))
                ):
                    raise ValueError("unexpected plasticity")
            if phase == "tests":
                measured.append(cells)
    if measured[-1]:
        raise ValueError("blank input must be silent")
    return measured


def check_family(seed, spec, records):
    cases = []
    first = None
    for w, row in zip(BITS, records, strict=True):
        job = build(seed, w, spec)
        if digest(job) != row["request"]:
            raise ValueError("different visual history")
        cases.append(inspect(job, row["response"]))
        visible = job["probes"], [(m["cue"], m["frames"]) for m in job["lessons"]]
        if first is not None and visible != first:
            raise ValueError("query meaning leaks into the stimuli")
        first = visible
    if spec["program"] == "PP" and records[0] != records[1]:
        raise ValueError("different responses despite identical supervision")
    return cases


def simulate(binary, job):
    result = subprocess.run(
        [binary, "--timed-visual"], input=encode(job) + b"\n", stdout=subprocess.PIPE, check=True
    )
    return {"request": digest(job), "response": pack(json.loads(result.stdout))}


def capture(binary, seed, spec):
    records = [simulate(binary, build(seed, w, spec)) for w in BITS]
    check_family(seed, spec, records)
    return records


def choose(bits):
    scores = [(bits >> (608 + 8 * k) & 255).bit_count() for k in range(4)]
    if not any(scores):
        return -2
    return scores.index(max(scores)) if scores.count(max(scores)) == 1 else -1


def passed(panel, frames, requests):
    """Require the exact downstream electrode set, no missing or extra cell."""
    return all(
        (bits >> 480 & EYES) == mask(frames[k]["cue"])
        for bits, k in zip(panel, requests, strict=True)
    )


def assess(seed, values, probes):
    address = targets(seed, 0)
    out = {}
    for view, offset in (("seen", 0), ("new", 72)):
        totals = Counter()
        for start in range(offset, offset + 72, 4):
            pair = PAIRS[start // 4 % 6]
            success = exact = True
            for j in range(4):
                rev, query = divmod(j, 2)
                idx = start + j
                for w, row in enumerate(values):
                    slot = query ^ w
                    right = choose(row[idx]) == address[pair[rev ^ slot]]
                    copied = passed([row[idx]], probes[idx]["frames"], [slot])
                    totals["correct"] += right
                    totals["routed"] += copied
                    totals["quiet"] += choose(row[idx]) == -2
                    totals["tie"] += choose(row[idx]) == -1
                    success = success and right
                    exact = exact and copied
            totals["full"] += success
            totals["exact"] += exact
        out[view] = {k: n / (18 if k in ("full", "exact") else 144) for k, n in totals.items()}
    for name, start, end in (("unfamiliar", 240, 276), ("noise", 276, 288)):
        ok = [
            passed([r[i] for r in values], probes[i]["frames"], [i % 2, 1 - i % 2])
            for i in range(start, end)
        ]
        out[name] = {
            "paired": mean(ok),
            "exact": mean(all(ok[i : i + 4]) for i in range(0, len(ok), 4)),
        }
    return out


def describe(rows):
    results = {}
    for row in rows:
        meta = row["description"]
        n, spec = meta["seed"], meta["spec"]
        cases = check_family(n, spec, row["records"])
        scores = assess(n, cases, build(n, 0, spec)["probes"])
        results.setdefault(str(n), {})[meta["name"]] = scores
    means = {
        k: {
            view: {f: mean(s[k][view][f] for s in results.values()) for f in x}
            for view, x in stages.items()
        }
        for k, stages in next(iter(results.values())).items()
    }
    return {"starts": results, "means": means}


if __name__ == "__main__":
    run(SEEDS, designs(), describe, REVISION, capture, check_family)
