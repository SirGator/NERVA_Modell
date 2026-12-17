"""External attribution of sensor-code changes; never called by the receptor host."""

import argparse
from collections import defaultdict
from statistics import median
from tempfile import TemporaryDirectory
from pathlib import Path

from baby0.state import fingerprint
from baby0.vm import require
from neural_scaling import runner
from selectivity.tables import write

from .capture import HERE, HISTORY, PAIRED, TRANSFER, inputs, trajectory

MODES = tuple(f"{signal}_{gain}" for signal in ("contrast", "difference", "residual")
              for gain in (1, 8))
PRIMARY = "residual_8"


def spike_hash(code):
    # Same event stream as the unmodified host. External inputs reach
    # a unit-threshold receptor at separate, suprathreshold arrivals.
    value = 0xCBF29CE484222325
    for t, cell in code:
        for component in (cell, t):
            for b in component.to_bytes(8, "little"):
                value = ((value ^ b) * 0x100000001B3) & ((1 << 64) - 1)
    return value


def kind(row):
    action = row["result"]["action"]
    if action in ("a", "b"):
        require(row["event"] == {"key": action}, "missing key receipt")
        return action
    if action == "click":
        return "tile" if row["event"]["used"] else "unused_click"
    if action == "wait":
        return "wait"
    return "blocked" if row["blocked"] else "cursor"


def representations(code):
    require(code == sorted(code) and all(0 <= i < 384 and 250 <= t <= 2600 for t, i in code),
            "invalid pulse code")
    return {
        "exact": tuple(map(tuple, code)),
        "binned": tuple(sorted((t // 250, i) for t, i in code)),
        "counts": tuple(sorted(i for _, i in code)),
        "carriers": frozenset(i for _, i in code),
    }


def compare(actual, control):
    x, y = representations(actual), representations(control)
    return {k: int(x[k] != y[k]) for k in x} | {
        "added": len(x["carriers"] - y["carriers"]),
        "lost": len(y["carriers"] - x["carriers"]),
        "pulses": len(actual), "control": len(control),
        "first_us": actual[0][0] if actual else None,
    }


def aggregate(key, rows):
    times = [r["first_us"] for r in rows if r["first_us"] is not None]
    return {
        **key, "n": len(rows),
        **{k: sum(r[k] for r in rows)
           for k in ("visible", "pooled", "exact", "binned", "counts", "carriers", "drift",
                     "pulses", "control")},
        "added_one": sum(r["added"] > 0 for r in rows),
        "added_two": sum(r["added"] >= 2 for r in rows),
        "active": len(times), "first_median_us": median(times) if times else None,
    }


def historical(data):
    sessions = runner.load(HISTORY)["records"]
    require(len(sessions) == 36, "missing historical sessions")
    selection = {(*r["case"], probe["step"]): probe for r in runner.load(TRANSFER)["records"]
                 for probe in r["observed"]}
    unique = {}
    groups, picked, events, preimages = defaultdict(list), [], [], defaultdict(set)
    for r in sessions:
        _, sequence = trajectory(r, False)
        key = runner.digest(sequence)
        response = data[key]
        fresh = key not in unique
        categories = [kind(row) for row in r["rows"]]
        require(unique.setdefault(key, categories) == categories, "ambiguous duplicate")
        for i, row in enumerate(r["rows"], 1):
            current, following = response[i - 1], response[i]
            prior = current["actual"]["contrast_1"]
            original = row["result"]
            require(len(prior) == original["spikes"][0] == original["receptor_pulses"]
                    and spike_hash(prior) == original["hashes"][0], "G/H sensor mismatch")
            category = categories[i - 1]
            if category in ("a", "b"):
                preimages[row["before"]].add(category)
            changes = following["changes"]
            visible = row["before"] != row["after"]
            require(visible == (changes["pixels"] > 0), "physical change mismatch")
            if not visible:
                require(following["actual"] == following["repeat"], "false fork difference")
            if fresh:
                events.append({"sequence": key, "step": i, "category": category, **changes})
            case = (r["seed"], r["context"], r["arm"], i)
            selected = selection.get(case)
            for mode in MODES:
                x = following["actual"][mode]
                y = following["repeat"][mode]
                values = {
                    "visible": int(visible), "pooled": int(bool(changes["pooled"])),
                    "drift": int(current["actual"][mode] != y), **compare(x, y),
                }
                groups["sessions", category, mode].append(values)
                if fresh:
                    groups["distinct", category, mode].append(values)
                if selected:
                    require(selected["action"] == original["action"], "transfer probe mismatch")
                    picked.append({
                        "seed": case[0], "context": case[1], "arm": case[2], "step": i,
                        "phase": selected["phase"], "action": selected["action"],
                        "effect_targets": len(selected["target"]), "mode": mode, **values,
                        "new_ids": " ".join(map(str, sorted(
                            {id_ for _, id_ in x} - {id_ for _, id_ in y}
                        ))),
                    })
    require(len(picked) == len(selection) * len(MODES), "transfer checks incomplete")
    require(set(data) == set(unique), "extra historical sequence")
    rows = [aggregate({"unit": unit, "category": cat, "mode": mode}, samples)
            for (unit, cat, mode), samples in sorted(groups.items())]
    paired = defaultdict(dict)
    for r in picked:
        if r["action"] in ("a", "b"):
            paired[r["seed"], r["context"], r["arm"], r["phase"], r["mode"]][r["action"]] = r
    pair_rows = []
    for (seed, context, arm, phase, mode), pair in sorted(paired.items()):
        if set(pair) == {"a", "b"}:
            a, b = pair["a"], pair["b"]
            pair_rows.append({
                "seed": seed, "context": context, "arm": arm, "phase": phase, "mode": mode,
                "step_a": a["step"], "step_b": b["step"],
                "strict": int(min(a["added"], b["added"]) >= 2 and a["new_ids"] != b["new_ids"]),
            })
    return {
        "history": rows, "pixels": events, "transfer": picked, "transfer_pairs": pair_rows,
        "inventory": [{"sessions": len(sessions), "distinct": len(unique),
                       "original_sensor_matches": sum(len(r["rows"]) for r in sessions),
                       "key_preimages": len(preimages),
                       "both_keys_same_preimage": sum(len(v) == 2 for v in preimages.values())}],
    }


def triple(wait, a, b):
    codes = [representations(c) for c in (wait, a, b)]
    result = {k: int(len({c[k] for c in codes}) == 3) for k in codes[0]}
    new = [c["carriers"] - codes[0]["carriers"] for c in codes[1:]]
    first = [tuple(sorted((t // 250, i) for i, t in {j: s for s, j in reversed(c)}.items()))
             for c in (wait, a, b)]
    return {
        **result, "first_only_bins": int(len(set(first)) == 3),
        "new_a": len(new[0]), "new_b": len(new[1]),
        "strict": int(min(map(len, new)) >= 2 and new[0] != new[1]),
        "pulses_wait": len(wait), "pulses_a": len(a), "pulses_b": len(b),
    }


def controlled(data):
    selection = runner.load(PAIRED)
    cases = defaultdict(dict)
    for r in selection["records"]:
        key = runner.digest(trajectory(r, True)[1])
        require(r["event"] == ({} if r["action"] == "wait" else {"key": r["action"]}),
                "HID receipt")
        start, post = data[key]
        require(post["changes"]["pixels"] > 0 or r["action"] == "wait", "no physical effect")
        for arm in ("actual", "repeat", "band", "outside"):
            for gain in (1, 8):
                require(post[arm][f"residual_{gain}"] == post[arm][f"difference_{gain}"],
                        "initial temporal traces diverge")
        cases[r["tile"], r["pointer"]][r["action"]] = (r, start, post)
    require(len(cases) == 6 and len(selection["records"]) == 18, "incomplete triplets")
    trials, sources = [], []
    for (tile, pointer), case in sorted(cases.items()):
        require(set(case) == {"a", "b", "wait"}, "missing physical arm")
        require(len({r["before"] for r, _, _ in case.values()}) == 1
                and len({r["after"] for r, _, _ in case.values()}) == 3, "physical pairing")
        w, _, control = case["wait"]
        require(w["before"] == w["after"] and control["changes"]["pixels"] == 0,
                "unstable wait image")
        require(all(p["repeat"] == control["actual"] for _, _, p in case.values()), "drift")
        for action in ("a", "b", "wait"):
            post = case[action][2]
            for mode in MODES:
                sources.append({
                    "tile": tile, "pointer": pointer, "action": action, "mode": mode,
                    **post["changes"],
                    "outside_pixels": post["changes"]["pixels"] - post["changes"]["band"],
                    "band_reproduces": post["actual"][mode] == post["band"][mode],
                    "outside_like_wait": post["outside"][mode] == control["actual"][mode],
                })
        for section in ("actual", "band", "outside"):
            for mode in MODES:
                codes = [case[k][2][section][mode] for k in ("wait", "a", "b")]
                trials.append({
                    "tile": tile, "pointer": pointer, "section": section, "mode": mode,
                    **triple(*codes),
                })
    groups = []
    for section in ("actual", "band", "outside"):
        for mode in MODES:
            subset = [r for r in trials if r["section"] == section and r["mode"] == mode]
            groups.append({"section": section, "mode": mode, "triplets": len(subset),
                           **{k: sum(r[k] for r in subset) for k in
                              ("strict", "exact", "binned", "first_only_bins", "counts",
                               "carriers", "pulses_wait", "pulses_a", "pulses_b")}})
    score = {r["mode"]: r["strict"] for r in groups if r["section"] == "actual"}
    return {
        "triplets": trials, "paired": groups, "sources": sources,
        "gate": [{"primary": PRIMARY, "strict": score[PRIMARY], "n": 6,
                  "passed": score[PRIMARY] >= 4
                  and score[PRIMARY] > max(score["contrast_1"], score["contrast_8"])}],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=HERE / "results")
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    bundle = runner.load(args.root / "observations.json.gz")
    require(bundle["inputs"] == inputs() and bundle["transfer"] == fingerprint(TRANSFER),
            "source or plan changed")
    tables = historical(bundle["history"]) | controlled(bundle["paired"])
    with TemporaryDirectory() as work:
        for name, rows in tables.items():
            dest = args.root / (name + ".csv")
            temp = Path(work) / dest.name if args.verify else dest
            write(temp, rows)
            if args.verify:
                require(temp.read_bytes() == dest.read_bytes(), f"changed {name}")
    print(tables["inventory"][0], tables["gate"][0])


if __name__ == "__main__":
    main()
