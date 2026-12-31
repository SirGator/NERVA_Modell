"""Compare sealed NERVA desktop continuations. Never connect to a guest."""

import argparse
from collections import Counter, defaultdict
from pathlib import Path

from . import journal, live, partitions
from .line_history import WIDTH, behavior, continuation, read, state

N = 10037
OFFSET = 62853
EVENT_WINDOWS = 200
OUTPUT = Path(__file__).with_name("intrinsic-guests.json.gz")


def check(ok, label):
    if not ok:
        raise ValueError(label)


def original(branch, parent, carried, observer):
    before = journal.validated(parent)
    journal.native_input(parent, before, observer=observer)
    saved = journal.validated(carried)
    journal.native_input(carried, saved, observer=observer)
    proof = saved["recovery"]
    raw = read(branch / "meta.json")
    check(
        proof["model_only"]
        and not saved["snapshot"]
        and not raw.get("completed")
        and not raw.get("new_environment")
        and Path(proof["branch"]) == branch
        and proof["branch_metadata"] == journal.fingerprint(branch / "meta.json")
        and proof["actions"] == journal.fingerprint(branch / "actions.jsonl")
        and proof["prefix"]
        == saved["journal_sha256"]
        == journal.fingerprint(branch / "journal.jsonl")
        and proof["verified_raw_windows"] == saved["observations"] == N
        and proof["independent_replays"] == 2
        and proof["prefix"] == "505189ad650b6ed045704b31adb96c87d73bf27d9dcf28611224b12ea7415d1a"
        and proof["actions"] == "5e94daf085bebdd5637922a58f540f26875ea30dd644f5a04b72d0d67d18efd7"
        and saved["native"]["sha256"]
        == "056f391fb90f8dd72e1b93d756155d5bfd38173b5e1556d4a6259232f186eb5c"
        and proof["original_schedule"] == {k: raw[k] for k in ("steps", "apps", "rest_phases")}
        and raw["parent"] == saved["parent"] == str(parent)
        and raw["parent_hash"] == saved["parent_hash"] == journal.fingerprint(parent / "meta.json")
        and before["native"]["offset"] == OFFSET
        and saved["native"]["offset"] == OFFSET + N
        and all(raw[k] == saved[k] == before[k] for k in ("binary", "config", "iso", "mode"))
        and read(branch / "header.json.gz") == read(carried / "header.json.gz"),
        "inconsistent model-only recovery",
    )
    return before, saved, raw


def seal(folder):
    path = folder.with_name(folder.name + "-summary.json")
    check(path.is_file(), f"missing publication: {path}")
    return read(path)


def rows(folder, meta, parent, publication=None):
    header = read(folder / "header.json.gz")
    partitions.check_header(meta["config"], header)
    pending = journal.native_feedback(parent, header)
    blocked = parent["native"].get("last_blocked_motion")
    offset = parent["native"]["offset"]
    check(header["window_us"] == WIDTH and meta["rest_phases"] == [2], "clock or rest")
    returns = {e["index"] for e in meta["guest_returns"]}
    contacts = header["initial"]["synapses"]
    results, phases = [], []
    for row in journal.entries(folder):
        i = row["i"]
        phase = i // meta["steps"]
        contacts += row["formed"] - row["removed"]
        check(
            row["start"] == (offset + i) * WIDTH + 1
            and row["end"] == (offset + i + 1) * WIDTH
            and row["executed"] == pending
            and row.get("blocked_feedback") == blocked
            and row["identical"] is True
            and row["phase"] == phase
            and row["app"] == meta["apps"][phase]
            and row["spikes"] == sum(g[0] for g in row["regions"])
            and row["synapses"] == contacts,
            "inconsistent neural history",
        )
        candidate = live.physical_channels(meta["mode"], header["keys"], row)
        pending = [] if phase == 2 else candidate
        blocked = row.get("blocked_motion")
        check(
            row["sent"] == pending and (blocked is None or blocked in pending),
            "unexpected delivery",
        )
        row.update(pattern=frozenset(candidate), boundary=i % meta["steps"] == 0 or i in returns)
        if phase == len(phases):
            phases.append(Counter())
        phases[phase].update(
            windows=1,
            sent=int(bool(pending)),
            blocked=int(blocked is not None),
            **{k: row[k] for k in ("spikes", "formed", "removed")},
        )
        if i < N:
            results.append(row)
    check(len(results) == N, "short comparison")
    if publication is not None:
        check(
            publication["snapshot"] == meta["snapshot"]
            and publication["offset"] == meta["native"]["offset"]
            and publication["phases"] == [dict(p) for p in phases],
            "mismatched publication",
        )
    else:
        check(sum(p["windows"] for p in phases) == N, "unexpected unsealed tail")
    return header, results


def difference(left, right, key):
    unequal = [i for i, (a, b) in enumerate(zip(left, right, strict=True)) if key(a) != key(b)]
    return {"first": unequal[0] if unequal else None, "different": len(unequal)}


def compare(left, right):
    fields = (
        "image",
        "movement",
        "increase",
        "decrease",
        "homeostasis",
        "motor",
        "sent",
        "blocked_motion",
        "copies",
        "formed",
        "removed",
        "synapses",
    )
    deltas = {key: difference(left, right, lambda r, key=key: r.get(key)) for key in fields}
    deltas["core_total"] = difference(left, right, lambda r: sum(g[0] for g in r["regions"][1:9]))
    deltas["regions"] = [
        {
            label: difference(left, right, lambda r, group=group, k=k: r["regions"][group][k])
            for k, label in enumerate(("spikes", "active", "first_us", "homeostasis", "bins"))
        }
        for group in range(11)
    ]
    return deltas


def raster(folder, row, groups):
    raw = read(folder / "windows" / f"{row['i']}.json.gz")
    check(raw["omitted"] == 0 and len(raw["events"]) == row["spikes"], "incomplete event list")
    result = Counter()
    region = defaultdict(list)
    for t, cell in raw["events"]:
        check(row["start"] <= t <= row["end"], "event outside window")
        region[groups[cell]].append((t, cell))
        result[t - row["start"] + 1, cell] += 1
    for g, (count, active, first, _, bins) in enumerate(row["regions"]):
        events = region[g]
        hist = Counter((t - row["start"]) // 5000 for t, _ in events)
        check(
            count == len(events)
            and active == len({c for _, c in events})
            and first == min((t for t, _ in events), default=None)
            and bins == [hist[i] for i in range(10)],
            "events disagree with regional summary",
        )
    return result


def events(branch, paired, carried, header, left, right):
    groups = {c: g for c, g, *_ in header["cells"]}
    parts = {c: i for i, part in enumerate(header["hemispheres"]["parts"]) for c in part}
    check(header["bin_us"] == 5000, "unexpected bin width")
    first = {}
    for i in range(EVENT_WINDOWS):
        name = f"windows/{i}.json.gz"
        check(
            journal.fingerprint(branch / name) == journal.fingerprint(carried / name),
            "changed original events",
        )
        a, b = raster(branch, left[i], groups), raster(paired, right[i], groups)
        for t, c in sorted((a - b) + (b - a)):
            tags = [f"R{groups[c]}"]
            if c in parts:
                tags.append(f"H{parts[c]}")
            for tag in tags:
                if tag not in first:
                    times = [sorted(dt for dt, cell in x.elements() if cell == c) for x in (a, b)]
                    first[tag] = {"i": i, "cell": c, "us": t, "times": times}
    return first


def aggregate(data):
    by_phase = defaultdict(list)
    for row in data:
        by_phase[row["phase"]].append(row)
    return {
        "state": state(data),
        "behavior": behavior(data),
        "regional_spikes": [sum(r["regions"][i][0] for r in data) for i in range(11)],
        "phases": [
            {"phase": i, "state": state(group), "behavior": behavior(group)}
            for i, group in sorted(by_phase.items())
        ],
    }


def measure(root):
    root = root.resolve()
    observer = root / "free01/bin/observe"
    parent = root / "free01/guarded/segment-0006"
    branch = root / "free01/guarded/segment-0007"
    paired = root / "free01-paired/guarded/segment-0001"
    carried = root / "free01-recovery/carried"
    fresh = root / "free01-recovery/guarded/segment-0001"
    publications = [seal(p) for p in (paired, fresh)]
    before, saved, raw = original(branch, parent, carried, observer)
    snapshot = continuation(paired, parent, before, observer, False)
    transfer = continuation(fresh, carried, saved, observer, True)
    check(
        all(raw[k] == snapshot[k] == transfer[k] for k in ("steps", "apps", "rest_phases"))
        and snapshot["observations"] == transfer["observations"] == 12000,
        "different phase schedules",
    )
    header, left = rows(branch, raw, before)
    same, right = rows(paired, snapshot, before, publications[0])
    other, later = rows(fresh, transfer, saved, publications[1])
    check(header == same and header["groups"] == other["groups"], "different initial conditions")
    check(left[-1]["synapses"] == other["initial"]["synapses"], "broken contact continuity")
    return {
        "windows": N,
        "window_us": WIDTH,
        "event_windows": EVENT_WINDOWS,
        "original_offset": OFFSET,
        "recovery_offset": OFFSET + N,
        "framework": header["framework_revision"],
        "journal_sha256": [m["journal_sha256"] for m in (saved, snapshot, transfer)],
        "original": aggregate(left),
        "paired": aggregate(right),
        "recovery": aggregate(later),
        "differences": compare(left, right),
        "first_events": events(branch, paired, carried, header, left, right),
    }


def verify(data):
    check(
        data["windows"] == N
        and data["window_us"] == WIDTH
        and data["recovery_offset"] == data["original_offset"] + N,
        "wrong comparison length",
    )
    for arm in ("original", "paired", "recovery"):
        record = data[arm]
        stats = record["state"]
        phases = record["phases"]
        check(
            record["behavior"]["windows"] == sum(p["behavior"]["windows"] for p in phases) == N
            and stats["synapses_last"]
            == stats["synapses_first"] + stats["formed"] - stats["removed"]
            and record["behavior"]["delivered"] == sum(p["behavior"]["delivered"] for p in phases)
            and phases[2]["behavior"]["delivered"] == 0
            and stats["core_spikes_per_window"]
            == round(sum(record["regional_spikes"][1:9]) / N, 6),
            "inconsistent summary",
        )
    for row in data["first_events"].values():
        a, b = map(Counter, row["times"])
        check(
            row["i"] < data["event_windows"] and row["us"] == min((a - b) + (b - a)),
            "inconsistent first timing difference",
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--collect", type=Path, help="directory containing the three sealed archives"
    )
    args = parser.parse_args()
    if not args.collect and not OUTPUT.is_file():
        parser.error("no published data yet, run --collect ../../.nerva-runs after both seals")
    data = measure(args.collect) if args.collect else read(OUTPUT)
    verify(data)
    if args.collect:
        journal.store(OUTPUT, data)
    print(
        {k: data[k]["state"]["core_spikes_per_window"] for k in ("original", "paired", "recovery")}
    )
    print({k: v["first"] for k, v in data["differences"].items() if k != "regions"})
