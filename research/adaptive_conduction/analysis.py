"""Verify timing interventions and separate retention of useful timing from drift."""

import argparse
import base64
import gzip
import itertools
import struct
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean, median
from tempfile import TemporaryDirectory

from cortex_timing.analysis import metrics
from ndm_choice.analysis import check, interval
from neural_scaling import runner
from neural_scaling.fit_models import crossed
from representation_capacity.analysis import code
from selectivity.tables import write
from temporal_access.study import checksum

from .study import DESIGN, HERE, LAB, design, material

ROOT = HERE / "results"
ARMS = (
    "frozen",
    "prescribed",
    "aligned",
    "aligned_shuffled",
    "aligned_permuted_exposure",
    "spread",
    "spread_shuffled",
    "spread_permuted_exposure",
)
LEARNED = ("aligned", "aligned_permuted_exposure", "spread", "spread_permuted_exposure")


def encode_delays(values):
    packed = struct.pack(f"<{len(values)}H", *values)
    return base64.b64encode(packed).decode("ascii")


def decode_delays(raw):
    return struct.unpack("<9216H", base64.b64decode(raw, validate=True))


def pack_archive(data):
    entries = []
    for r in data["records"]:
        obs = r["result"]
        rows = obs["arms"]
        ids, original, _ = zip(*rows[0]["shifts"], strict=True)
        settings = [
            {
                **{k: v for k, v in arm.items() if k != "shifts"},
                "terminal": encode_delays([t for _, _, t in arm["shifts"]]),
            }
            for arm in rows
        ]
        entries.append(
            {
                **r,
                "result": {
                    **obs,
                    "contacts_u16le": encode_delays(ids),
                    "start_u16le": encode_delays(original),
                    "arms": settings,
                },
            }
        )
    return {**data, "records": entries}


def unpack_archive(data):
    for r in data["records"]:
        obs = r["result"]
        ids = decode_delays(obs.pop("contacts_u16le"))
        start = decode_delays(obs.pop("start_u16le"))
        for arm in obs["arms"]:
            end = decode_delays(arm.pop("terminal"))
            arm["shifts"] = list(zip(ids, start, end, strict=True))
    return data


def extract(stage, root):
    manifest = runner.load(root / "manifest.json.gz")
    check(manifest["stage"] == stage, "wrong study")
    return {
        "manifest": manifest,
        "records": [
            runner.load(root / f"{seed}-{family}.json.gz")
            for seed, family in design(stage)
        ],
    }


def validate(row):
    data = row["result"]
    check(
        row["cost"]["exit"] == 0 and runner.digest(data) == row["sha"],
        "damaged native record",
    )
    check(
        runner.digest(material(row["seed"], row["family"])) == row["inputs"],
        "changed episode inputs",
    )
    check(
        (data["cells"], data["contacts"], len(data["intake"])) == (880, 9696, 128),
        "changed experiment budget",
    )
    modes = data["arms"]
    check([x["name"] for x in modes] == list(ARMS), "wrong intervention matrix")
    initial = [(i, s) for i, s, _ in modes[0]["shifts"]]
    distributions = {}
    for arm in modes:
        key, shifts = arm["name"], arm["shifts"]
        check(
            [(i, s) for i, s, _ in shifts] == initial and len(shifts) == 9216,
            "changed contact inventory",
        )
        for i, start, end in shifts:
            check(i % 101 < 96 and 95 <= start <= 345, "unexpected receptive contact")
            check(
                (15 if key == "prescribed" else 95) <= end <= 565,
                "delay outside bounds",
            )
            if key == "frozen":
                check(start == end, "frozen delay changed")
        gaps = arm["pair_gaps"]
        check(len(gaps) == 4608, "lost physical address pairs")
        if key == "prescribed":
            check(set(gaps) == {160}, "misconfigured fixed variant")
        check(
            len(arm["windows"]) == (128 if key in LEARNED else 0),
            "development duration changed",
        )
        hist = Counter((i // 101, d) for i, _, d in shifts)
        distributions[key] = hist
        if key.endswith("_shuffled"):
            check(
                hist == distributions[key.removesuffix("_shuffled")],
                "delay histogram changed",
            )
        check(
            all(len(arm[p]) == 4 for p in ("references", "probes", "jittered")),
            "lost episode",
        )
        for entries in (arm["references"], arm["probes"], arm["jittered"]):
            for trace in entries:
                check(
                    trace == sorted(trace)
                    and all(0 <= t <= 30_000 and 0 <= v < 96 for t, v in trace),
                    "invalid observation",
                )
    check(len(data["receivers"]) == 4, "lost receiver probes")
    return data


def rows_for_record(row):
    result = validate(row)
    tags = {k: row[k] for k in ("seed", "family")}
    scores, weights = [], []
    for arm in result["arms"]:
        identity = {**tags, "arm": arm["name"]}
        for part, mode in itertools.product(
            ("probes", "jittered"), ("counts", "temporal")
        ):
            a = [code(x, mode) for x in arm["references"]]
            b = [code(x, mode) for x in arm[part]]
            scores.append({**identity, "probe": part, "mode": mode, **metrics(a, b)})
        gaps = arm["pair_gaps"]
        delta = [abs(base - dt) for _, base, dt in arm["shifts"]]
        weights.append(
            {
                **identity,
                "changed_contacts": sum(x > 0 for x in delta),
                "mean_change_us": mean(delta),
                "pair_median_us": median(gaps),
                "mean_pair_us": mean(gaps),
                "pairs_nonzero": sum(x > 0 for x in gaps),
                "changes": sum(arm["windows"]),
            }
        )
    return scores, weights


def summarize(data):
    meta = data["manifest"]
    for p, sha in meta["source"].items():
        check(checksum(LAB.parents[1] / p) == sha, f"source changed: {p}")
    stage = meta["stage"]
    records = data["records"]
    check(
        [(r["seed"], r["family"]) for r in records] == list(design(stage)),
        "missing paired records",
    )
    trials, delays = [], []
    cohorts = defaultdict(list)
    for r in records:
        rows, audit = rows_for_record(r)
        trials.extend(rows)
        delays.extend(audit)
        for q in rows:
            cohorts[q["arm"], q["probe"], q["mode"]].append(q)
    groups = []
    for (arm, part, mode), cases in sorted(cohorts.items()):
        groups.append(
            {
                "arm": arm,
                "probe": part,
                "mode": mode,
                "sessions": len(cases),
                **{
                    k: sum(q[k] for q in cases)
                    for k in ("n", "correct", "clear", "active")
                },
                **{k: mean(q[k] for q in cases) for k in ("codes", "mean_nonzero")},
            }
        )
    tables = {"groups": groups, "trials": trials, "delays": delays}
    if stage == "confirm":
        effects = []
        for rule, part, mode in itertools.product(
            ("aligned", "spread"), ("probes", "jittered"), ("counts", "temporal")
        ):
            a = cohorts[rule, part, mode]
            for ref in ("frozen", f"{rule}_shuffled", f"{rule}_permuted_exposure"):
                b = cohorts[ref, part, mode]
                values = {}
                for metric in ("correct", "clear", "active"):

                    def value(r, key=metric):
                        return r[key] / r["n"]

                    values[metric] = interval(crossed(a, value) - crossed(b, value))
                passed = (
                    values["correct"]["mean"] >= 0.1
                    and values["correct"]["low"] > 0
                    and values["active"]["low"] >= -0.05
                )
                for k, v in values.items():
                    effects.append(
                        {
                            "arm": rule,
                            "reference": ref,
                            "probe": part,
                            "mode": mode,
                            "metric": k,
                            **v,
                            "passed": passed if k == "correct" else None,
                        }
                    )
        tables["effects"] = effects
    return tables


def selection(groups):
    choices = {
        r["arm"]: r for r in groups if (r["probe"], r["mode"]) == ("probes", "temporal")
    }
    active = [
        x
        for x in ("aligned", "spread")
        if choices[x]["active"] >= 0.8 * choices[x]["n"]
    ]
    rule = max(active, key=lambda x: choices[x]["correct"]) if active else "aligned"
    return {
        "arm": rule,
        "activity_gate": bool(active),
        "correct": choices[rule]["correct"],
        "n": choices[rule]["n"],
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("stage", choices=DESIGN)
    p.add_argument("--ingest", type=Path)
    p.add_argument("--replay", type=Path)
    args = p.parse_args()
    dest = ROOT / args.stage
    choice_path = ROOT / "selection.json"
    path = dest / "observations.json.gz"
    if args.ingest:
        data = extract(args.stage, args.ingest)
        tables = summarize(data)
        dest.mkdir(parents=True, exist_ok=False)
        tmp = path.with_suffix(".part")
        tmp.write_bytes(
            gzip.compress(runner.encode(pack_archive(data)), compresslevel=8, mtime=0)
        )
        tmp.replace(path)
        for key, rows in tables.items():
            write(dest / f"{key}.csv", rows)
        if args.stage == "screen":
            check(not choice_path.exists(), "selection already fixed")
            runner.save(choice_path, selection(tables["groups"]))
    data = unpack_archive(runner.load(path))
    tables = summarize(data)
    choice = runner.load(choice_path)
    with TemporaryDirectory() as tmp:
        for key, rows in tables.items():
            f = Path(tmp) / f"{key}.csv"
            write(f, rows)
            check(f.read_bytes() == (dest / f.name).read_bytes(), "changed table")
    if args.stage == "screen":
        check(choice == selection(tables["groups"]), "pilot selection changed")
        print("Selection locked", choice)
    else:
        check(
            choice == data["manifest"]["selection"],
            "confirmation did not use pilot decision",
        )
        print(
            "Primary",
            [
                e
                for e in tables["effects"]
                if (e["arm"], e["probe"], e["mode"], e["metric"])
                == (choice["arm"], "probes", "temporal", "correct")
            ],
        )
    if args.replay:
        replay = extract(args.stage, args.replay)
        summarize(replay)
        signature = lambda x: [(r["inputs"], r["sha"]) for r in x["records"]]
        check(signature(data) == signature(replay), "native replay changed")
        print(len(data["records"]), "exact native replays")
    print(args.stage, len(data["records"]), "paired records")


if __name__ == "__main__":
    main()
