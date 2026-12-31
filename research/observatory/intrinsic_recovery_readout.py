"""Evaluate vision after a temporary blackout and during matched pruning controls."""

import argparse
import json
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

from . import intrinsic_transfer as transfer
from . import journal
from . import line_information as info
from . import rate_information as rate
from .intrinsic_contribution import BINARY as CONTRIBUTION_BINARY
from .intrinsic_evidence import check, fingerprint, read
from .intrinsic_line import FRAMEWORK, HOUR

BINARY = CONTRIBUTION_BINARY.with_name("line_information")
RESULT = Path(__file__).with_name("intrinsic-recovery-readout.json.gz")
STATES = ("intact", "G", "H")
TREATMENTS = ("unaltered", "interrupted", "unpruned")
BLOCKS = {"block_regular": "unaltered", "block_dark": "unpruned"}
OFFSETS = (HOUR + 200, HOUR + 300)


def collect(root, probes, last, recovery):
    root, probes = root.resolve(), probes.resolve()
    guest = (last.resolve(), recovery.resolve())
    saved = read(transfer.GUEST_RESULTS)
    binary = journal.fingerprint(BINARY)
    with TemporaryDirectory() as work:
        panel, _, history, images = transfer.prepare(root, Path(work), BINARY, guest=guest)
        check(panel == saved["panel"] | {"binary": binary}, "changed test panel")
        stimulus = list(journal.entries(guest[0]))
        sources = {
            (offset, state, treatment): probes / state / treatment / str(offset) / "model.nvm"
            for offset in OFFSETS
            for state in STATES
            for treatment in TREATMENTS
        }
        sources.update(
            {
                (OFFSETS[0], "G", treatment): sources[OFFSETS[0], "G", upstream]
                for treatment, upstream in BLOCKS.items()
            }
        )
        hashes = {k: journal.fingerprint(v) for k, v in sources.items()}

        def one(case):
            offset, state, treatment = case
            row = stimulus[offset - HOUR - 1]
            request = {
                "checkpoint": str(sources[case]),
                "camera_source": str(sources[offset, state, "unaltered"]),
                "offset": offset,
                "feedback": row["sent"],
                "blocked": row.get("blocked_motion"),
                "background": history,
                "images": images,
                "freeze_background": True,
            }
            if treatment in BLOCKS:
                request["mute_recurrent_excitation"] = True
            raw = json.loads(
                subprocess.check_output([BINARY], input=journal.compact(request).encode())
            )
            check(raw["framework"] == FRAMEWORK, "wrong observer build")
            rate.check_frozen(raw)
            receptors = [
                r["active"]["windows"][0]["visual"]
                for pair in raw["pairs"]
                for r in pair["responses"]
            ]
            train, test = rate.core_readout(raw, panel, "active")
            print(*case, "complete", flush=True)
            return (
                train,
                test,
                int(test.sum()),
                raw["visual_signature"],
                receptors,
                raw["blocked_recurrent"],
            )

        with ThreadPoolExecutor(max_workers=4) as pool:
            responses = dict(zip(sources, pool.map(one, sources), strict=True))
        check(
            journal.fingerprint(BINARY) == binary
            and hashes == {k: journal.fingerprint(v) for k, v in sources.items()},
            "checkpoint or diagnostic build changed",
        )

    records = {}
    for case, (train, test, spikes, external, receptors, blocked) in responses.items():
        offset, state, _ = case
        anchor_train, _, _, anchor_external, anchor_receptors, _ = responses[
            offset, state, "unaltered"
        ]
        check(
            external == anchor_external,
            f"{case}: different external pulses after camera transfer",
        )
        records["/".join(map(str, case))] = {
            "checkpoint": hashes[case],
            "input": external,
            "receptors": fingerprint(receptors),
            "receptor_differences": sum(
                a != b for a, b in zip(receptors, anchor_receptors, strict=True)
            ),
            "refit": info.classify(train, test),
            "fixed": info.classify(anchor_train, test),
            "spikes": spikes,
            "blocked_recurrent": blocked,
        }
    return {
        "panel": panel,
        "framework": FRAMEWORK,
        "source_models": saved["models"][1],
        "records": records,
        "feedback_sha256": {
            str(o): fingerprint(
                [stimulus[o - HOUR - 1]["sent"], stimulus[o - HOUR - 1].get("blocked_motion")]
            )
            for o in OFFSETS
        },
    }


def verify(data):
    saved = read(transfer.GUEST_RESULTS)
    panel = data["panel"]
    records = data["records"]
    check(
        data["framework"] == FRAMEWORK
        and data["source_models"] == saved["models"][1]
        and panel == saved["panel"] | {"binary": panel["binary"]}
        and len(panel["binary"]) == 64
        and set(records)
        == {
            *{f"{o}/{s}/{t}" for o in OFFSETS for s in STATES for t in TREATMENTS},
            *(f"{OFFSETS[0]}/G/{t}" for t in BLOCKS),
        }
        and set(data["feedback_sha256"]) == {str(o) for o in OFFSETS}
        and all(len(key) == 64 for key in data["feedback_sha256"].values()),
        "changed sources or test coverage",
    )
    for name, row in records.items():
        age, state, treatment = name.split("/")
        control = records[f"{age}/{state}/unaltered"]
        if treatment in BLOCKS:
            source = records[f"{age}/{state}/{BLOCKS[treatment]}"]
            check(
                row["checkpoint"] == source["checkpoint"]
                and row["receptors"] == source["receptors"]
                and row["blocked_recurrent"] == 1641,
                "acute block altered the source or used the wrong contacts",
            )
        else:
            check(row["blocked_recurrent"] == 0, "unexpected acute block")
        check(
            row["spikes"] >= 0
            and len(row["checkpoint"]) == 64
            and row["input"] == control["input"]
            and len(row["receptors"]) == 64
            and 0 <= row["receptor_differences"] <= 4 * transfer.SIZE
            and (row["receptors"] == control["receptors"]) == (row["receptor_differences"] == 0)
            and all(
                len(row[k]) == transfer.SIZE and info.stats(row[k])["correct"] <= 48
                for k in ("refit", "fixed")
            )
            and (treatment != "unaltered" or row["refit"] == row["fixed"]),
            "unmatched test or invalid decisions",
        )


def report(data):
    print(
        "offset, state, treatment, fixed/48, refit/48, core impulses, different receptor patterns/96"
    )
    for name, row in data["records"].items():
        print(
            name,
            *(info.stats(row[k])["correct"] for k in ("fixed", "refit")),
            row["spikes"],
            row["receptor_differences"],
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--collect", nargs=4, type=Path, metavar=("ROOT", "PROBES", "PAIRED", "RECOVERY")
    )
    parser.add_argument("--archive", type=Path, default=RESULT)
    args = parser.parse_args()
    data = collect(*args.collect) if args.collect else read(args.archive)
    verify(data)
    if args.collect:
        if args.archive.exists() and read(args.archive) != data:
            raise ValueError("the repeated trial differs")
        if not args.archive.exists():
            journal.store(args.archive, data)
    report(data)
