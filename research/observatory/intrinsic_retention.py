"""Re-read the brighter side in the first 50 ms on the original segment-4 panel."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from . import intrinsic_duration as duration
from . import journal
from . import line_information as info
from . import rate_information as rate
from .intrinsic_evidence import ARCHIVE, check, fingerprint, read
from .intrinsic_information import ARMS, BIN, SIZE, single_summary, verify_models
from .intrinsic_line import HOUR, STEPS, final_path, sealed_input
from .intrinsic_transfer import coordinates, decode

EARLY, LATE = 14853, 38853
RESULTS = Path(__file__).with_name("intrinsic-retention.json.gz")
BINARY = BIN / "line_information"


def collect(root, pilot, later=LATE, last_segment=None):
    """Only frozen observations. Nothing is written to recording or checkpoint directories."""
    root, pilot = root.resolve(), pilot.resolve()
    check(later in (LATE, HOUR), "wrong later age")
    last_segment = final_path(last_segment, later, pilot)
    panel = read(pilot / "information/panel.json")
    with TemporaryDirectory() as work:
        samples, meta, history, images = rate.prepare(root, Path(work), BINARY)
        check(
            panel["freeze_background"] and all(panel[k] == v for k, v in samples.items()),
            "changed calibration, test panel or executable",
        )
        if later == HOUR:
            folder = root / "guarded/segment-0004"
            for i in range(5, 8):
                folder, child = sealed_input(root, i, folder, meta[-1], last_segment)
                meta.append(child)
        sources = []
        for offset, (parent, child) in zip((EARLY, later), (meta[:2], meta[-2:]), strict=True):
            folder = pilot / str(offset)
            manifest = verify_models(folder, parent, child, offset)
            ref = read(pilot / "information" / f"{offset}.json")
            check(
                ref["offset"] == offset
                and ref["models"] == manifest["hashes"]
                and ref["summary_sha256"] == fingerprint(manifest)
                and ref["panel_sha256"] == fingerprint(panel)
                and (
                    offset == EARLY
                    or (
                        ref.get("repeat_panel") is True
                        and manifest["parent_summary"]
                        == journal.fingerprint(pilot / str(offset - STEPS) / "summary.json")
                    )
                ),
                "changed archived measurements",
            )
            sources.append((folder, parent, child, manifest, ref))
        print("Verified both checkpoints and the original panel", flush=True)

        def one(arm):
            layers = {"core": [], "visual": []}
            inputs = []
            for folder, _, child, _, ref in sources:
                native = child["native"] | {"sha256": ref["models"][arm]}
                raw = rate.frozen_probe(
                    folder / arm, child | {"native": native}, images, history, BINARY
                )
                result, _ = single_summary(raw, panel, ref["offset"])
                check(
                    result == ref["arms"][arm]["brightness"], "original first-window scores differ"
                )
                inputs.append(fingerprint(list(rate.sensory_counts(raw))))
                for layer, values in layers.items():
                    values.append(coordinates(raw, panel, layer))
            print(arm, "both first-window scores reproduced", flush=True)
            return {"input": inputs, **{k: decode(*v) for k, v in layers.items()}}

        with ThreadPoolExecutor(max_workers=2) as pool:
            arms = dict(zip(ARMS, pool.map(one, ARMS), strict=True))
        check(panel["binary"] == journal.fingerprint(BINARY), "binary changed")
        for folder, parent, child, manifest, ref in sources:
            check(
                verify_models(folder, parent, child, ref["offset"]) == manifest,
                "checkpoint changed",
            )
        check(
            all(
                row["input"] == arms["C"]["input"] and row["visual"] == arms["C"]["visual"]
                for row in arms.values()
            ),
            "different sensory responses across arms",
        )
        return {
            "offsets": [EARLY, later],
            "panel_sha256": fingerprint(panel),
            "probe_sha256": [fingerprint(s[-1]) for s in sources],
            "input": arms["C"]["input"],
            "votes": {"visual": arms["C"]["visual"], **{a: r["core"] for a, r in arms.items()}},
        }


def changes(early, later):
    """Match both orientations separately, keeping their signs together for the swap test."""
    x, y = np.asarray(early), np.asarray(later)
    if x.shape != y.shape or x.ndim != 2 or x.shape[1] != 2 or not len(x):
        raise ValueError("unmatched orientation pairs")
    if not (np.isin(x, (0, 1)).all() and np.isin(y, (0, 1)).all()):
        raise ValueError("nonbinary prediction")
    old, new = x == [1, 0], y == [1, 0]
    return {
        "correct": int(new.sum()),
        "kept": int((old & new).sum()),
        "lost": int((old & ~new).sum()),
        "added": int((~old & new).sum()),
        "neither": int((~old & ~new).sum()),
        "pairs_kept": int((old.all(axis=1) & new.all(axis=1)).sum()),
        "change": info.paired_gain(early, later),
    }


def compare(votes, control):
    early = votes["early"]
    result = {"early": info.stats(early)}
    for key in ("fixed", "late"):
        row = changes(early, votes[key])
        row["scores"] = info.stats(votes[key])
        # Each image contributes one signed change in accuracy relative to C.
        shifts = [(np.array(x[key]) - x["early"]).tolist() for x in (control, votes)]
        row["vs_C"] = info.paired_gain(*shifts)
        result[key] = row
    result["refit"] = changes(votes["fixed"], votes["late"])
    # Correct early, wrong with early readout at later age, correct after refitting.
    old, fixed, refit = (np.array(votes[k]) == [1, 0] for k in ("early", "fixed", "late"))
    result["recovered"] = int((old & ~fixed & refit).sum())
    return result


def pooled(votes, arms=ARMS):
    """Apply one common sign per scene to all copies of the shared history."""
    early, fixed, late = (
        np.sum([votes[arm][key] for arm in arms], axis=0).tolist()
        for key in ("early", "fixed", "late")
    )
    return {
        "fixed": info.paired_gain(early, fixed),
        "late": info.paired_gain(early, late),
    }


def summarize(data, later=LATE, records=duration.RESULTS):
    """Audit the shared stimulus panel and exact legacy scores using compact archives."""
    follow = read(records)
    duration.verify(follow)
    check(later in (LATE, HOUR) and (later == LATE or len(follow) == 5), "missing age")
    checkpoints = [read(ARCHIVE)["pilot"], follow[1 if later == LATE else 4]]
    panel = checkpoints[0]["panel"]
    votes = data["votes"]
    check(
        data["offsets"] == [EARLY, later]
        and panel["test_segment"] == 4
        and panel["calibration_segment"] == 2
        and data["panel_sha256"] == fingerprint(panel)
        and data["probe_sha256"] == [fingerprint(s["probe"]) for s in checkpoints]
        and len(data["input"]) == 2
        and all(len(k) == 64 for k in data["input"])
        and set(votes) == {*ARMS, "visual"},
        "unmatched observations",
    )
    for arm, row in votes.items():
        check(
            set(row) == {"early", "fixed", "late"}
            and all(
                len(x) == SIZE and all(len(pair) == 2 and set(pair) <= {0, 1} for pair in x)
                for x in row.values()
            ),
            "invalid vote inventory",
        )
        key, layer = ("C", "visual_pattern") if arm == "visual" else (arm, "core_pattern")
        for stage, name in zip(checkpoints, ("early", "late"), strict=True):
            original = stage["probe"]["arms"][key]["brightness"]["scores"][layer]
            check(info.stats(row[name]) == original, "different original readout")
    for stage, name in zip(checkpoints, ("early", "late"), strict=True):
        for contrast, gains in stage["probe"]["gains"].items():
            arm, control = contrast.split("_vs_")
            check(
                info.paired_gain(votes[control][name], votes[arm][name]) == gains["brightness"],
                "different paired image order",
            )
    return {arm: compare(v, votes["C"]) for arm, v in votes.items()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--collect", nargs=2, type=Path, metavar=("ROOT", "PILOT"))
    parser.add_argument("--last-segment", type=Path, help="published continuation of segment 6")
    parser.add_argument("--offset", type=int, choices=(LATE, HOUR), default=LATE)
    parser.add_argument("--duration", type=Path, default=duration.RESULTS)
    args = parser.parse_args()
    output = RESULTS if args.offset == LATE else RESULTS.with_name("intrinsic-retention-60.json.gz")
    if args.collect:
        data = collect(*args.collect, args.offset, args.last_segment)
    else:
        if args.last_segment:
            parser.error("--last-segment requires --collect")
        data = read(output)
    rows = summarize(data, args.offset, args.duration)
    if args.collect:
        if output.exists():
            check(read(output) == data, "repeated measurement changed")
        else:
            journal.store(output, data)
    print(
        "arm | 10 min | fixed then refit (correct, lost, added, p, delta vs C, p vs C)"
        " | recovered | refit p"
    )
    for arm, row in rows.items():
        cells = []
        for key in ("fixed", "late"):
            x = row[key]
            cells.append(
                f"{x['correct']} {x['lost']} {x['added']} {x['change']['swap_tail']:.4f} "
                f"{x['vs_C']['delta']:+d} {x['vs_C']['swap_tail']:.4f}"
            )
        print(
            arm,
            row["early"]["correct"],
            *cells,
            row["recovered"],
            row["refit"]["change"]["swap_tail"],
            sep=" | ",
        )
    print("All arms, shared image swap", pooled(data["votes"]))


if __name__ == "__main__":
    main()
