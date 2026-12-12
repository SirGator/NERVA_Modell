"""Reproduce the two-view controls in DELAY.md without accessing any guest."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
import gzip
from itertools import product
import json
import os
from pathlib import Path
import tempfile

from . import audit_task, delay_pixels, journal, probes


POINTS = (0, 60, 240, 720)
WINDOWS = (1, 4, 8)
SEEDS = (61, 62, 63)
ARMS = ("full", "static", "swapped", "nocopy")
PERSISTENCE = ("full", "double", "corrected")


def quartet(outputs):
    """Same ordering as CheckDelayedReadout.lean. Silence misses both goals."""
    a, d, a2, d2 = outputs
    if any(k not in ([], ["a"], ["d"]) for k in outputs):
        raise ValueError("unexpected physical output")
    keys = [k[0] if k else "-" for k in outputs]
    hits = sum(k == goal for k, goal in zip(keys, "adad", strict=True))
    swapped = sum(k == goal for k, goal in zip(keys, "dada", strict=True))
    changes = int(a != a2) + int(d != d2)
    collisions = int(a == d) + int(a2 == d2)
    if hits + max(changes, collisions) > 4 or hits + swapped + keys.count("-") != 4:
        raise ValueError("quartet inconsistent")
    return dict(order="".join(keys), hits=hits, swapped=swapped,
                changes=changes, collisions=collisions)


def readings(responses):
    if len(responses) != 4 or any(len(seq) != WINDOWS[-1] for seq in responses):
        raise ValueError("expected four complete eight-window traces")
    steps = [quartet([r["keys"] for r in rows]) for rows in zip(*responses, strict=True)]
    return dict(at={str(i): steps[i-1] for i in WINDOWS},
                actions=sum(4 - s["order"].count("-") for s in steps),
                different_traces=sum(any(x["keys"] != y["keys"] for x, y in zip(
                    responses[i], responses[i+1], strict=True)) for i in (0, 2)))


def panel(data):
    if data["intact"] != data["sham"]:
        raise ValueError("sham differs")
    blind = data["no_vision"]
    seqs = blind["responses"]
    if (not blind["ids"] or len(seqs) != 4 or len(seqs[0]) != WINDOWS[-1]
            or any(t != seqs[0] for t in seqs)):
        raise ValueError("missing or failed sensory blockade")
    return readings(data["intact"]["responses"])


def feedback(keys, arm):
    if arm not in ARMS + PERSISTENCE or keys not in ([], ["a"], ["d"]):
        raise ValueError("invalid action or arm")
    if arm == "swapped":
        return [{"a": "d", "d": "a"}[k] for k in keys]
    return [] if arm == "nocopy" else keys


def analyze(tag, dest, plan, rows, reference):
    record = probes.trial(dest, tag, plan, rows, reference=reference)
    raw = dest / (tag + ".json.gz")
    with gzip.open(raw) as stream:
        checks = json.load(stream)
    results = {}
    prev = 0
    trajectory = []
    for data, n, action in zip(checks, POINTS, plan["pending"], strict=True):
        trajectory.extend(data["prefix"])
        p = data["panel"]
        if (len(data["prefix"]) != n-prev or data["pending"] != action or
                any(data[arm]["initial_time"] != n*50_000+1 for arm in ("panel", "with_copy"))):
            raise ValueError("misaligned checkpoint")
        if not action and p != data["with_copy"]:
            raise ValueError("empty action changed a control")
        results[str(n)] = dict(pending=action, with_copy=panel(data["with_copy"]),
                               no_pending=panel(p))
        prev = n
    return dict(checkpoints=results, reference=reference, sha256=journal.fingerprint(raw),
                settings=record["settings"], rate_correction=plan.get("rate_correction", False),
                blocks=[activity(trajectory[i:i+180]) for i in range(0, 720, 180)])


def activity(sequence):
    if len(sequence) != 180:
        raise ValueError("incomplete activity block")
    keys = Counter(k for row in sequence for k in row["keys"])
    return dict(a=keys["a"], d=keys["d"], active=sum(keys.values()),
                silent=sum(row["motor"] == [0, 0] for row in sequence),
                tied_max=sum(row["motor"] == [5, 5] for row in sequence))


def sustained(baseline, arm):
    return (arm["active"] >= 90 and arm["active"] > baseline["active"]
            and min(arm["a"], arm["d"]) >= 10)


def stimuli(branches, temp):
    # Opaque file names in the replay. Only the scorer knows the document order.
    paths = []
    for i, folder in enumerate(branches):
        path = temp / f"{i}.ppm"
        journal.restore_frame(folder, next(journal.entries(folder))["image"], path)
        paths.append(str(path))
    return paths


def run(branches, dest, jobs, persistence=False):
    os.umask(0o077)
    pixels = delay_pixels.audit(branches)
    source = Path(journal.validated(branches[0])["parent"])
    meta = journal.validated(source)
    rows = list(journal.entries(source))
    all_folders = [source, *branches]
    stats = [audit_task.audit(f) for f in all_folders]
    if any(s["twin_matches"] != s["windows"] for s in stats):
        raise ValueError("incomplete observer control")
    actual = [list(journal.entries(p)) for p in branches]
    live = {str(i): quartet([r[i-1]["sent"] for r in actual]) for i in (8, 16, 24)}
    practiced = Counter(k for row in rows for k in row["executed"])
    report = dict(complete=False, binary=journal.fingerprint(probes.BINARY),
                  journal=meta["journal_sha256"], pixels=pixels, practiced=practiced,
                  live=live, twin_checks=[s["twin_matches"] for s in stats], runs={})
    dest.mkdir()
    journal.store(dest/"report.json", report)
    with tempfile.TemporaryDirectory() as work:
        root = Path(work)
        tests = stimuli(branches, root)
        frames = []
        for r in rows:
            path = root / (r["image"] + ".ppm")
            if not path.exists():
                journal.restore_frame(source, r["image"], path)
            frames.append(str(path))

        def one(seed, arm):
            tag = f"{seed}-{arm}"
            settings = dict(meta["config"], seed=seed, plastic=arm != "static", verify=False)
            if arm == "double":
                settings["motor_scale"] *= 2
            history = [dict(frame=f, feedback=feedback(row["executed"], arm))
                       for row, f in zip(rows, frames, strict=True)]
            copies = [feedback(rows[n-1]["sent"] if n else [], arm) for n in POINTS]
            plan = dict(settings=settings, history=history, checkpoints=POINTS, pending=copies,
                        stimuli=tests, horizon=WINDOWS[-1], regions=False)
            if arm == "corrected":
                plan["rate_correction"] = True
            return tag, analyze(tag, dest, plan, rows, seed == 61 and arm == "full")

        with ThreadPoolExecutor(max_workers=jobs) as pool:
            arms = ARMS + PERSISTENCE[1:] if persistence else ARMS
            pending = [pool.submit(one, s, a) for s, a in product(SEEDS, arms)]
            for future in as_completed(pending):
                tag, r = future.result()
                report["runs"][tag] = r
                journal.store(dest/"report.json", report)
                print(tag, [p["with_copy"]["at"]["8"]["order"]
                            for p in r["checkpoints"].values()], flush=True)

    def hits(seed, arm, n):
        point = report["runs"][f"{seed}-{arm}"]["checkpoints"][str(n)]
        return point["with_copy"]["at"]["8"]["hits"]

    if journal.fingerprint(probes.BINARY) != report["binary"]:
        raise ValueError("binary changed during analysis")
    if persistence:
        def late(seed, arm):
            return report["runs"][f"{seed}-{arm}"]["blocks"][-1]
        result = {arm: all(sustained(late(s, "full"), late(s, arm)) for s in SEEDS)
                  for arm in PERSISTENCE[1:]}
        report["sustained"] = result
        print("sustained activity", result)

    tests = [all(pair["all_glyph_only"] for pair in pixels["pairs"]),
             live["8"]["hits"] == 4, all(practiced[k] for k in "ad")]
    for seed in SEEDS:
        controls = [hits(seed, a, 720) for a in ARMS if a != "full"]
        tests.append(hits(seed, "full", 720) == 4 > max(hits(seed, "full", 0), *controls))
    report.update(complete=True, positive_signal=all(tests))
    journal.store(dest/"report.json", report)
    print("live", live, "positive signal", report["positive_signal"])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("branches", type=Path, nargs=4)
    p.add_argument("destination", type=Path)
    p.add_argument("--binary", type=Path, default=probes.BINARY)
    p.add_argument("--jobs", type=int, default=4)
    p.add_argument("--persistence", action="store_true", help="compare gain and local pair correction")
    args = p.parse_args()
    probes.BINARY = args.binary.resolve(strict=True)
    run(args.branches, args.destination, args.jobs, args.persistence)
