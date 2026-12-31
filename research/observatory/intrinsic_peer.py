"""Acute transfer of equal-age A/B weights in 38,853-window frozen sensory copies."""

import argparse
import json
import os
import subprocess
import tarfile
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory

from sensory_model.build import RESEARCH, REVISION

from . import intrinsic_information as pilot
from . import journal
from . import line_information as info
from . import rate_information as rate
from .line_history import read

OFFSET = 38853
TARGET = RESEARCH / "target/intrinsic-peer"
BINARY = TARGET / "release/examples/line_information"
RESULT = Path(__file__).with_name("intrinsic-peer.json.gz")


def build():
    TARGET.mkdir(parents=True, exist_ok=True)
    archive = subprocess.check_output(
        ["git", "-C", RESEARCH.parents[1] / "NERVA", "archive", REVISION, "Cargo.toml", "src"]
    )
    with TemporaryDirectory(dir=TARGET, prefix="framework-") as src:
        with tarfile.open(fileobj=BytesIO(archive)) as files:
            files.extractall(src, filter="data")
        for action in ("build", "test"):
            subprocess.run(
                [
                    "cargo",
                    "--config",
                    "paths=" + json.dumps([src]),
                    action,
                    "--locked",
                    "--release",
                    "--offline",
                    "--example",
                    "line_information",
                    "--target-dir",
                    TARGET,
                ],
                cwd=RESEARCH,
                env=os.environ | {"NERVA_OBSERVER_FRAMEWORK": REVISION},
                check=True,
            )


def measure(root, directory, *, visual_controls=False):
    target = TARGET / "profiles" if visual_controls else TARGET
    target.mkdir(exist_ok=True, parents=True)
    root, directory = root.resolve(), directory.resolve()
    with TemporaryDirectory() as tmp:
        panel, meta, background, images = rate.prepare(root, Path(tmp), BINARY)
        source, child = meta[2:]
        manifest = pilot.verify_models(directory, source, child, OFFSET)
        parent = directory.parent / "26853/summary.json"
        if manifest["parent_summary"] != journal.fingerprint(parent):
            raise ValueError("unmatched checkpoint ancestry")
        native = child["native"]
        plan = {
            "offset": OFFSET,
            "background": background,
            "images": images,
            "feedback": native["last_sent"],
            "blocked": native.get("last_blocked_motion"),
            "matched_peer": True,
            "visual_controls": visual_controls,
            "freeze_background": True,
        }

        def probe(recipient, donor):
            request = plan | {
                "checkpoint": str(directory / recipient / "model.nvm"),
                "donor": str(directory / donor / "model.nvm"),
            }
            raw = json.loads(
                subprocess.check_output([BINARY], input=journal.compact(request).encode())
            )
            rate.check_frozen(raw)
            journal.store(target / f"{recipient}.json.gz", raw)
            print("Measured", recipient, flush=True)
            return raw

        print("Verified archive and images", flush=True)
        with ThreadPoolExecutor(max_workers=2) as pool:
            observed = dict(zip("AB", pool.map(probe, "AB", "BA"), strict=True))
        if panel["binary"] != journal.fingerprint(BINARY) or manifest != pilot.verify_models(
            directory, source, child, OFFSET
        ):
            raise ValueError("source changed during measurement")
        panel.update(
            offset=OFFSET,
            source_summary=journal.fingerprint(directory / "summary.json"),
            models={arm: manifest["hashes"][arm] for arm in "AB"},
            transfer_after_background=True,
            repeated_originals=True,
        )
        journal.store(target / "panel.json", panel)
        return panel, observed


def summarize(panel, observed, directory):
    baseline = read(directory.parent / "information" / f"{OFFSET}.json")
    if (
        baseline["offset"] != OFFSET
        or baseline["summary_sha256"] != panel["source_summary"]
        or any(baseline["models"][a] != panel["models"][a] for a in "AB")
        or observed["A"]["layout"] != observed["B"]["layout"]
        or list(rate.sensory_counts(observed["A"])) != list(rate.sensory_counts(observed["B"]))
    ):
        raise ValueError("unmatched pilot baseline or sensory observations")
    result = {"panel": panel, "recipients": {}}
    for arm, raw in observed.items():
        rate.check_frozen(raw)
        summary = info.block(raw, panel, OFFSET, transfer=True)
        reference, _ = rate.core_readout(raw, panel, "active")
        rows = {}
        for mode, data in summary["arms"].items():
            if data["transfer_min"] != data["transfer_max"]:
                raise ValueError("contact inventory changed between images")
            probe = data["lag"][0]
            train, test = rate.core_readout(raw, panel, mode)
            votes = info.classify(train, test)
            fixed = info.classify(reference, test)
            if info.stats(votes) != probe["scores"]["core_pattern"]:
                raise ValueError("inconsistent calibration or scoring")
            if mode == "active":
                previous = baseline["arms"][arm]["brightness"]
                if any(probe[key] != previous[key] for key in ("scores", "spikes")):
                    raise ValueError("failed independent baseline replication")
            rows[mode] = {
                "contacts": data["transfer_min"],
                "spikes": probe["spikes"],
                "core_by_lag": [x["spikes"]["core"] for x in data["lag"]],
                "core_test": test.sum(axis=2).tolist(),
                "silent_motor": probe["silent"],
                "changed_motor": probe["changed_from_active"],
                "votes": votes,
                "fixed_votes": fixed,
                "gain": probe["paired_vs_active"],
                "readouts": {
                    key: probe["scores"][key]
                    for key in ("core_pattern", "core_count", "core_centered", "motor_pattern")
                },
            }
        result["recipients"][arm] = rows
    return result


def interaction(rows):
    """Difference of the two acute recurrent effects, in test core spikes."""
    spikes = {arm: x["spikes"]["core"] for arm, x in rows.items()}
    return spikes["both"] - spikes["visual"] - spikes["core"] + spikes["active"]


def verify(result):
    panel = result["panel"]
    if (
        panel["framework"] != REVISION
        or panel["offset"] != OFFSET
        or set(panel["models"]) != set("AB")
        or panel["models"]["A"] == panel["models"]["B"]
        or not panel["repeated_originals"]
        or not panel["transfer_after_background"]
        or len(panel["images"]) != 2 * rate.SIZE
        or sorted(i for group in panel["groups"] for i in group) != list(range(256))
    ):
        raise ValueError("unexpected panel")
    a, b = (result["recipients"][arm] for arm in "AB")
    for rows in (a, b):
        if set(rows) != set(info.ARMS) or rows["active"] != rows["off"]:
            raise ValueError("missing intervention or unequal frozen controls")
        c = {name: data["contacts"] for name, data in rows.items()}
        for name, left, right in (("both", "visual", "core"), ("core", "within", "between")):
            if c[name] != [p + q for p, q in zip(c[left], c[right], strict=True)]:
                raise ValueError("overlapping or incomplete transfer")
        if (
            c["visual"][:1] != [1024]
            or c["visual"][2:] != [0, 0]
            or c["core"][:2] != [0, 0]
            or c["core"][2] != 2044
            or c["active"] != [0] * 4
        ):
            raise ValueError("unexpected contact count")
        for mode, data in rows.items():
            if (
                (mode != "rotated" and data["contacts"] != b[mode]["contacts"])
                or data["spikes"]["visual"] != a["active"]["spikes"]["visual"]
                or data["spikes"]["core"] != sum(map(sum, data["core_test"]))
                or data["core_by_lag"][0] != data["spikes"]["core"]
                or len(data["core_test"]) != rate.SIZE
                or any(len(pair) != 2 or min(pair) < 0 for pair in data["core_test"])
                or len(data["core_by_lag"]) != info.LAGS
                or len(data["votes"]) != rate.SIZE
                or len(data["fixed_votes"]) != rate.SIZE
                or info.stats(data["votes"]) != data["readouts"]["core_pattern"]
                or info.paired_gain(rows["active"]["votes"], data["votes"]) != data["gain"]
            ):
                raise ValueError("unmatched contacts, activity or paired scores")


def show(result):
    verify(result)
    print("recipient weights contacts core motor pattern fixed centered count gain swap_tail")
    for arm, rows in result["recipients"].items():
        print(arm, "visual x core interaction", interaction(rows))
        for mode, data in rows.items():
            metrics = data["readouts"]
            print(
                arm,
                mode,
                data["contacts"],
                data["spikes"]["core"],
                data["spikes"]["motor"],
                metrics["core_pattern"]["correct"],
                info.stats(data["fixed_votes"])["correct"],
                metrics["core_centered"]["correct"],
                metrics["core_count"]["correct"],
                data["gain"]["delta"],
                data["gain"]["swap_tail"],
            )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", action="store_true")
    parser.add_argument("--collect", nargs=2, type=Path, metavar=("ROOT", "PILOT"))
    args = parser.parse_args()
    if args.build:
        build()
    if args.collect:
        root, folder = args.collect
        source = folder / str(OFFSET)
        result = summarize(*measure(root, source), source)
        verify(result)
        journal.store(RESULT, result)
    show(read(RESULT))
