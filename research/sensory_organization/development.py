"""Explore the development of local circuitry with and without continued changes after A."""

import json
from argparse import ArgumentParser
from itertools import product
from pathlib import Path
from statistics import mean

from .graph_audit import audit, inspect
from .organization import (
    REVISION,
    RULES,
    fraction,
    future,
    record,
    restore,
    slots,
    verify_changes,
)
from .recruitment import ordered
from .regional_survey import combination
from .scores import summarize
from .trials import NOVEL, assemble, collect, read, verify, write

SEEDS = list(range(29094, 29100))
TIMES = ("interleaved", "inverted", "uniform")
CONTINUE = ("synchronous", "shuffled", "random")


def variant(t, rule, continued=False):
    spec = combination(timing=t) | {"trace": True, "stagger": [100, 300]}
    if rule != "static":
        spec["development"] = {
            "rule": rule,
            "parts": [2, 3],
            "at": [18, 36, 54, 72] if continued else [18, 36],
            "quartets": 20,
        }
    return spec


def designs():
    return ordered(
        {f"{t}-{k}": variant(t, k) for t, k in product(TIMES, RULES)}
        | {f"{t}-{k}more": variant(t, k, True) for t, k in product(TIMES[:2], CONTINUE)}
    )


def graphs(binary, seed, designs):
    out = {}
    for spec in designs.values():
        t = spec["layout"]["timing"]
        if t in out:
            continue
        net = inspect(binary, seed, spec["layout"])
        audit(net)
        out[t] = net
    return out


def evaluate(row, net, specificity=False):
    info = row["description"]
    spec = info["spec"]
    seed = info["seed"]
    recorded = row["records"]
    trials = [w["response"]["series"] for w in recorded["worlds"]]
    inner = recorded["inner"]
    if net["seed"] != seed or any(net["layout"][k] != v for k, v in spec["layout"].items()):
        raise ValueError("wrong starting topology")
    final = verify_changes(seed, spec, inner, net)
    first = spec["first"]
    left, right = ("b", "a") if first else ("a", "b")
    points = summarize(trials, seed, first=first)
    end = points["end"]
    hits = points["retain_switches"]
    result = {
        "acquire": points["first"][left + "_both"],
        "both": mean(end[k + "_both"] for k in ("a", "b")),
        "kept": hits["kept"] / hits["n"],
        "lost": hits["lost"] / hits["n"],
        "old": end[left + "_both"],
        "new": end[right + "_both"],
        "silent": end["silent"],
        "tie": end["tie"],
        "side": mean(sum(r["spikes"][2:]) for r in trials[0][-1]["responses"][12:24]),
        "within": fraction(final) - fraction(net["internal"]),
        "align_before": future(final, inner["probes"][0][12:24]),
        "align_after": future(final, inner["probes"][-1][12:24]),
    }
    if specificity:
        from .specificity import measure, scores

        evidence = scores(inner["probes"][0][12:24])
        result["specific"] = measure(evidence, final) - measure(evidence, net["internal"])
    for i, shift in enumerate(spec["stagger"]):
        start = 25 + i * 12
        variants = [
            [{"responses": m["responses"][start : start + 12]} for m in trial] for trial in trials
        ]
        values = summarize(variants, seed, first=first, views=NOVEL)["end"]
        result[f"delay{shift}"] = mean(values[k + "_both"] for k in ("a", "b"))
    return result


def check_pause(active, paused):
    # Both schedules have the same decisions at 18 and 36. The next decision
    # may first affect responses to lesson 55 after completing lesson 54.
    if (
        active["exchanges"][:2] != paused["exchanges"]
        or active["lessons"][:54] != paused["lessons"][:54]
    ):
        raise ValueError("future changes altered the past")


def summarize_starts(blocks, seeds, variants, *, specificity=False):
    starts = {}
    engines = set()
    for block, seed in zip(blocks, seeds, strict=True):
        if block["seed"] != seed:
            raise ValueError("unexpected seed")
        nets = block["graphs"]
        for net in nets.values():
            audit(net)
        results = {}
        verify(block["trials"], [seed], variants, revision=REVISION, checker=restore)
        by_name = {q["description"]["name"]: q for q in block["trials"]}
        reference = None
        continued = None
        for name, row in by_name.items():
            engines.add(row["description"]["engine"])
            t, rule, order = name.split("-")
            raw = row["records"]
            original = by_name[f"{t}-static-{order}"]["records"]
            if rule == "sham":
                if any(
                    a["response"] != b["response"]
                    for a, b in zip(raw["worlds"], original["worlds"], strict=True)
                ):
                    raise ValueError("sham surgery changed answers or weights")
                if any(raw["inner"][k] != original["inner"][k] for k in ("probes", "lessons")):
                    raise ValueError("sham surgery changed neural activity")
            if rule != "static":
                subset = slots(raw["inner"])
                if reference is None:
                    reference = subset[:80]
                if subset[:80] != reference or len(subset) != (
                    160 if rule.endswith("more") else 80
                ):
                    raise ValueError("different contact positions for the alternative choices")
                if raw["inner"]["lessons"][:18] != original["inner"]["lessons"][:18]:
                    raise ValueError("effect before local exchange")
                if rule.endswith("more"):
                    if continued is None:
                        continued = subset
                    if continued != subset:
                        raise ValueError("different contact positions after continued development")
                    paused = by_name[name.replace("more-", "-")]["records"]
                    check_pause(raw["inner"], paused["inner"])
            results[name] = evaluate(row, nets[t], specificity)
        starts[str(seed)] = {
            k.removesuffix("-ab"): {
                f: mean((results[k][f], results[k[:-2] + "ba"][f])) for f in results[k]
            }
            for k in results
            if k.endswith("-ab")
        }
    if len(engines) != 1:
        raise ValueError("mixed engines")
    return starts


def acquire(args, seeds, variants):
    data = []
    cost = []
    for seed in seeds:
        cost.append(
            collect(
                args.binary,
                args.folder,
                [seed],
                variants,
                args.jobs,
                revision=REVISION,
                runner=record,
            )
        )
        data.append(
            {
                "seed": seed,
                "graphs": graphs(args.binary, seed, variants),
                "trials": assemble(
                    args.folder, [seed], variants, revision=REVISION, checker=restore
                ),
            }
        )
    print(
        json.dumps({k: sum(r[k] for r in cost) for k in ("cpu", "wall", "complete", "executed")}),
        flush=True,
    )
    return data


def series(seeds, variants, analyze):
    p = ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("--binary", type=Path)
    p.add_argument("--folder", type=Path)
    p.add_argument("--jobs", type=int, default=5)
    p.add_argument("--estimates", required=True, type=Path)
    args = p.parse_args()
    if bool(args.binary) != bool(args.folder):
        p.error("specify both folder and binary")
    if args.binary:
        write(args.archive, acquire(args, seeds, variants))
    starts = summarize_starts(read(args.archive), seeds, variants)
    write(args.estimates, analyze(starts))
    fields = (
        "within",
        "align_before",
        "align_after",
        "acquire",
        "kept",
        "new",
        "both",
        "delay100",
        "delay300",
        "tie",
    )
    print("study", *fields)
    for k in starts[str(seeds[0])]:
        print(k, *(round(mean(d[k][f] for d in starts.values()), 4) for f in fields))


if __name__ == "__main__":
    series(SEEDS, designs(), lambda starts: {"starts": starts})
