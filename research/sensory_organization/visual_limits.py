"""Interventions on the question image, cursor and timing in copies of the same network."""

from collections import Counter
from functools import cache
from statistics import mean

from .temporal import BITS, EYES, REVISION, build, choose, inspect, mask, run, simulate
from .temporal import designs as pilot
from .trials import NOVEL, TRAIN, bank, digest, targets

SEEDS = list(range(30440, 30448))
SHIFTS = (-600, -400, -200, -100, -50, 0, 50, 100, 200, 400, 600)


def designs():
    return {k: pilot()[k] for k in ("paired", "variable", "variable_low")}


def conditions():
    return {
        **{v: (v, "still", "still", 0, 0) for v in TRAIN + NOVEL},
        "cursor_q": ("base", "stimuli", "still", 0, 0),
        "cursor_image": ("base", "still", "stimuli", 0, 0),
        "cursor_both": ("base", "stimuli", "stimuli", 0, 0),
        "blank_q": ("base", None, "still", 0, 0),
        **{f"shift_{t}": ("base", "still", "still", t, t) for t in SHIFTS if t},
        **{f"first_{t}": ("base", "still", "still", t, 0) for t in (-200, 200)},
        **{f"second_{t}": ("base", "still", "still", 0, t) for t in (-200, 200)},
    }


@cache
def trials():
    panel = []
    for view, question, content, first, second in conditions().values():
        for v in NOVEL:
            for a, b in ("im", "cx", "ic", "mx", "ix", "mc"):
                for left, right in ((a, b), (b, a)):
                    for q in "wg":
                        panel.append(
                            {
                                "cue": () if question is None else bank(question)[view, q],
                                "frames": [
                                    {"at": 2400 + first, "cue": bank(content)[v, left]},
                                    {"at": 3600 + second, "cue": bank(content)[v, right]},
                                ],
                            }
                        )
    return panel + [{"cue": ()}]


def request(seed, world, spec):
    return build(seed, world, spec) | {"probes": trials()}


def capture(binary, seed, spec):
    records = [simulate(binary, request(seed, w, spec)) for w in BITS]
    check_family(seed, spec, records)
    return records


def check_family(seed, spec, records):
    x = []
    for w, r in zip(BITS, records, strict=True):
        job = request(seed, w, spec)
        if r["request"] != digest(job):
            raise ValueError("unrecognized visual trials")
        x.append(inspect(job, r["response"]))
    return x


def measure(row):
    d = row["description"]
    seed = d["seed"]
    pair = check_family(seed, d["spec"], row["records"])
    ports = targets(seed, 0)
    out = {}
    for j, key in enumerate(conditions()):
        count = Counter()
        for start in range(72 * j, 72 * (j + 1), 4):
            choices = ("im", "cx", "ic", "mx", "ix", "mc")[start // 4 % 6]
            full = passed = silent = True
            for i in range(start, start + 4):
                reverse, q = divmod(i % 4, 2)
                for w, tests in enumerate(pair):
                    slot = q ^ w
                    y = tests[i]
                    image = trials()[i]["frames"][slot]["cue"]
                    code = y >> 480 & EYES
                    active = y >> 192 & 0xFFFFFFFF
                    on = active >> (16 * slot) & 65535
                    off = active >> (16 * (1 - slot)) & 65535
                    goal = ports["imcx".index(choices[reverse ^ slot])]
                    response = choose(y)
                    count["correct"] += response == goal
                    count["routed"] += code == mask(image)
                    count["on"] += on.bit_count() / 16
                    count["off"] += off.bit_count() / 16
                    count["quiet"] += response == -2
                    count["tie"] += response == -1
                    full = full and response == goal
                    passed = passed and code == mask(image)
                    silent = silent and response == -2 and not code and not active
            count["full"] += full
            count["exact"] += passed
            count["silent"] += silent
        out[key] = {
            k: n / (18 if k in ("full", "exact", "silent") else 144) for k, n in count.items()
        }
    return out


def describe(rows):
    results = {}
    for row in rows:
        meta = row["description"]
        results.setdefault(str(meta["seed"]), {})[meta["name"]] = measure(row)
    means = {
        name: {
            key: {k: mean(s[name][key][k] for s in results.values()) for k in scores}
            for key, scores in t.items()
        }
        for name, t in next(iter(results.values())).items()
    }
    return {"starts": results, "means": means}


if __name__ == "__main__":
    run(SEEDS, designs(), describe, REVISION, capture, check_family)
