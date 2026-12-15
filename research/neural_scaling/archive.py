"""Portable per-trial tables. Full native logs and images stay in the local archive."""

import argparse
from collections import Counter
from pathlib import Path

from .compare import analyze
from .metrics import ONSET, WINDOW, codes, compare, csv_write, read
from .replay import SERIES
from .runner import digest, load, save


def inspect_trials(record):
    n = record["config"]["n"]
    port = record["config"]["port"]
    result = record["result"]
    early, visual, windows = {}, {}, {}
    for (stage, i, _), event in zip(record["tags"], result["events"], strict=True):
        if not (stage.endswith(("Image", "Motor")) or stage in ("pair", "partner")):
            continue
        spikes = event["spikes"]
        if stage.endswith("Image"):
            visual[stage[:-5], i] = {j for t, j in spikes if t == ONSET and 32 <= j < 32 + port}
        if stage.endswith("Motor"):
            early[stage[:-5], i] = {j for t, j in spikes if 1100 <= t <= 2100 and 32 <= j < 32 + port}
        if stage in ("finalMotor", "pair", "partner"):
            windows[stage, i] = codes(
                [(t, j) for t, j in spikes if n // 2 <= j < n and ONSET <= t < ONSET + WINDOW]
            )["bin4"]
    memory = []
    for phase in ("pre", "early", "rest", "final"):
        targets = [visual[phase, j] for j in range(4)]
        for i in range(4):
            q = early[phase, i]
            hit, choice, gap = compare(q, targets, i)
            memory.append(
                {
                    "phase": phase,
                    "item": i,
                    "fired": len(q),
                    "target": len(targets[i]),
                    "choice": choice,
                    "hit": hit,
                    "gap": round(gap, 8),
                    "motor_code": digest(sorted(q)),
                    "sensory_code": digest(sorted(targets[i])),
                }
            )
    contexts = []
    if ("pair", 0) in windows:
        for i in (0, 2):
            targets = [windows["partner", j] for j in (i, i + 1)]

            def flips(stage, reverse, i=i, targets=targets):
                return int(
                    bool(targets[0] and targets[1])
                    and all(compare(windows[stage, i + j], targets, j ^ reverse)[0] for j in range(2))
                )

            contexts.append(
                {
                    "pair": i // 2,
                    "separable": int(all(targets) and targets[0] != targets[1]),
                    "normal": flips("pair", 0),
                    "reverse": flips("pair", 1),
                    "motor": flips("finalMotor", 0),
                    "motor_reverse": flips("finalMotor", 1),
                }
            )
    return memory, contexts


def gated(items):
    for (group, seed, source, pair), r in items.items():
        swap = items["swap", seed, source, pair]
        blank = items["alone", seed, source, pair]
        alone = bool(blank["normal"] or blank["reverse"])
        passed = (
            r["normal"] and not r["motor"] and swap["reverse"] and not swap["motor_reverse"] and not alone
        )
        yield dict(
            group=group,
            seed=seed,
            family=source,
            **r,
            swapped=swap["reverse"],
            unpaired=int(alone),
            strict=int(passed) if group == "base" else None,
        )


def publish(root, dest):
    dest.mkdir(exist_ok=True, parents=True)
    stats = analyze(root, dest)
    all_scores, memory, regions, attention, confusions = [], [], [], {}, Counter()
    for stage in SERIES[2:]:
        regions.extend(dict(series=stage, **r) for r in load(root / stage / "regional.json.gz"))
        for r in read(root / stage / "scores.csv"):
            all_scores.append(dict(series=stage, **r))
            rec = load(root / stage / (r["id"] + ".json.gz"))
            if rec["output_sha"] != r["output_sha"]:
                raise ValueError("metadata and trial disagree")
            steps, context = inspect_trials(rec)
            memory.extend(dict(series=stage, id=r["id"], **s) for s in steps)
            if stage == "debian":
                for c in context:
                    attention[r["group"], r["seed"], r["family"], c["pair"]] = c

    def records():
        for series in SERIES[2:]:
            for r in read(root / series / "trials.csv.gz"):
                if r["stage"] == "post" and int(r["view"]) >= 2:
                    confusions[series, r["group"], r["key"], r["choice"]] += 1
                # These complete SHA256 values remain in local trial logs.
                for field in ("stimulus", "currents", "early", "spikes", "code"):
                    r.pop(field)
                yield dict(series=series, **r)

    csv_write(dest / "trials.csv.gz", records())
    csv_write(dest / "scores.csv.gz", all_scores)
    csv_write(dest / "memory.csv.gz", memory)
    csv_write(dest / "attention.csv", gated(attention))
    csv_write(
        dest / "confusion.csv",
        (
            {"series": s, "group": g, "label": i, "choice": j, "count": k}
            for (s, g, i, j), k in sorted(confusions.items())
        ),
    )
    save(dest / "regional.json.gz", regions)
    print("screen and follow-up", len(all_scores), "eligible", stats["eligible"])


def audit(folder, dest):
    """Add diagnostics from the matched replay without replacing original costs."""
    logs, stats = [], {}
    for name in SERIES:
        directory = folder / name
        verification = load(directory / "verified.json")
        manifest = load(directory / "manifest.json")
        stats[name] = dict(verification, manifest=manifest)
        for spec in manifest["specs"]:
            record = load(directory / (spec["id"] + ".json.gz"))
            if "audit" not in record:
                raise ValueError("missing complete state fingerprints")
            logs.append(
                {
                    "series": name,
                    "id": spec["id"],
                    "config": record["config"],
                    "audit": record["audit"],
                    "cost": record["cost"],
                    "sha": record["output_sha"],
                }
            )
    save(dest / "audit.json.gz", logs)
    save(dest / "replay.json.gz", stats)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--audit", action="store_true")
    args = parser.parse_args()
    if args.audit:
        audit(args.folder, args.destination)
    else:
        publish(args.folder, args.destination)
