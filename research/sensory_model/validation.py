"""Cross-process model check using raw RGB and a separate continuous reference run."""

from functools import cache
from itertools import combinations, product
from pathlib import Path
from statistics import mean
from tempfile import TemporaryDirectory

from sensory_organization.forecast_search import run
from sensory_organization.selection import exercises
from sensory_organization.temporal import inspect, simulate
from sensory_organization.trials import NOVEL, bank, digest, targets

from .model import Model, decode, selection
from .samples import fit_example, stimulation, teaching

REVISION = "e9f410ccba06a58912becf7236687ebf8c32a097"
SEEDS = list(range(30540, 30564))
PAIRS = tuple(a + b for a, b in combinations("imcx", 2))
BITS = (0, 1)


def designs():
    return {v: {"view": v} for v in NOVEL}


def sequences():
    for key in (*PAIRS, "ry"):
        for reverse, q, motion in product(BITS, BITS, product("01", repeat=3)):
            yield key, key[::-1] if reverse else key, q, motion
    for letter, slot, q in product("imcx", BITS, BITS):
        yield "single", ("-" + letter if slot else letter + "-"), q, "111"


@cache
def raw_inputs(v):
    return [
        stimulation(v, "wg"[q] + pair, motion, [(1, -1), (-1, 0), (0, 1)])
        for _, pair, q, motion in sequences()
    ] + [{"frames": []}]


@cache
def inputs_digest(v):
    return digest(raw_inputs(v))


def reference(seed, w, v, regulator=False):
    # This run starts empty, bypasses the foreground and never reloads.
    book = bank("still")
    lessons = exercises(
        seed, w, {"program": "SS", "vary_question": True, "prefix": 2400, "lag": 1200}, []
    )
    tests = [
        {
            "cue": book[v, "wg"[q]],
            "frames": [
                {"at": 2400 + 1200 * i, "cue": book[v, k]} for i, k in enumerate(pair) if k != "-"
            ],
        }
        for _, pair, q, _ in sequences()
    ] + [{"cue": []}]
    return selection(seed, lessons, tests, regulator)


def capture(binary, seed, spec):
    view = spec["view"]
    regulator = spec.get("regulator", False)
    out = []
    with TemporaryDirectory() as tmp:
        for w in BITS:
            folder = Path(tmp) / str(w)
            fit_example(binary, folder, view, seed, w, regulator)
            actions = Model.load(folder, binary).predict(raw_inputs(view))
            direct = simulate(binary, reference(seed, w, view, regulator))
            out.append(
                {
                    "loaded": actions,
                    "reference": direct,
                    "images": inputs_digest(view),
                    "practice": digest(teaching(seed, w)),
                }
            )
    check(seed, spec, out)
    return out


def check(seed, spec, records):
    view = spec["view"]
    results = []
    for w, r in zip(BITS, records, strict=True):
        job = reference(seed, w, view, spec.get("regulator", False))
        baseline = r["reference"]
        if (
            baseline["request"] != digest(job)
            or r["images"] != inputs_digest(view)
            or r["practice"] != digest(teaching(seed, w))
        ):
            raise ValueError("wrong physical input or reference lessons")
        answers = inspect(job, baseline["response"])
        a = r["loaded"]
        delta = [y != decode(m) for y, m in zip(a, answers, strict=True)]
        if a[-1] != decode(0):
            raise ValueError("activity on the empty trial")
        results.append((a, delta))
    return results


def score(seed, v, results):
    ports = dict(zip("imcx", targets(seed, 0), strict=True))
    groups = {key: [] for key in PAIRS}
    routed = []
    motor = []
    unknown = []
    active = []
    needed = []
    silence = []
    for i, (tag, pair, q, _) in enumerate(sequences()):
        for w, (responses, _) in enumerate(results):
            x = responses[i]
            key = pair[q ^ w]
            exact = x["electrodes"] == list(bank("still")[v, key])
            if tag == "single":
                if key == "-":
                    silence.append(x["state"] == "silent")
                else:
                    needed.append(x["motor"] == ports[key])
            elif tag == "ry":
                unknown.append(exact)
                active.append(x["state"] == "active")
            else:
                hit = x["motor"] == ports[key]
                groups[tag].append(hit)
                motor.append(hit)
                routed.append(exact)
    return {
        "mismatch": sum(sum(delta) for _, delta in results),
        "full": sum(all(items) for items in groups.values()),
        "motor": sum(motor),
        "routed": sum(routed),
        "novel": int(all(unknown)),
        "passed": sum(unknown),
        "untrained_choice": sum(active),
        "present": sum(needed),
        "absent": sum(silence),
    }


def describe(rows):
    results = {}
    for row in rows:
        meta = row["description"]
        v, seed = meta["spec"]["view"], meta["seed"]
        paired = check(seed, meta["spec"], row["records"])
        results.setdefault(str(seed), {})[meta["name"]] = score(seed, v, paired)
    means = {
        v: {k: mean(r[v][k] for r in results.values()) for k in next(iter(results.values()))[v]}
        for v in next(iter(results.values()))
    }
    return {"starts": results, "means": means}


if __name__ == "__main__":
    run(SEEDS, designs(), describe, REVISION, capture, check)
