"""Check the H275 sidecar and measure availability of a visual local reference."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import struct


REGION_WIDTH = 125_000
SAMPLE_OFFSETS = (*range(4), *range(8_000, 113_001, 15_000))
TARGETS = {region * REGION_WIDTH + offset for region in range(8) for offset in SAMPLE_OFFSETS}
TICKS_PER_WINDOW = 32


def f32(value):
    return struct.unpack("<f", struct.pack("<f", value))[0]


def check_row(row):
    pos = row["visual_drive"] + row["copy_drive"]
    neg = 0.0
    assert (row["visual"] > 0) == (row["visual_drive"] > 0), row
    assert len(row["sources"]) == len(row["recurrent"]) == 4, row
    for source, contribution in zip(row["sources"], row["recurrent"], strict=True):
        assert contribution == 0 or (source % 5 == 0) == (contribution < 0), row
        if contribution < 0:
            neg -= contribution
        else:
            pos += contribution
    assert f32(pos - neg) == f32(row["sum"]), row
    sample = row["electrical"]
    assert (sample is not None) == (pos != 0 or neg != 0), row
    if sample is None:
        assert not row["spike"], row
        return
    before = f32(sample["before"])
    potential = f32(before + f32(row["sum"]))
    fired = not sample["refractory"] and potential >= f32(sample["threshold"])
    assert row["spike"] == fired, row
    after = before if sample["refractory"] else (0.0 if fired else potential)
    assert f32(row["after"]) == after, row


def sign(value):
    return (value > 0) - (value < 0)


def tagged_counts(rows, lag):
    counts = Counter()
    for (tick, target), cue in rows.items():
        probe = rows.get((tick + lag, target))
        if probe is None or cue["electrical"] is None or cue["electrical"]["refractory"]:
            continue
        contributions = [value for value in cue["recurrent"] if value]
        counts["contact_cues"] += len(contributions)
        if not contributions:
            continue
        if probe["electrical"] is None or probe["electrical"]["refractory"]:
            counts["ineligible_probe"] += len(contributions)
        elif not probe["visual"]:
            counts["probe_without_visual"] += len(contributions)
            if probe["copy_drive"]:
                counts["no_visual_with_copy"] += len(contributions)
        else:
            counts["tagged_probe"] += len(contributions)
            prediction = f32(cue["sum"])
            raw_error = f32(probe["sum"]) - prediction
            visual_error = f32(probe["visual_drive"]) - prediction
            for value in contributions:
                raw_sign = sign(value * raw_error)
                tagged_sign = sign(value * visual_error)
                counts["sign_disagreement"] += raw_sign != tagged_sign
                counts["strict_reversal"] += raw_sign * tagged_sign < 0
                counts["untagged_positive_tagged_negative"] += raw_sign > 0 > tagged_sign
    assert counts["contact_cues"] == (
        counts["tagged_probe"] + counts["ineligible_probe"] + counts["probe_without_visual"]
    )
    return counts


def counts_for(rows):
    return Counter(
        rows=len(rows),
        integrations=sum(row["electrical"] is not None for row in rows.values()),
        visual_rows=sum(row["visual"] > 0 for row in rows.values()),
        copy_rows=sum(row["copy_drive"] > 0 for row in rows.values()),
        refractory_rows=sum(bool(row["electrical"] and row["electrical"]["refractory"]) for row in rows.values()),
        spikes=sum(row["spike"] for row in rows.values()),
    )


def summarize(output):
    replay = json.loads((output / "replay.json").read_bytes())
    assert replay["windows_per_arm"] == {"disabled": 51, "enabled": 51}
    results = {1: Counter(), 2: Counter()}
    totals = Counter()
    extra_totals = Counter()
    extra_results = {lag: Counter() for lag in results}
    extra_owners = None
    trials = []
    for trial in replay["arms"]["enabled"]:
        trace = (output / trial["audit"]).read_bytes()
        assert hashlib.sha256(trace).hexdigest() == trial["audit_sha256"]
        rows = {}
        for line in trace.splitlines():
            row = json.loads(line)
            check_row(row)
            key = row["tick"], row["target"]
            assert key not in rows
            rows[key] = row
        first = min(tick for tick, _ in rows)
        ticks = trial["windows"] * TICKS_PER_WINDOW
        observed_targets = {target for _, target in rows}
        assert TARGETS <= observed_targets
        assert set(rows) == {
            (tick, target)
            for tick in range(first, first + ticks)
            for target in observed_targets
        }
        added = {key: row for key, row in rows.items() if key[1] not in TARGETS}
        owners = {row["target"]: row["copy_owner"] for row in added.values()}
        assert all(row["copy_owner"] == owners[row["target"]] for row in added.values())
        assert not owners or (len(owners) == 29 and set(owners.values()) == set(range(1, 30)))
        if extra_owners is None:
            extra_owners = owners
        else:
            assert extra_owners == owners
        ordinary = {key: row for key, row in rows.items() if key[1] in TARGETS}
        counts = counts_for(ordinary)
        totals.update(counts)
        lags = {lag: tagged_counts(ordinary, lag) for lag in results}
        for lag, values in lags.items():
            results[lag].update(values)
        trials.append({"trial": trial["trial"], "lag_ticks": lags, **counts})
        if added:
            extra_counts = counts_for(added)
            extra_lags = {lag: tagged_counts(added, lag) for lag in results}
            extra_totals.update(extra_counts)
            for lag, values in extra_lags.items():
                extra_results[lag].update(values)
            trials[-1]["copy_targets"] = {"lag_ticks": extra_lags, **extra_counts}
    summary = {"sampled_targets": len(TARGETS), "lag_ticks": results, "trials": trials, **totals}
    if extra_owners:
        summary["copy_targets"] = {
            "sampled_targets": len(extra_owners),
            "lag_ticks": extra_results,
            **extra_totals,
        }
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="directory with the verified E-16 replay")
    args = parser.parse_args()
    summary = json.dumps(summarize(args.output), indent=2, sort_keys=True)
    (args.output / "summary.json").write_text(summary + "\n")
    print(summary)


if __name__ == "__main__":
    main()
