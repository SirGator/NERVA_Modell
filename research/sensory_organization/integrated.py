"""Feed measured contrast spikes through the established electrodes into visual selection."""

from collections import Counter
from functools import cache
from itertools import product
from statistics import mean

from .competition_confirmation import chosen
from .foreground import KEYS, VIEWS
from .inputs import BASE
from .signed_onset import REVISION
from .temporal import BITS, EYES, build, choose, inspect, mask, run, simulate
from .trials import NOVEL, bank, digest, read, targets

SEEDS = list(range(30500, 30524))
RETINA = "917fc9dde620c4a52df51f9ca0fa4debeaf71c7e21f33b717c79cba63c7b4420"
SWITCHES = tuple("".join(bits) for bits in product("01", repeat=3))
QUESTIONS = "wg"
SYMBOLS = "imcx"
PAIRS = ("im", "cx", "ic", "mx", "ix", "mc")


def designs():
    return {
        "lateral": chosen(),
        "cut": chosen(inhibition=0.0),
        "constant": chosen(span=0.0),
    }


@cache
def fields():
    rows = read(BASE / "results/polar.json.gz")
    data = [
        [
            r["description"]["name"],
            r["description"]["seed"],
            [t["cue"] for t in r["records"][0]["response"]["tests"]],
        ]
        for r in rows
    ]
    if digest(data) != RETINA:
        raise ValueError("unexpected upstream electrode archive")
    output = {}
    for name, i, tests in data:
        for j, key in enumerate(KEYS):
            for source, offset in (("0", 10), ("1", 0)):
                output[name, VIEWS[i], key, source] = tuple(tests[j + offset])
    return output


def cases():
    for view, pair, rev, q in product(NOVEL, PAIRS, BITS, BITS):
        yield view, pair[::-1] if rev else pair, q


def variants():
    return [(kind, state) for kind in ("fixed", "both") for state in SWITCHES] + [
        (kind, state)
        for kind in ("point", "one", "twice", "either", "mixed")
        for state in ("000", "111")
    ]


def cue(electrodes, kind, state, view, pair, query):
    codes = [
        electrodes[kind, view, s, t] for s, t in zip(QUESTIONS[query] + pair, state, strict=True)
    ]
    return {
        "cue": codes[0],
        "frames": [{"at": 2400, "cue": codes[1]}, {"at": 3600, "cue": codes[2]}],
    }


@cache
def panel():
    """Only physically distinct inputs require a new frozen fork."""
    electrodes = fields()
    probes = []
    physical = {}
    indices = {}
    for kind, state in variants():
        locations = []
        for view, pair, q in cases():
            frame = cue(electrodes, kind, state, view, pair, q)
            signature = frame["cue"], frame["frames"][0]["cue"], frame["frames"][1]["cue"]
            if signature not in physical:
                physical[signature] = len(probes)
                probes.append(frame)
            locations.append(physical[signature])
        indices[kind + "_" + state] = locations
    return probes + [{"cue": ()}], indices


def request(seed, world, spec):
    return build(seed, world, spec) | {"probes": panel()[0]}


def capture(binary, seed, spec):
    records = [simulate(binary, request(seed, w, spec)) for w in BITS]
    check(seed, spec, records)
    return records


def check(seed, spec, records):
    pair = []
    for w, r in zip(BITS, records, strict=True):
        job = request(seed, w, spec)
        if digest(job) != r["request"]:
            raise ValueError("changed physical input")
        pair.append(inspect(job, r["response"]))
    return pair


def evaluation(seed, rows):
    probes, indices = panel()
    port = dict(zip(SYMBOLS, targets(seed, 0), strict=True))
    out = {}
    flags = {}
    for tag, ptr in indices.items():
        total = Counter()
        movements = []
        copies = []
        for i, (v, pair, q) in zip(ptr, cases(), strict=True):
            for w, r in enumerate(rows):
                slot = q ^ w
                y = choose(r[i])
                code = r[i] >> 480 & EYES
                target = port[pair[slot]]
                ref = mask(bank("still")[v, pair[slot]])
                presented = mask(probes[i]["frames"][slot]["cue"])
                total["correct"] += y == target
                total["quiet"] += y == -2
                total["tie"] += y == -1
                total["routed"] += code == presented
                total["reference"] += code == ref
                movements.append(y == target)
                copies.append(code == ref)
        passed = [all(movements[i : i + 8]) for i in range(0, 144, 8)]
        flags[tag] = passed
        out[tag] = {k: n / 144 for k, n in total.items()} | {
            "full": mean(passed),
            "exact": mean(all(copies[i : i + 8]) for i in range(0, 144, 8)),
        }
    for kind in ("fixed", "both"):
        out[kind + "_all"] = {
            "complete": mean(
                all(flags[kind + "_" + state][j] for state in SWITCHES) for j in range(18)
            )
        }
    return out


def describe(rows):
    by_seed = {}
    control = {}
    for row in rows:
        meta = row["description"]
        n, name = meta["seed"], meta["name"]
        data = check(n, meta["spec"], row["records"])
        if name in ("lateral", "cut"):
            for w, r in enumerate(row["records"]):
                trained = r["response"]["weights"], r["response"]["training"]
                if control.setdefault((n, w), trained) != trained:
                    raise ValueError("changing inhibitory output changed learning")
        by_seed.setdefault(str(n), {})[name] = evaluation(n, data)
    means = {
        k: {
            v: {f: mean(x[k][v][f] for x in by_seed.values()) for f in metrics}
            for v, metrics in cases.items()
        }
        for k, cases in next(iter(by_seed.values())).items()
    }
    return {
        "means": means,
        "starts": by_seed,
        "retina": RETINA,
        "unique_probes": len(panel()[0]) - 1,
    }


if __name__ == "__main__":
    run(SEEDS, designs(), describe, REVISION, capture, check)
