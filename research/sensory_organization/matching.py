"""Pair early and late sources of local contacts without seeing any motor labels."""

import random
from collections import Counter, defaultdict

from .graph_audit import audit, inspect
from .inputs import TRAIN
from .regional_survey import combination
from .trials import digest, questions, run, validate_trace

REVISION = "c18bd9f9acbfe98f7d7a40a4f604051d618f3b68"
TIMES = ("interleaved", "inverted")


def fast(s, timing):
    if timing not in TIMES or not 240 <= s < 480:
        raise ValueError("unrecognized mixed region")
    return (s % 10 < 5) == (timing == "interleaved")


def match(seed, timing, local, activity):
    if len(local) != 240 or len(activity) != 240 or any(len(row) != 6 for row in local):
        raise ValueError("incomplete local inputs")
    pools = defaultdict(lambda: [[], []])
    for t, row in enumerate(local, 240):
        if len(set(row)) != 6 or t in row or any(s // 120 != t // 120 for s in row):
            raise ValueError("invalid contact or region")
        if fast(t, timing):
            continue
        for j, s in enumerate(row):
            n = activity[s - 240]
            if not 0 <= n <= 12:
                raise ValueError("unexpected spike count")
            if n > 0:
                pools[t, s % 5 == 4, n][int(not fast(s, timing))].append(12 * t + j)
    rng = random.Random(f"match/{seed}/{timing}")
    pairs = []
    for (t, sign, n), (left, right) in sorted(pools.items()):
        rng.shuffle(left)
        rng.shuffle(right)
        for a, b in zip(left, right, strict=False):
            pairs.append([a, b])
    if not pairs:
        raise ValueError("no non-silent contacts to compare")
    return sorted(pairs)


def calibration(seed, timing):
    spec = combination(timing=timing)
    return {
        "seed": seed,
        "settings": spec["settings"],
        "layout": spec["layout"],
        "trace": True,
        "lessons": [],
        "at": [0],
        "probes": questions("still", views=TRAIN),
    }


def select(binary, seed, timing):
    job = calibration(seed, timing)
    net = inspect(binary, seed, job["layout"])
    summary = audit(net)
    record = run(binary, job)
    responses = record["response"]["series"][0]["responses"][:-1]
    traces = [q.get("trace", []) for q in responses]
    frequency = Counter(s for row in traces for s, _ in row)
    activity = [frequency[i] for i in range(240, 480)]
    local = [row[:6] for row in net["internal"][240:]]
    return {
        "graph": summary,
        "local": local,
        "core": [row[:6] for row in net["internal"][:240]],
        "activity": activity,
        "trace": traces,
        "request": record["request"],
        "pairs": match(seed, timing, local, activity),
    }


def verify_mask(seed, timing, sample):
    if sample["request"] != digest(calibration(seed, timing)) or len(sample["trace"]) != 12:
        raise ValueError("invalid calibration panel")
    active = Counter()
    for row in sample["trace"]:
        validate_trace(row, {"parts": 4})
        active.update(s for s, _ in row)
    counts = [active[i] for i in range(240, 480)]
    local = sample["local"]
    if sample["graph"]["local"] != digest(sample["core"] + local):
        raise ValueError("local contacts differ from graph summary")
    if sample["activity"] != counts or match(seed, timing, local, counts) != sample["pairs"]:
        raise ValueError("altered contacts or activity")
    ids = set()
    for a, b in sample["pairs"]:
        t, j = divmod(a, 12)
        other, k = divmod(b, 12)
        x, y = local[t - 240][j], local[other - 240][k]
        if (
            t != other
            or fast(t, timing)
            or not fast(x, timing)
            or fast(y, timing)
            or (x % 5 == 4) != (y % 5 == 4)
            or active[x] != active[y]
            or not active[x]
            or a in ids
            or b in ids
        ):
            raise ValueError("unmatched controls")
        ids.update((a, b))
