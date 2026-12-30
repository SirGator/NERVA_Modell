"""Identify the active visual rule and replay the next 500 ms with or without its signed tags."""

import json
import subprocess
from collections import Counter
from itertools import product

from sensory_organization.trials import digest, encode

from . import visual_placement as base
from .cohort import batches, run

REVISION = "f6fcb553fa517c050dbf2026687518ecd5a034d8"
SEEDS = list(range(31650, 31674))
RULES = ("Automatic", "Pair", "Three")


def name(profile, active, rule):
    return f"{profile}_{'on' if active else 'off'}_{rule.lower()}"


def specification(profile, active, rule):
    return {
        "architecture": base.PROFILE[profile],
        "neuromodulation": active,
        "rule": rule,
        "rule_probes": list(range(49)),
    }


def designs():
    return {
        name(k, m, r): specification(k, m, r)
        for k, m, r in product(base.PROFILE, (False, True), RULES)
    }


def check(seed, spec, record):
    z = record["response"]
    a = z["assay"]
    if (
        record["request"] != digest(base.request(seed, spec))
        or z["seed"] != seed
        or z["config"]["seed"] != seed
        or z["architecture"] != spec["architecture"]
        or z["config"]["architecture"] != z["architecture"]
        or z["rule"] != spec["rule"]
        or z["config"]["neuromodulation"] != spec["neuromodulation"]
        or not z["config"]["learning"]
        or any(z["config"][k] for k in ("feedback", "development", "homeostasis"))
        or z["sensor"]
        != {"mode": "Rgb", "resolution": 16, "coding": "Deterministic", "max_rate_hz": 120.0}
        or len(z["initial"]) != 4936
        or len(z["graph"]["edges"]) != 4936
        or len(a["history"]) != 50
        or len(a["weights"]) != 4936
        or len(a["last_frame"]) != 4936
        or a["rule"] not in ("Pair", "Three")
        or a["kept"]["cleared"]
        or a["cleared"]["cleared"] != len(a["tags"])
    ):
        raise ValueError("unmatched learning assay")
    for mode in ("kept", "cleared"):
        d = a[mode]
        if (
            len(d["rest"]) != 10
            or len(d["weights"]) != 4936
            or len(d["trials"]) != 49
            or d["trials"][-1]["input"]
            or not all(p["input"] for p in d["trials"][:-1])
        ):
            raise ValueError("wrong pause or image count")


def capture(binary, seed, spec):
    job = base.request(seed, spec)
    z = json.loads(subprocess.check_output([binary], input=encode(job)))
    record = {"request": digest(job), "response": z}
    check(seed, spec, record)
    return record


def changed(a, b):
    return {i for i, (l, r) in enumerate(zip(a, b, strict=True)) if l != r}


def outcomes(z):
    a = z["assay"]
    kept = a["kept"]
    cleared = a["cleared"]
    tags = {i for i, v, t in a["tags"]}
    prior = changed(z["initial"], a["weights"])
    late = changed(a["weights"], kept["weights"])
    removed = changed(a["weights"], cleared["weights"])
    effect = changed(kept["weights"], cleared["weights"])
    fields = {
        "three": int(a["rule"] == "Three"),
        "practice_updates": sum(s["updates"] for s in a["history"]),
        "changed": len(prior),
        "first_dark": len(changed(a["last_frame"], a["weights"])),
        "tags": len(tags),
        "signals": len(a["signals"]),
        "rest_updates": sum(s["updates"] for s in kept["rest"]),
        "rest": len(late),
        "rest_untagged": len(late - tags),
        "rest_cleared": len(removed),
        "rest_effect": len(effect),
        "rest_signals": int(kept["signals"] != cleared["signals"]),
        "rest_spikes": sum(
            s["input"] + len(s["core"]) + len(s["motor"])
            for d in (kept, cleared)
            for s in d["rest"]
        ),
    }
    for name in ("visual", "inner", "motor"):
        fields["practice_" + name] = 0
        fields["rest_" + name] = 0
    for i, src, dst, *_ in z["graph"]["edges"]:
        area = "motor" if dst >= 1024 else "inner" if src >= 768 else "visual"
        fields["practice_" + area] += i in prior
        fields["rest_" + area] += i in late
    fields.update(base.compare(kept["trials"], cleared["trials"]))
    return fields


def groups(values):
    out = {k: outcomes(z) for k, z in values.items()}
    for k in base.PROFILE:
        reference = values[name(k, False, "Pair")]
        for active in (False, True):
            for r in RULES:
                y = values[name(k, active, r)]
                if any(y[q] != reference[q] for q in ("seed", "graph", "initial", "sensor")) or (
                    [s["input"] for s in y["assay"]["history"]]
                    != [s["input"] for s in reference["assay"]["history"]]
                ):
                    raise ValueError("unmatched graph, initialization or sensory exposure")
            auto = name(k, active, "Automatic")
            expected = "Three" if active or k == "hippocampal" else "Pair"
            out[auto]["matched"] = int(
                values[auto]["assay"] == values[name(k, active, expected)]["assay"]
            )
    return out


def decision(starts):
    out = {}
    for k in base.PROFILE:

        def rows(active, rule, profile=k):
            return [z[name(profile, active, rule)] for z in starts.values()]

        auto = sum(r["matched"] for m in (False, True) for r in rows(m, "Automatic"))
        neutral = sum(
            t["tags"] > 0 and t["changed"] == 0 and p["changed"] > 0
            for t, p in zip(rows(False, "Three"), rows(False, "Pair"), strict=True)
        )
        delayed = rows(True, "Three")
        n = sum(r["rest"] >= 50 for r in delayed)
        valid = sum(
            not any(r[f] for f in ("rest_cleared", "rest_untagged", "rest_spikes", "rest_signals"))
            for r in delayed
        )
        pair = sum(
            r["rest"] == r["rest_cleared"] == 0 for m in (False, True) for r in rows(m, "Pair")
        )
        out[k] = {
            "automatic": {"matched": auto, "passed": auto == 48},
            "without_field": {"starts": neutral, "passed": neutral == 24},
            "delayed": {"starts": n, "controlled": valid, "passed": n >= 20 and valid == 24},
            "pair": {"unchanged": pair, "passed": pair == 48},
        }
    return out


def report(rows):
    starts = {}
    totals = {}
    for n, items in batches(rows):
        values = {v["description"]["name"]: v["records"]["response"] for v in items}
        if len(values) != len(items) or set(values) != set(designs()):
            raise ValueError("missing or duplicate condition")
        results = groups(values)
        starts[str(n)] = results
        for key, z in results.items():
            totals.setdefault(key, Counter()).update(z)
    if list(starts) != list(map(str, SEEDS)):
        raise ValueError("different starts")
    return {"starts": starts, "means": totals, "decisions": decision(starts)}


if __name__ == "__main__":
    run(SEEDS, designs(), report, REVISION, capture, check)
