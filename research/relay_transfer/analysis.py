"""Audit exact budgets and pulse identity before scoring the neural responses."""

import argparse
import itertools
from collections import defaultdict
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory

import numpy as np

from ndm_choice.analysis import check, interval
from neural_scaling import runner
from neural_scaling.fit_models import crossed
from selectivity.tables import write
from temporal_access.study import checksum

from .study import BANK, CAPTURES, FAMILIES, HERE, LAB, SEEDS, name

KINDS = {"raster": FAMILIES, "desktop": CAPTURES}
WINDOW = 10_000
CONTACTS = 9 * BANK
CELLS = 3 * BANK + BANK // 4
EPSILON = 1e-6
THRESHOLD = 0.85
LAYOUTS = ("direct", "relay")
BANKS = ("input", "relay", "output")
BINS = 5


def trial_valid(trial, inputs, cut):
    spikes = trial["spikes"]
    check(len(spikes) == 4, "population count")
    for i, events in enumerate(spikes):
        upper = BANK if i < 3 else BANK // 4
        check(
            all(0 <= t < WINDOW and 0 <= u < upper for t, u in events), "spike bounds"
        )
        check(sorted(events) == events, "spike order")
    check(spikes[0] == inputs, "input spikes differ from paired stimulus")
    check(
        trial["active_contacts"] == CONTACTS - (0 if cut is None else BANK),
        "active count",
    )
    check(len(trial["arrivals"]) == len(trial["magnitude"]) == 9, "arrival lanes")
    check(all(0 <= v for v in trial["magnitude"]), "inaccurate current")
    if cut is not None:
        check(trial["arrivals"][cut] == trial["magnitude"][cut] == 0, "cut leaked")
    else:
        check(trial["canceled"] == 0, "unexpected interruption")


def expected_input(background, pulses):
    return sorted(
        [*pulses, *([t, i] for t in range(0, WINDOW, 900) for i in background)]
    )


def audit(record):
    data = record["result"]
    check(
        record["digest"] == runner.digest(data) and record["cost"]["exit"] == 0,
        "native history",
    )
    arms = {(a["adaptive"], a["layout"]): a for a in data["arms"]}
    check(len(arms) == len(data["arms"]) == 4, "arm count")
    budgets = [a["budget"] for a in arms.values()]
    check(
        all(
            [
                b["cells"],
                b["inhibitory_cells"],
                b["contacts"],
                b["active_contacts"],
                b["afferent_contacts"],
            ]
            == [CELLS, BANK // 4, CONTACTS, CONTACTS, 2 * BANK]
            for b in budgets
        ),
        "cell/contact inventory",
    )
    common = [{k: v for k, v in b.items() if k != "wiring_hash"} for b in budgets]
    check(
        common == [common[0]] * 4, "weight, arrival amplitude, or delay budgets changed"
    )
    for layout in LAYOUTS:
        check(
            arms[False, layout]["budget"] == arms[True, layout]["budget"],
            "adaptation changed structure",
        )
    check(
        arms[False, "direct"]["budget"] != arms[False, "relay"]["budget"],
        "afferent endpoints did not change",
    )
    check(data["window_us"] == WINDOW, "duration")
    n = len(record["pictures"])
    check(n == (8 if record["kind"] == "raster" else 12), "wrong number of frames")
    strong, weak = data["strong_pulses"], data["weak_pulses"]
    check(len(strong) == len(weak) == n, "sensory samples")
    for full, small in zip(strong, weak, strict=True):
        check(
            [p for p in full if p[0] in (250, 3850)] == small,
            "weak stimulus is not a subset",
        )
    by_arm = {}
    for key, arm in arms.items():
        by_condition = {(c["crowded"], c["weak"]): c for c in arm["conditions"]}
        check(len(by_condition) == 4, "condition count")
        for (crowded, dilute), condition in by_condition.items():
            bg = data["background"] if crowded else []
            expected = [
                expected_input(bg, pulses) for pulses in (weak if dilute else strong)
            ]
            trial_valid(condition["blank"], expected_input(bg, []), None)
            for trial, stim in zip(condition["trials"], expected, strict=True):
                trial_valid(trial, stim, None)
            cuts = condition["cuts"]
            check(
                len(cuts)
                == (2 if crowded and dilute and key == (True, "relay") else 0),
                "cut coverage",
            )
            for cut, lane in zip(cuts, (4, 6), strict=False):
                for trial, stim in zip(cut, expected, strict=True):
                    trial_valid(trial, stim, lane)
        by_arm[key] = by_condition
    mirror = []
    for adaptive, crowded, dilute in itertools.product((False, True), repeat=3):
        a, b = [by_arm[adaptive, layout][crowded, dilute] for layout in LAYOUTS]
        for x, y in zip(
            [a["blank"], *a["trials"]], [b["blank"], *b["trials"]], strict=True
        ):
            for left, right in ((0, 0), (1, 2), (2, 1), (3, 3)):
                mirror.append(int(x["spikes"][left] == y["spikes"][right]))
    return by_arm, budgets, {"checks": len(mirror), "equal": sum(mirror)}


def histogram(events):
    values = np.zeros(BINS * BANK, dtype=np.float64)
    for t, i in events:
        values[t // (WINDOW // BINS) * BANK + i] += 1
    return values


def cosine(u, v):
    scale = np.linalg.norm(u) * np.linalg.norm(v)
    return float(np.clip(np.dot(u, v) / scale, -1.0, 1.0)) if scale else None


def classify(scores, scene):
    own = scores[scene]
    other = max(
        (x for i, x in enumerate(scores) if i != scene and x is not None), default=-2.0
    )
    return (
        int(own is not None and own - other > EPSILON),
        int(own is not None and own >= THRESHOLD > other),
        own - other if own is not None else None,
    )


def first_difference(actual, blank):
    a = set(map(tuple, actual))
    b = set(map(tuple, blank))
    return min((t for t, _ in a.symmetric_difference(b)), default=None)


def readout(trials, templates, blank, bank):
    baseline = histogram(blank["spikes"][bank])
    vectors = [histogram(t["spikes"][bank]) for t in templates]
    for scene, trial in enumerate(trials):
        spikes = trial["spikes"][bank]
        v = histogram(spikes)
        reference = [cosine(v, x) for x in vectors]
        delta = [cosine(v - baseline, x - baseline) for x in vectors]
        active = len({i for _, i in spikes})
        yield {
            "scene": scene,
            "bank": BANKS[bank],
            "scores": reference,
            "delta_scores": delta,
            "spikes": len(spikes),
            "active": active,
            "first_us": spikes[0][0] if spikes else None,
            "differential_us": first_difference(spikes, blank["spikes"][bank]),
            "arrivals": trial["arrivals"],
            "magnitude": trial["magnitude"],
            "canceled": trial["canceled"],
            "contacts": trial["active_contacts"],
        }


def extract(record):
    by_arm, budgets, mirror = audit(record)
    half = len(record["pictures"]) // 2
    job = record["job"]
    base = {"kind": record["kind"], "seed": job["seed"], "family": job["family"]}
    boxes = []
    for (adaptive, layout), conditions in by_arm.items():
        for (crowded, weak), condition in conditions.items():
            refs, probes = condition["trials"][:half], condition["trials"][half:]
            blank = condition["blank"]
            control = {
                **base,
                "adaptive": adaptive,
                "layout": layout,
                "crowded": crowded,
                "weak": weak,
            }
            for bank in range(3):
                boxes.extend(
                    {**control, "cut": "none", **x}
                    for x in readout(probes, refs, blank, bank)
                )
            for cut, item in zip(
                ("return", "parallel"), condition["cuts"], strict=False
            ):
                boxes.extend(
                    {**control, "cut": cut, **x}
                    for x in readout(item[half:], refs, blank, 2)
                )
    answer = {
        **base,
        "pictures": record["pictures"],
        "sha": record["digest"],
        "cost": record["cost"],
        "budgets": budgets,
        "mirror": mirror,
        "trials": boxes,
    }
    return answer


def jobs():
    for kind, families in KINDS.items():
        for family, seed in itertools.product(families, SEEDS):
            yield kind, family, seed


def compile_raw(origin):
    meta = runner.load(origin / "manifest.json.gz")
    check(meta["build"].endswith("--example relay_transfer"), "wrong campaign")
    records = []
    for kind, family, seed in jobs():
        key = name(kind, {"family": family, "seed": seed})
        row = runner.load(origin / (key + ".json.gz"))
        check(
            (row["kind"], row["job"]["family"], row["job"]["seed"])
            == (kind, family, seed),
            "wrong job",
        )
        records.append(extract(row))
    return {"manifest": meta, "records": records}


def mean(rows, key):
    return sum(r[key] for r in rows) / len(rows)


def expand(data):
    sessions = []
    for item in data["records"]:
        key = {k: item[k] for k in ("kind", "family", "seed")}
        buckets = defaultdict(list)
        for t in item["trials"]:
            ident = tuple(
                t[k] for k in ("layout", "adaptive", "crowded", "weak", "bank", "cut")
            )
            buckets[ident].append(t)
        for (layout, adaptive, crowded, weak, bank, cut), ts in sorted(buckets.items()):
            ordered = sorted(ts, key=lambda t: t["scene"])
            expected_n = 4 if key["kind"] == "raster" else 6
            check(
                [t["scene"] for t in ordered] == list(range(expected_n)),
                "missing trial",
            )
            effects = [classify(t["scores"], t["scene"]) for t in ordered]
            raw = [classify(t["delta_scores"], t["scene"])[0] for t in ordered]
            margin = [r[2] for r in effects if r[2] is not None]
            delays = [
                t["differential_us"]
                for t in ordered
                if t["differential_us"] is not None
            ]
            sessions.append(
                {
                    **key,
                    "layout": layout,
                    "adaptive": adaptive,
                    "crowded": crowded,
                    "weak": weak,
                    "bank": bank,
                    "cut": cut,
                    "trials": len(ordered),
                    "strict": sum(r[0] for r in effects) / expected_n,
                    "separated": sum(r[1] for r in effects) / expected_n,
                    "differential_strict": sum(raw) / expected_n,
                    "silent": sum(t["active"] == 0 for t in ordered) / expected_n,
                    "saturated": sum(t["active"] * 10 >= 9 * BANK for t in ordered)
                    / expected_n,
                    "active_mean": mean(ordered, "active"),
                    "spike_mean": mean(ordered, "spikes"),
                    "margin_mean": sum(margin) / len(margin) if margin else None,
                    "differential_us": median(delays) if delays else None,
                    "differential_absent": 1 - len(delays) / expected_n,
                    "extra_bank_active": any(
                        t["arrivals"][3 if layout == "direct" else 4] > 0
                        for t in ordered
                    ),
                    "removed_arrivals": sum(t["canceled"] for t in ordered),
                }
            )
    return sessions


def summarize(data):
    check(
        [(r["kind"], r["family"], r["seed"]) for r in data["records"]] == list(jobs()),
        "incomplete design",
    )
    for source, sha in data["manifest"]["source"].items():
        check(checksum(LAB.parents[1] / source) == sha, "source differs: " + source)
    sessions = expand(data)
    lookup = defaultdict(list)
    for r in sessions:
        key = tuple(
            r[k]
            for k in ("kind", "layout", "adaptive", "crowded", "weak", "bank", "cut")
        )
        lookup[key].append(r)
    groups = []
    for key, rows in sorted(lookup.items()):
        group = {
            **dict(
                zip(
                    ("kind", "layout", "adaptive", "crowded", "weak", "bank", "cut"),
                    key,
                    strict=True,
                )
            )
        }
        check(len(rows) == len(SEEDS) * len(KINDS[group["kind"]]), "incomplete row")
        group.update(n=len(rows), trials=sum(r["trials"] for r in rows))
        for metric in (
            "strict",
            "separated",
            "differential_strict",
            "silent",
            "saturated",
            "active_mean",
            "spike_mean",
            "differential_absent",
            "extra_bank_active",
        ):
            group[metric] = mean(rows, metric)
        delays = [
            r["differential_us"] for r in rows if r["differential_us"] is not None
        ]
        group["session_median_differential_us"] = median(delays) if delays else None
        groups.append(group)
    effects = []
    gates = []
    for kind in KINDS:
        stored = {}
        for adaptive, crowded, weak in itertools.product((False, True), repeat=3):
            a, b = (
                lookup[kind, layout, adaptive, crowded, weak, "output", "none"]
                for layout in ("relay", "direct")
            )
            for metric in ("strict", "differential_strict", "silent", "saturated"):
                a_obs, b_obs = (crossed(x, lambda r, m=metric: r[m]) for x in (a, b))
                stats = interval(a_obs - b_obs)
                effects.append(
                    {
                        "kind": kind,
                        "adaptive": adaptive,
                        "crowded": crowded,
                        "weak": weak,
                        "comparison": "relay_minus_direct",
                        "metric": metric,
                        **stats,
                    }
                )
                stored[adaptive, crowded, weak, metric] = stats
        a = lookup[kind, "relay", True, True, True, "output", "none"]
        for cut in ("return", "parallel"):
            b = lookup[kind, "relay", True, True, True, "output", cut]
            for metric in ("strict", "differential_strict", "silent"):
                a_obs, b_obs = (crossed(x, lambda r, m=metric: r[m]) for x in (a, b))
                effects.append(
                    {
                        "kind": kind,
                        "adaptive": True,
                        "crowded": True,
                        "weak": True,
                        "comparison": "intact_minus_" + cut,
                        "metric": metric,
                        **interval(a_obs - b_obs),
                    }
                )
        source = mean(
            lookup[kind, "direct", True, True, True, "input", "none"], "strict"
        )
        weak = stored[True, True, True, "strict"]
        strong = stored[True, True, False, "strict"]
        silence = stored[True, True, True, "silent"]
        passed = (
            weak["mean"] >= 0.10
            and weak["low"] > 0
            and strong["mean"] >= -0.05
            and silence["mean"] <= 0.10
            and source >= 0.90
        )
        gates.append(
            {
                "kind": kind,
                "input_strict": source,
                "gain_weak": weak["mean"],
                "weak_low": weak["low"],
                "weak_high": weak["high"],
                "gain_strong": strong["mean"],
                "excess_silence": silence["mean"],
                "passed": passed,
            }
        )
    budgets = [
        {
            **{k: r[k] for k in ("kind", "seed", "family")},
            **r["budgets"][0],
            **{f"mirror_{k}": v for k, v in r["mirror"].items()},
        }
        for r in data["records"]
    ]
    return {
        "sessions": sessions,
        "groups": groups,
        "effects": effects,
        "gates": gates,
        "budgets": budgets,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path)
    parser.add_argument("--replay", type=Path)
    parser.add_argument("--output", type=Path, default=HERE / "results")
    args = parser.parse_args()
    file = args.output / "observations.json.gz"
    if args.raw:
        data = compile_raw(args.raw)
        args.output.mkdir(exist_ok=False, parents=True)
        tables = summarize(data)
        runner.save(file, data)
        for key, rows in tables.items():
            write(args.output / (key + ".csv"), rows)
    data = runner.load(file)
    tables = summarize(data)
    with TemporaryDirectory() as tmp:
        for key, rows in tables.items():
            path = Path(tmp) / (key + ".csv")
            write(path, rows)
            check(
                path.read_bytes() == (args.output / path.name).read_bytes(),
                "changed report: " + key,
            )
    if args.replay:
        second = compile_raw(args.replay)
        for a, b in zip(data["records"], second["records"], strict=True):
            check(
                {k: v for k, v in a.items() if k != "cost"}
                == {k: v for k, v in b.items() if k != "cost"},
                "recorded outputs changed on replay",
            )
        print(
            len(data["records"]),
            "identical native histories, including full spike and arrival hashes",
        )
    print("Gates", tables["gates"])


if __name__ == "__main__":
    main()
