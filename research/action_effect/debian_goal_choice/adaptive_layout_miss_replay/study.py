"""Compare miss-triggered exploration using archived physical VM outcomes."""

import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

from baby0.state import fingerprint
from baby0.vm import require
from neural_scaling import runner

from ..adaptive_layout_indexed_replay import study as baseline
from .recovery import MissRecovery

RESULTS = Path(__file__).with_name("results")


def replay(binary):
    refs = baseline.first.study.room.reference()
    motor_hash = fingerprint(binary)
    prior_path = baseline.RESULTS / "observations.json.gz"
    prior = runner.load(prior_path)
    require(motor_hash == prior["motor_binary"], "wrong native executable")
    runs = [run for run in prior["runs"] if run["arm"] in ("control", "global")]
    with TemporaryDirectory() as work:
        for name, verifier in baseline.SOURCES.items():
            path = verifier.RESULTS / "observations.json.gz"
            require(fingerprint(path) == prior["archives"][name], "physical archive differs")
            archive = runner.load(path)
            verifier.audit(archive)
            for data in archive["sessions"]:
                schedule = baseline.input_schedule(name, data)
                for scene, letter, swapped, _ in schedule:
                    mapped = baseline.first.study.mapped
                    visible = [refs[scene, letter, mapped(key, swapped)]["pixels"] > 0
                               for key in ("a", "b", "wait")]
                    require(sum(visible[:2]) == 1 and not visible[2], "fair A/B reference differs")
                for arm in ("control", "global"):
                    reference, = (run for run in runs if
                                  (run["source"], run["seed"], run["arm"]) == (name, data["seed"], arm))
                    require(
                        baseline.run(binary, Path(work), data, refs, name, arm) == reference,
                        "native baseline replay differs",
                    )
                runs.append(baseline.run(
                    binary, Path(work), data, refs, name, "miss", global_recovery=MissRecovery()
                ))
    return dict(baseline=fingerprint(prior_path), motor_binary=motor_hash, runs=runs)


def summarize(bundle):
    phases = baseline.summarize(bundle)
    groups = []
    for source in baseline.SOURCES:
        for arm in ("control", "global", "miss"):
            rows = [row for row in phases if row["source"] == source and row["arm"] == arm]
            late_slots = sum(row["slots"] - row["slots"] // 2 for row in rows)
            groups.append(dict(
                source=source,
                arm=arm,
                late_native_visible=sum(row["late_native_visible"] for row in rows),
                late_slots=late_slots,
                fair_ab_expected=late_slots / 2,
                visible=sum(row["visible"] for row in rows),
                slots=sum(row["slots"] for row in rows),
                wait=sum(row["wait"] for row in rows),
                interventions=sum(len(row["interventions"]) for row in rows),
            ))
    return dict(phases=phases, groups=groups)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", type=Path, required=True)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    bundle = replay(args.binary.resolve(strict=True))
    summary = summarize(bundle)
    if args.write:
        RESULTS.mkdir(exist_ok=True)
        runner.save(RESULTS / "observations.json.gz", bundle)
        runner.save(RESULTS / "summary.json", summary)
    else:
        require(bundle == runner.load(RESULTS / "observations.json.gz"), "replayed records differ")
        require(summary == runner.load(RESULTS / "summary.json"), "summary differs")
    for row in summary["groups"]:
        print(row)


if __name__ == "__main__":
    main()
