"""Confirm regional timing effects with a two-by-two learning and testing intervention."""

import json
from argparse import ArgumentParser
from pathlib import Path
from statistics import mean

from .estimates import estimate
from .recruitment import ordered
from .regional_survey import combination, graph_check
from .scores import summarize
from .trials import assemble, check_family, collect, read, verify, write

REVISION = "5b84c39cbdf625cae923de2ababfb7bb86b4af8b"
SEEDS = list(range(29200, 29240))
DELAY = ("split", "reverse", "interleaved", "inverted", "uniform")
FIELDS = (
    "both",
    "acquire",
    "kept",
    "new",
    "old",
    "accuracy",
    "tie",
    "silent",
    "side",
    "core",
    "full",
)


def local():
    # Bridge slots 6..11 and the first 240 cells are never selected.
    return [12 * t + j for t in range(240, 480) for j in range(6)]


def designs():
    return {
        f"{int(practice)}-{timing}": combination(timing=timing)
        | {"intervention": {"practice": practice, "at": [36, 72], "contacts": local()}}
        for practice in (False, True)
        for timing in DELAY
    }


def pair_metrics(row):
    d = row["description"]
    spec = d["spec"]
    first = spec["first"]
    left, right = ("b_both", "a_both") if first else ("a_both", "b_both")
    worlds = check_family(d["seed"], spec, row["records"])
    probe = "initial" if spec["intervention"].get("baseline") else "muted"
    result = {}
    for silent in (0, 1):
        times = [
            [s[0]] + [{"responses": m["intervention"][probe]} if silent else m for m in s[1:]]
            for s in worlds
        ]
        scores = summarize(times, d["seed"], first=first)
        responses = [q for s in times for q in s[-1]["responses"][12:24]]
        end = scores["end"]
        result[silent] = {
            "both": (end["a_both"] + end["b_both"]) / 2,
            "acquire": scores["first"][left],
            "kept": scores["retain_switches"]["kept"] / scores["retain_switches"]["n"],
            "new": end[right],
            "old": end[left],
            "accuracy": (end["a"] + end["b"]) / 2,
            "tie": end["tie"],
            "silent": end["silent"],
            "side": mean(sum(r["spikes"][2:]) for r in responses),
            "core": mean(sum(r["spikes"][:2]) for r in responses),
            "full": end["full"],
        }
    return result


def summarize_starts(trials, seeds=SEEDS):
    result = {}
    variants = ordered(designs())
    for i, seed in enumerate(seeds):
        block = trials[i * len(variants) : (i + 1) * len(variants)]
        verify(block, [seed], variants, revision=REVISION)
        results = {r["description"]["name"]: pair_metrics(r) for r in block}
        for j in range(len(DELAY) * 2):
            # The same exact pre-training responses must be obtained after restoring the
            # original weights in the training intervention, for both orders and all worlds.
            before, after = block[j], block[j + len(DELAY) * 2]
            for a, b in zip(before["records"], after["records"], strict=True):
                if a["response"]["series"][0] != b["response"]["series"][0]:
                    raise ValueError("the two training conditions started differently")
        sample = {}
        for train in (0, 1):
            for test in (0, 1):
                sample[f"{train}{test}"] = {
                    timing: {
                        k: mean(results[f"{train}-{timing}-{s}"][test][k] for s in ("ab", "ba"))
                        for k in FIELDS
                    }
                    for timing in DELAY
                }
        result[seed] = sample
    if len(trials) != len(variants) * len(seeds):
        raise ValueError("unexpected extra response")
    return result


def contrast(row, field):
    split = (row["split"][field] + row["reverse"][field]) / 2
    mixed = (row["interleaved"][field] + row["inverted"][field]) / 2
    same = row["uniform"][field]
    return {
        "split": split,
        "mixed": mixed,
        "uniform": same,
        "difference": split - mixed,
        "over_uniform": split - same,
        "mixed_vs_uniform": mixed - same,
    }


def report(samples):
    if sorted(samples) != SEEDS:
        raise ValueError("unexpected start families")
    means = {}
    metrics = {}
    for field in FIELDS:
        scale = {}
        for key in ("00", "01", "10", "11"):
            parts = [contrast(samples[s][key], field) for s in SEEDS]
            scale[key] = [d["difference"] for d in parts]
            means.setdefault(key, {})[field] = {k: mean(p[k] for p in parts) for k in parts[0]}
        metrics[field] = {
            k: estimate(v, 0.975 if field == "both" and k == "00" else 0.95)
            for k, v in scale.items()
        }
        for name, other in (("acute", "01"), ("training", "10"), ("combined", "11")):
            metrics[field][name] = estimate(
                [a - b for a, b in zip(scale["00"], scale[other], strict=True)],
                0.975 if field == "both" and name == "combined" else 0.95,
            )
        for k in ("over_uniform", "mixed_vs_uniform"):
            metrics[field][k] = estimate([contrast(samples[s]["00"], field)[k] for s in SEEDS])
    return {
        "primary": {k: metrics["both"][k] for k in ("00", "combined")},
        "contrasts": metrics,
        "means": means,
        "starts": {str(k): v for k, v in samples.items()},
    }


def main():
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("--binary", type=Path)
    p.add_argument("--folder", type=Path)
    p.add_argument("--jobs", type=int, default=5)
    p.add_argument("--estimates", type=Path)
    args = p.parse_args()
    if bool(args.binary) != bool(args.folder):
        p.error("supply both binary and cache directory")
    variants = ordered(designs())
    if args.binary:
        graphs = {
            str(s): graph_check(
                args.binary,
                s,
                {k: v for k, v in designs().items() if k.startswith("0-")},
                reference="0-uniform",
            )
            for s in SEEDS
        }
        write(args.archive.with_name("timing-graphs.json.gz"), graphs)
        cost = collect(args.binary, args.folder, SEEDS, variants, args.jobs, revision=REVISION)
        print(json.dumps(cost), flush=True)
        write(args.archive, assemble(args.folder, SEEDS, variants, revision=REVISION))
    result = report(summarize_starts(read(args.archive)))
    if args.estimates:
        write(args.estimates, result)
    print(json.dumps(result["primary"]))


if __name__ == "__main__":
    main()
