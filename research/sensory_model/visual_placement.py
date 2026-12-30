"""Weight placement, weight resets and silent periods in the regular visual VM."""

import json
import random
import subprocess
from collections import Counter
from functools import cache
from itertools import product

from sensory_organization.foreground import raw
from sensory_organization.trials import NOVEL, TRAIN, digest, encode

from .cohort import batches, run

REVISION = "84956e796cb0cf19ef3a10da80654073485ea71e"
SEEDS = list(range(31620, 31644))
VIEWS = TRAIN + NOVEL
SIGNS = "imcxwgry"
EXPERIENCES = ("frozen", "learned")
BASE = ("rotate_visual", "rotate_inner", "mean_visual", "mean_inner")
RESETS = ("reset_visual", "reset_inner", "reset_motor", "reset_all")
DELAYS = ("trials", "20", "100")
PROFILE = {"cortical": "Cortical", "hippocampal": "Hippocampal"}


def designs():
    return {
        k: {"architecture": v, "rule": "Pair", "neuromodulation": False} for k, v in PROFILE.items()
    }


def picture(view, sign):
    """Use one field per view, anchored by the independent moving h exposure."""
    h = raw("stimuli")[view, "h"]
    x0 = min(i % 1280 for i, c in h) - 5
    y0 = min(i // 1280 for i, c in h) - 2
    data = [0] * 1024
    for i, c in raw("still")[view, sign]:
        x = i % 1280 - x0
        y = i // 1280 - y0
        if not (0 <= x < 32 and 0 <= y < 32 and 0 <= c[0] <= 255):
            raise ValueError("outside the common field")
        data[32 * y + x] = c[0]
    return data


@cache
def pictures():
    return [picture(v, c) for v, c in product(VIEWS, SIGNS)] + [[0] * 1024]


def request(seed, spec):
    rng = random.Random(f"placement/{seed}")
    items = [v * 8 + i for v in range(3) for i in range(4)]
    lessons = [i for _ in range(4) for i in rng.sample(items, len(items))] + [48, 48]
    return spec | {"seed": seed, "pictures": pictures(), "lessons": lessons}


def check(seed, spec, record):
    r = record["response"]
    if (
        record["request"] != digest(request(seed, spec))
        or r["seed"] != seed
        or r["config"]["seed"] != seed
        or r["architecture"] != spec["architecture"]
        or r["config"]["architecture"] != spec["architecture"]
        or r["rule"] != spec["rule"]
        or r["config"]["neuromodulation"] != spec["neuromodulation"]
        or any(r["config"][k] for k in ("feedback", "development", "homeostasis"))
        or r["sensor"]
        != {"mode": "Rgb", "resolution": 16, "coding": "Deterministic", "max_rate_hz": 120.0}
        or r["graph"]["processing"] != list(range(768, 1024))
        or len(r["initial"]) != 4936
    ):
        raise ValueError("different model or exposure")
    base = r["frozen"]["plans"]["reference"]
    if r["initial"] != base["weights"] or any(t[3] for t in r["frozen"]["history"]):
        raise ValueError("changed frozen control")
    inputs = [t["input"] for t in base["trials"]]
    if len(inputs) != 49 or inputs[-1] or not all(inputs[:-1]):
        raise ValueError("silent or incomplete panel")
    for mode in EXPERIENCES:
        group = r[mode]
        expected = {"reference", *BASE}
        if mode == "learned":
            expected.update(RESETS)
        if set(group["plans"]) != expected or len(group["history"]) != 50:
            raise ValueError("missing intervention or lesson")
        for name, d in group["plans"].items():
            if len(d["weights"]) != len(r["initial"]):
                raise ValueError("changed connectivity")
            delays = DELAYS if name in ("reference", "reset_all") else DELAYS[:1]
            for interval in delays:
                if [t["input"] for t in d[interval]] != inputs:
                    raise ValueError("different sensory inputs")
    if r["learned"]["plans"]["reset_all"]["weights"] != r["initial"] or [
        t[0] for t in r["learned"]["history"]
    ] != [t[0] for t in r["frozen"]["history"]]:
        raise ValueError("incomplete restoration or different training inputs")


def capture(binary, seed, spec):
    job = request(seed, spec)
    result = json.loads(subprocess.check_output([binary], input=encode(job)))
    record = {"request": digest(job), "response": result}
    check(seed, spec, record)
    return record


def compare(first, second):
    """Count cases, ignoring the ordering of simultaneous events and of held keys."""
    changes = Counter()
    for i, (l, r) in enumerate(zip(first, second, strict=True)):
        if i == 48:
            continue
        if (l["input"], l["start"], l["end"]) != (r["input"], r["start"], r["end"]):
            raise ValueError("unmatched probes")
        for name in ("core", "motor", "keys"):
            different = sorted(l[name]) != sorted(r[name])
            changes[name] += different
            if i >= 24 and i % 8 >= 4:
                changes[name + "_novel"] += different
        changes["motor_count"] += Counter(j for j, t in l["motor"]) != Counter(
            j for j, t in r["motor"]
        )
        changes["core_count"] += Counter(j for j, t in l["core"]) != Counter(
            j for j, t in r["core"]
        )
    return changes


def outcomes(z):
    result = {}
    for mode in EXPERIENCES:
        plans = z[mode]["plans"]
        reference = plans["reference"]["trials"]
        for name, plan in plans.items():
            if name != "reference":
                key = mode + "_" + name
                result[key] = compare(plan["trials"], reference)
                result[key]["changed"] = plan["report"]["changed"]
    learned = z["learned"]["plans"]
    frozen = z["frozen"]["plans"]["reference"]
    for interval, ms in zip(DELAYS, ("100", "1000", "5000"), strict=True):
        for name, p in (("learning", "reference"), ("reset", "reset_all")):
            result[f"{name}_{ms}"] = compare(learned[p][interval], frozen[interval])
    result["observed"] = {
        "updates": sum(t[3] for t in z["learned"]["history"]),
        "silent_spikes": sum(
            sum(pair)
            for d in (frozen, learned["reference"], learned["reset_all"])
            for pair in d["rest"]
        ),
    }
    return result


def decide(starts):
    def contrast(profile, left, right, metric, pct, minimum):
        gaps = [z[profile][left][metric] - z[profile][right][metric] for z in starts.values()]
        total = len(gaps) * 48
        pos = sum(x > 0 for x in gaps)
        return {
            "cases": total,
            "gain": sum(gaps),
            "wins": pos,
            "passed": pos >= minimum and sum(gaps) * 100 >= pct * total,
        }

    out = {}
    for k in PROFILE:
        for arm in EXPERIENCES:
            out[k + "_" + arm] = contrast(
                k, arm + "_rotate_visual", arm + "_rotate_inner", "keys", 5, 16
            )
        out[k + "_motor"] = contrast(k, "learning_5000", "reset_5000", "motor", 10, 16)
    out["residual"] = contrast("hippocampal", "reset_100", "reset_1000", "core", 5, 10)
    return out


def report(rows):
    starts = {}
    totals = {}
    for n, group in batches(rows):
        arms = {}
        for item in group:
            k = item["description"]["name"]
            stats = outcomes(item["records"]["response"])
            arms[k] = stats
            for name, counts in stats.items():
                totals.setdefault(k, {}).setdefault(name, Counter()).update(counts)
        starts[str(n)] = arms
    if list(starts) != list(map(str, SEEDS)) or any(
        set(g) != set(PROFILE) for g in starts.values()
    ):
        raise ValueError("different sample")
    return {"starts": starts, "means": totals, "decisions": decide(starts)}


if __name__ == "__main__":
    run(SEEDS, designs(), report, REVISION, capture, check)
