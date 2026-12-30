"""Prespecified inhibition of motor updates at previously weakened contacts."""

from itertools import product
from statistics import mean

from .estimates import estimate
from .forecast_search import run
from .guards import REVISION, WORLDS, checked, simulate, validate
from .interference import switches
from .relearning import build as history
from .relearning import fixed_bit

SEEDS = list(range(30120, 30152))
LEARN = ("motor", "both")
BRANCHES = ("repeat", "other")
METHODS = ("free", "decreased", "random")


def designs():
    plans = {}
    for swap, learning, kind, branch in product((0, 1), LEARN, METHODS, BRANCHES):
        spec = {"swap": swap, "learning": learning, "branch": branch}
        if kind != "free":
            spec["guard"] = {"since": 36, "kind": "decreased", "randomize": kind == "random"}
        plans[f"{swap}-{learning}-{kind}-{branch}"] = spec
    return plans


def build(seed, w, spec):
    job = history(seed, w, {"swap": spec["swap"], "history": "ab", "branch": spec["branch"]})
    job.pop("intervention")
    job["lessons"] = job["lessons"][:108]
    job["at"] = [0, 36, 72, 108]
    job["partition"] = {"after": 72, "learning": spec["learning"], "compare": []}
    if "guard" in spec:
        job["partition"]["guard"] = spec["guard"]
    return job


def check_family(seed, spec, records):
    panel = checked(seed, spec, records, factory=build)
    for w, row in enumerate(records):
        validate(spec, row["response"])
        if spec["branch"] == "other" and panel[w][72] != panel[w ^ 1][72]:
            raise ValueError("unseen association distinguishable in prehistory")
    return panel


def capture(binary, seed, spec):
    records = [simulate(binary, build(seed, w, spec)) for w in WORLDS]
    check_family(seed, spec, records)
    return records


def measure(seed, arm, panel):
    out = {}
    for role, tag in (("a" if arm == "repeat" else "d", "target"), ("b", "b")):
        pre = switches(seed, panel, role, 72)
        post = switches(seed, panel, role, 108)
        if role == "d" and any(pre.values()):
            raise ValueError("successful transfer before first exposure")
        out[tag] = mean(post.values())
        out[tag + "_pre"] = mean(pre.values())
        out[tag + "_kept"] = mean(pre[k] and post[k] for k in pre)
        out[tag + "_gained"] = mean(not pre[k] and post[k] for k in pre)
    out["both"] = (out["target"] + out["b"]) / 2
    out["change"] = out["both"] - (out["target_pre"] + out["b_pre"]) / 2
    return out


def summarize(rows, seeds):
    by_seed = {}
    prefix = {}
    gates = {}
    for trial in rows:
        meta = trial["description"]
        spec, seed = meta["spec"], meta["seed"]
        swap = spec["swap"]
        records = trial["records"]
        panel = check_family(seed, spec, records)
        for w in WORLDS:
            old = w if spec["branch"] == "repeat" else (w & 2) + fixed_bit(seed, swap)
            key = seed, swap, old
            past = [panel[w][t] for t in (0, 36, 72)]
            if prefix.setdefault(key, past) != past:
                raise ValueError("different prehistory")
            if "guard" in spec:
                gate = records[w]["response"]["guard"]
                rule = tuple(sorted(spec["guard"].items()))
                if gates.setdefault((key, rule), gate) != gate:
                    raise ValueError("later task affected chosen motor contact")
        by_seed.setdefault(str(seed), {})[meta["name"]] = measure(seed, spec["branch"], panel) | {
            "fixed": mean(validate(spec, row["response"]) for row in records)
        }
    if sorted(by_seed) != list(map(str, seeds)):
        raise ValueError("different starts")
    starts = {}
    for s, x in by_seed.items():
        starts[s] = {
            k[2:]: {field: mean(x[str(j) + k[1:]][field] for j in (0, 1)) for field in values}
            for k, values in x.items()
            if k.startswith("0-")
        }
    means = {
        k: {field: mean(x[k][field] for x in starts.values()) for field in v}
        for k, v in starts[str(seeds[0])].items()
    }
    return starts, means


def describe(rows):
    starts, means = summarize(rows, SEEDS)
    contrasts = {}
    for mode, branch, other in product(LEARN, BRANCHES, ("random", "free")):
        a, b = f"{mode}-decreased-{branch}", f"{mode}-{other}-{branch}"
        contrasts[b] = {
            f: estimate(
                [x[a][f] - x[b][f] for x in starts.values()],
                0.975 if branch == "repeat" and other == "random" and f == "both" else 0.95,
            )
            for f in ("both", "target", "target_gained", "target_kept", "b", "b_kept")
        }
    return {
        "starts": starts,
        "means": means,
        "contrasts": contrasts,
        "primary": {mode: contrasts[f"{mode}-random-repeat"]["both"] for mode in LEARN},
    }


if __name__ == "__main__":
    run(SEEDS, designs(), describe, REVISION, capture, check_family)
