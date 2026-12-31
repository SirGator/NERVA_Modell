"""Two late restarts on recorded inputs. Does a zero-weight contact carry a signal again?"""

import argparse
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

from . import intrinsic_information as info
from . import intrinsic_line as replay
from . import journal, line_information
from . import rate_information as rate
from .intrinsic_duration import RESULTS as DURATION
from .intrinsic_evidence import ARCHIVE, DELTA, check
from .line_history import read

ARMS = ("intact", "A", "B", "C", "E", "Esym", "Ecount", "EsymCount")
RESULT = Path(__file__).with_name("intrinsic-revival.json.gz")
STAGES = (4, 5)


def source(root, number):
    previous = root / "guarded" / f"segment-{number:04d}"
    parent = journal.validated(previous)
    model = journal.native_input(previous, parent, observer=root / "bin/observe")
    folder, child = replay.sealed_input(root, number + 1, previous, parent)
    if parent["native"]["offset"] != replay.START + (number - 1) * replay.STEPS:
        raise ValueError("unexpected age")
    return model, parent, folder, child


def train(root, dest):
    for number in STAGES:
        model, parent, folder, child = source(root, number)
        target = dest / str(number)
        if target.exists():
            raise ValueError("use a new training directory")
        with TemporaryDirectory(dir=dest) as tmp:
            stage = Path(tmp)
            replay.execute(
                model,
                folder,
                parent,
                child,
                stage,
                replay.BINARY.resolve(),
                None,
                replay.BLOCK,
                False,
                ARMS,
                audit_zero=True,
            )
            if journal.fingerprint(model) != parent["native"]["sha256"]:
                raise ValueError("source changed")
            stage.rename(target)


def check_run(directory, parent, child):
    s = read(directory / "summary.json")
    if (
        s["from"] != parent["native"]["offset"]
        or s["source"] != parent["native"]["sha256"]
        or s["journal"] != child["journal_sha256"]
        or s["recorded_framework"] != child["framework_revision"]
        or s["hashes"] != replay.hashes(directory, "model.nvm", ARMS)
        or s["branches"] != replay.hashes(directory, "branch.bin", ARMS)
        or s["binary"] != journal.fingerprint(replay.BINARY)
    ):
        raise ValueError("changed trajectory")
    return s


def measure(root, dest):
    data = {"trials": []}
    with TemporaryDirectory() as tmp:
        panel, meta, background, images = rate.prepare(
            root, Path(tmp), info.BIN / "line_information"
        )
        panel.update(
            seed=meta[1]["config"]["seed"],
            order_binary=journal.fingerprint(info.BIN / "intrinsic_order"),
        )
        data["panel"] = panel
        for number in STAGES:
            directory = dest / str(number)
            _, parent, folder, child = source(root, number)
            s = check_run(directory, parent, child)
            # Window numbers in the child start at zero but the checkpoint
            # carries the absolute clock from the parent.
            feedback = info.pending(folder, child, replay.BLOCK) | {"offset": s["offset"]}

            def probe(arm, feedback=feedback, s=s, directory=directory, child=child):
                native = feedback | {"sha256": s["hashes"][arm]}
                result, predictions, signature, groups = info.observe(
                    directory / arm, child | {"native": native}, images, background, panel
                )
                if groups != panel["groups"]:
                    raise ValueError("hemisphere assignment changed")
                return result, predictions, signature

            with ThreadPoolExecutor(max_workers=2) as pool:
                observations = dict(zip(ARMS, pool.map(probe, ARMS), strict=True))
            if s != check_run(directory, parent, child) or (
                journal.fingerprint(info.BIN / "intrinsic_order") != panel["order_binary"]
                or journal.fingerprint(info.BIN / "line_information") != panel["binary"]
            ):
                raise ValueError("changed reader or checkpoint")
            data["trials"].append(
                {
                    "summary": s,
                    "readouts": info.aggregate(observations),
                    "predictions": {k: x[1] for k, x in observations.items()},
                }
            )
    return data


def summarize(rows, reference, *, within_window=False):
    events = [(i, n, old) for i, n, _, old, _, _ in rows]
    check(
        events == reference and events and len({i for i, _, _ in events}) == len(rows),
        "different contacts, arrivals or inherited amplitudes",
    )
    for _, n, nonzero, old, peak, last in rows:
        check(
            0 <= old <= nonzero <= n
            and 0 <= last <= peak <= 2
            and (within_window or nonzero == old or peak > 0),
            "impossible zero cohort",
        )
    return {
        "contacts": len(rows),
        "arrived": sum(r[1] > 0 for r in rows),
        "inherited": sum(r[3] > 0 for r in rows),
        "positive_at_window_end": sum(r[4] > 0 for r in rows),
        # Pair STDP may raise and erase a weight within the same 50 ms.
        "transmit_without_positive_endpoint": sum(r[2] > r[3] and r[4] == 0 for r in rows),
        "transmitting": sum(r[2] > r[3] for r in rows),
        "final_positive": sum(r[5] > 0 for r in rows),
        "final_at_least_0_01": sum(r[5] >= 0.01 for r in rows),
        "sum": sum(r[5] for r in rows),
    }


def verify(data):
    panel = data["panel"]
    reference = read(ARCHIVE)["pilot"]["panel"]
    # Rebuilds can change executable hashes even when the panel is identical.
    keys = set(reference) - {"freeze_background", "writer", "train_pairs", "test_pairs"}
    check(
        set(panel) == keys
        and all(panel[k] == reference[k] for k in keys - {"binary", "order_binary"}),
        "panel changed",
    )
    originals = {s["summary"]["offset"]: s["summary"] for s in read(DURATION)}
    for number, trial in zip(STAGES, data["trials"], strict=True):
        summary, probe = trial["summary"], trial["readouts"]
        base = summary["initial"]["intact"]
        start = replay.START + (number - 1) * replay.STEPS
        if start in originals:
            prior = originals[start]
            check(
                summary["source"] == prior["expected"]
                and base == prior["blocks"][-1]["arms"]["intact"]["structure"],
                "different source checkpoint",
            )
        if start + replay.STEPS in originals:
            branch = originals[start + replay.STEPS]
            check(
                summary["journal"] == branch["journal"] and summary["source"] == branch["source"],
                "different inputs",
            )
        (block,) = summary["blocks"]
        arms = block["arms"]
        check(
            summary["framework"] == replay.FRAMEWORK
            and summary["recorded_framework"] == panel["framework"]
            and summary["from"] == start
            and summary["offset"] == block["offset"] == start + replay.BLOCK
            and summary["wall_seconds"] > 0
            and block["phase"] == 0
            and summary["seed"] is None
            and all(
                set(x) == set(ARMS)
                for x in (
                    summary["initial"],
                    summary["hashes"],
                    summary["branches"],
                    arms,
                    probe["arms"],
                    trial["predictions"],
                )
            ),
            "wrong age or interventions",
        )
        replay.verify_block(arms, summary["initial"])
        events = [(i, n, old) for i, n, _, old, _, _ in arms["C"]["structure"]["zero_cohort"]]
        check(
            arms["C"]["structure"]["zero_cohort"]
            and all(r[4] == 0 for r in arms["C"]["structure"]["zero_cohort"]),
            "null control changed",
        )
        print("start", start, "real replay s", round(summary["wall_seconds"], 2))
        for arm, row in arms.items():
            state = row["structure"]
            metrics = summarize(
                state["zero_cohort"], events, within_window=arm in ("intact", "A", "B")
            )
            early = summary["initial"][arm]
            release = 0 if arm == "intact" else 1024
            check(
                early == (base | {"release": release})
                and state["release"] == release
                and row["pulses"] == arms["intact"]["pulses"]
                and (arm == "intact" or state["contacts"] == early["contacts"]),
                "unmatched initial states or stimuli",
            )
            if arm in replay.CENTERED:
                delta = state["weights"][0] - early["weights"][0]
                check(
                    abs(delta - sum(row[k] for k in DELTA)) < 1e-8
                    and abs(row["visual_roundoff"]) < 0.001,
                    "unexplained weight change",
                )
            outcome = probe["arms"][arm]
            votes = trial["predictions"][arm]
            bright = outcome["brightness"]["scores"]["core_pattern"]
            seq = outcome["sequence"][0]["core"]
            check(
                outcome["source_policy"]
                == {
                    "pair": arm in ("intact", "A", "B"),
                    "development": arm == "intact",
                    "rate_us": 2000000 if arm == "B" else None,
                    "visual_release": release,
                }
                and len(votes["brightness"]) == len(votes["sequence"]) == info.SIZE
                and line_information.stats(votes["brightness"]) == bright
                and all(len(p) == 2 and all(v in (0, 1, 2) for v in p) for p in votes["sequence"])
                and sum(p[0] for p in votes["sequence"]) == seq["repetitions_correct"]
                and 2 * info.SIZE - sum(p[1] for p in votes["sequence"]) == seq["changes_correct"]
                and seq["correct"] == seq["changes_correct"] + seq["repetitions_correct"],
                "inconsistent functional scores or policy",
            )
            print(
                arm,
                metrics,
                "core",
                row["core"],
                "bright",
                bright["correct"],
                "repeat",
                seq["correct"],
            )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--collect", nargs=2, type=Path, metavar=("ROOT", "DEST"))
    args = parser.parse_args()
    if args.collect:
        root, dest = (p.resolve() for p in args.collect)
        if dest.is_relative_to(root):
            parser.error("keep new outputs outside the original line")
        dest.mkdir(mode=0o700, parents=True, exist_ok=False)
        train(root, dest)
        data = measure(root, dest)
        verify(data)
        journal.store(RESULT, data)
    else:
        verify(read(RESULT))


if __name__ == "__main__":
    os.umask(0o077)
    main()
