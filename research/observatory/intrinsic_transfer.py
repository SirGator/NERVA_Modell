"""Cross-time decoding on unseen images from the next segment or a separate guest."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from . import journal
from . import line_information as info
from . import rate_information as rate
from .intrinsic_evidence import ARCHIVE, check, fingerprint, read
from .intrinsic_information import BIN, SIZE, verify_models
from .intrinsic_line import ARMS, HOUR, sealed_input

RESULTS = Path(__file__).with_name("intrinsic-transfer.json.gz")
GUEST_RESULTS = RESULTS.with_name("intrinsic-transfer-60.json.gz")
GUEST_JOURNAL = "9c5f56d958a4793bf31a93d2f8992b81faaa91b198363ad91dd1c6ec38f79f1d"
OFFSETS = (14853, 38853)
MIN_CONTRAST = 4


def prepare(root, tmp, binary, guest=None):
    panel, meta, history, images = rate.prepare(root, tmp, binary)
    prior = [root / p for p in ("start", "round1", "long/segment-0001", "carried")]
    prior.extend(root / "guarded" / f"segment-{i:04d}" for i in range(1, 5))
    seen = {r["image"] for folder in prior for r in journal.entries(folder)}
    calibration = root / "guarded/segment-0002"
    keys = {r["i"]: r["image"] for r in journal.entries(calibration)}
    for i, _ in panel["images"][:SIZE]:
        seen.add(rate.swapped_hash(rate.rate_audit.frame(calibration, keys[i])))
    if guest:
        last, folder = (p.resolve() for p in guest)
        parent = prior[-1]
        for number in range(5, 8):
            parent, child = sealed_input(root, number, parent, meta[-1], last)
            seen.update(r["image"] for r in journal.entries(parent))
            meta.append(child)
            panel["journals"].append(child["journal_sha256"])
        target = journal.validated(folder)
        check(
            target["journal_sha256"] == GUEST_JOURNAL
            and target["new_environment"]
            and target["native"]["offset"] == 84890
            and target["steps"] == 2000
            and target["rest_phases"] == [2],
            "expected the first sealed recovery segment",
        )
        panel["test_segment"] = "recovery-1"
        panel["test_journal"] = target["journal_sha256"]
    else:
        folder, child = sealed_input(root, 5, prior[-1], meta[-1])
        panel["test_segment"] = 5
        panel["journals"].append(child["journal_sha256"])
    choices = rate.holdout(folder, journal.entries(folder), seen, minimum_contrast=MIN_CONTRAST)
    check(
        len(choices) == SIZE and sum(d > 0 for _, d, _ in choices) == SIZE // 2, "unbalanced test"
    )
    panel["minimum_test_contrast"] = MIN_CONTRAST
    panel["images"] = panel["images"][:SIZE]
    images = images[:SIZE]
    for i, d, key in choices:
        path = tmp / f"unseen-{i}.ppm"
        journal.restore_frame(folder, key, path)
        images.append(str(path))
        panel["images"].append([i, round(d, 5)])
    return panel, meta, history, images


def coordinates(raw, panel, layer):
    ordered = []
    for pair, (_, delta) in zip(raw["pairs"], panel["images"], strict=True):
        sides = pair["responses"][:: 1 if delta > 0 else -1]
        ordered.append([r["active"]["windows"][0][layer] for r in sides])
    x = np.asarray(ordered, dtype=np.int64)
    check(x.shape == (2 * SIZE, 2, 256) and x.min() >= 0, "wrong cell inventory")
    return x[:SIZE], x[SIZE:]


def decode(first, later):
    early, x = first
    late, y = later
    return {
        "early": info.classify(early, x),
        "late": info.classify(late, y),
        "fixed": info.classify(early, y),
    }


def collect(root, pilot, guest=None):
    root, pilot = root.resolve(), pilot.resolve()
    binary = BIN / "line_information"
    with TemporaryDirectory() as work:
        panel, meta, history, images = prepare(root, Path(work), binary, guest)
        sources = []
        offsets = (OFFSETS[0], HOUR if guest else OFFSETS[1])
        for offset, (parent, child) in zip(offsets, (meta[:2], meta[-2:]), strict=True):
            folder = pilot / str(offset)
            manifest = verify_models(folder, parent, child, offset)
            sources.append((folder, child, manifest))

        def one(arm):
            rows = []
            for folder, child, manifest in sources:
                native = child["native"] | {"sha256": manifest["hashes"][arm]}
                raw = rate.frozen_probe(
                    folder / arm, child | {"native": native}, images, history, binary
                )
                rows.append(
                    (
                        fingerprint(list(rate.sensory_counts(raw))),
                        coordinates(raw, panel, "core"),
                        coordinates(raw, panel, "visual"),
                    )
                )
            return {
                "input": [r[0] for r in rows],
                "core": decode(rows[0][1], rows[1][1]),
                "visual": decode(rows[0][2], rows[1][2]),
            }

        with ThreadPoolExecutor(max_workers=3) as pool:
            result = dict(zip(ARMS, pool.map(one, ARMS), strict=True))
        check(panel["binary"] == journal.fingerprint(binary), "probe changed")
        for (folder, child, manifest), parent, offset in zip(
            sources, (meta[0], meta[-2]), offsets, strict=True
        ):
            check(verify_models(folder, parent, child, offset) == manifest, "source changed")
        return {"panel": panel, "models": [s[2]["hashes"] for s in sources], "arms": result}


def phase_counts(test, votes):
    """Keep both orientations and each contiguous 2,000-frame phase together."""
    counts = {}
    for (index, _), (left, right) in zip(test, votes, strict=True):
        phase = index // 2000
        correct, total = counts.get(phase, (0, 0))
        counts[phase] = (correct + left + 1 - right, total + 2)
    return counts


def summarize(data, late):
    early = read(ARCHIVE)["pilot"]
    panel = data["panel"]
    hourly = late["offset"] == HOUR
    if hourly:
        from . import intrinsic_duration as duration

        stages = read(duration.RESULTS)
        duration.verify(stages)
        check(
            len(stages) == 5
            and stages[-1]["summary"] == late
            and panel["journals"][4:] == [s["recording"]["journal"] for s in stages[2:]]
            and panel["test_journal"] == GUEST_JOURNAL
            and GUEST_JOURNAL not in panel["journals"],
            "unmatched test guest or replay history",
        )
    check(
        panel["images"][:SIZE] == early["panel"]["images"][:SIZE]
        and panel["journals"][:4] == early["panel"]["journals"]
        and len(panel["journals"]) == (7 if hourly else 5)
        and panel["test_segment"] == ("recovery-1" if hourly else 5)
        and panel["binary"] == early["panel"]["binary"]
        and panel["calibration_segment"] == 2
        and panel["novel_rgb_orientations"] == 2 * SIZE
        and late["offset"] in (OFFSETS[1], HOUR)
        and panel["minimum_test_contrast"] == MIN_CONTRAST
        and data["models"] == [early["summary"]["hashes"], late["hashes"]]
        and set(data["arms"]) == set(ARMS),
        "changed model or calibration",
    )
    test = panel["images"][SIZE:]
    check(
        len(test) == SIZE
        and sum(d > 0 for _, d in test) == SIZE // 2
        and len({(i // 100, d > 0) for i, d in test}) == SIZE
        and all(
            i % 10 == 0 and i // 2000 in (0, 1, 3, 4, 5) and abs(d) >= MIN_CONTRAST for i, d in test
        ),
        "invalid test images",
    )
    if hourly:
        print("arm | correct at 10, 60 fixed, 60 refit | refit by guest phase (correct, total)")
    else:
        print("arm | correct at 10, 30, 30 fixed | swap tails (10 vs fixed, fixed vs 30)")
    for arm, row in data["arms"].items():
        check(
            len(row["input"]) == 2
            and all(len(key) == 64 for key in row["input"])
            and row["input"] == data["arms"]["C"]["input"]
            and row["visual"] == data["arms"]["C"]["visual"],
            "unequal sensor activity",
        )
        for kind in ("core", "visual"):
            votes = row[kind]
            check(
                set(votes) == {"early", "late", "fixed"}
                and all(
                    len(v) == SIZE and all(len(pair) == 2 and set(pair) <= {0, 1} for pair in v)
                    for v in votes.values()
                ),
                "invalid paired predictions",
            )
            if kind == "core" or arm == "C":
                if hourly:
                    print(
                        arm if kind == "core" else "visual",
                        *(info.stats(votes[k])["correct"] for k in ("early", "fixed", "late")),
                        phase_counts(test, votes["late"]),
                    )
                    continue
                print(
                    arm if kind == "core" else "visual",
                    *[info.stats(votes[k])["correct"] for k in ("early", "late", "fixed")],
                    *[
                        round(info.paired_gain(votes[a], votes[b])["swap_tail"], 4)
                        for a, b in (("early", "fixed"), ("fixed", "late"))
                    ],
                )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--collect", nargs=2, type=Path, metavar=("ROOT", "PILOT"))
    parser.add_argument("--hour", action="store_true", help="use the separate recovery guest")
    parser.add_argument("--guest", nargs=2, type=Path, metavar=("PAIRED", "RECOVERY"))
    args = parser.parse_args()
    if bool(args.guest) != bool(args.hour and args.collect):
        parser.error("--guest is required only with --hour --collect")
    output = GUEST_RESULTS if args.hour else RESULTS
    if args.collect:
        result = collect(*args.collect, guest=args.guest)
        offset = HOUR if args.hour else OFFSETS[1]
        final = read(args.collect[1] / str(offset) / "summary.json")
    else:
        from .intrinsic_duration import RESULTS as DURATION

        result = read(output)
        final = read(DURATION)[4 if args.hour else 1]["summary"]
    summarize(result, final)
    if args.collect:
        if output.exists():
            check(read(output) == result, "repeated measurement changed")
        else:
            journal.store(output, result)
