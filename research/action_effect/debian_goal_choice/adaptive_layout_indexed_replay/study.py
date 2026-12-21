"""Compare global and input-indexed recovery on registered physical outcomes."""

import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

from baby0.state import fingerprint
from baby0.vm import require
from neural_scaling import runner

from ..adaptive_layout_live import verify as first
from ..adaptive_layout_recovery_contexts import verify as varied
from ..adaptive_layout_recovery_live import verify as fixed
from ..adaptive_layout_replay.recovery import Recovery
from .indexed import IndexedRecovery

RESULTS = Path(__file__).with_name("results")
SOURCES = {"original": first, "fixed": fixed, "varied": varied}
ARMS = ("control", "global", "indexed")


def input_schedule(source, data):
    if source == "varied":
        return [(entry["scene"], entry["letter"], swapped, entry["tonic"])
                for entry, (_, _, swapped) in zip(data["contexts"],
                                                 varied.study.schedule(data["seed"]), strict=True)]
    return [("pattern", data["letter"], swapped, data["tonic"])
            for swapped in first.study.PHASES]


def run(binary, folder, data, refs, source, arm, global_recovery=None):
    live = first.study
    seed = data["seed"]
    mapping = live.groups(seed)
    slots = varied.study.SLOTS if source == "varied" else live.SLOTS
    control_arm = "local" if source == "original" else "control"
    recorded_arm = {"control": control_arm, "global": "recovery"}.get(arm)
    reference = {(row["phase"], row["index"]): row for row in data["records"]
                 if row["arm"] == recorded_arm}
    if arm == "global":
        global_recovery = Recovery()
    indexed = IndexedRecovery() if arm == "indexed" else None
    rows = []
    with live.host_process(binary, folder, f"{seed}-{arm}") as host:
        require(live.ask(host, "init", seed=seed, mode="local", motor_groups=mapping)
                == data["inventory"][control_arm], "initial inventory differs")
        for phase, (scene, letter, swapped, tonic) in enumerate(input_schedule(source, data), 1):
            for index in range(1, slots + 1):
                proposal = live.ask(host, "propose", tonic=tonic)
                require(proposal["opportunity"] == (phase - 1) * slots + index, "wrong clock")
                live.audit_proposal(proposal, mapping)
                recovery = indexed.for_tonic(tonic) if indexed is not None else global_recovery
                action = proposal["action"]
                if recovery is not None:
                    action = recovery.choose(action)
                outcome = refs[scene, letter, live.mapped(action, swapped)]
                receipt = live.ask(host, "feedback", motor=action, pulses=outcome["feedback"])
                require(receipt["opportunity"] == proposal["opportunity"] and receipt["motor"] == action,
                        "native feedback receipt differs")
                if recovery is not None:
                    recovery.observe(action, bool(receipt["observations"]))
                if reference:
                    observed = reference[phase, index]
                    require((proposal, receipt, action) == (
                        observed["proposal"], observed["feedback"], observed["outcome"]["action"]
                    ), "archived trajectory differs")
                rows.append(dict(phase=phase, index=index, action=action, visible=outcome["pixels"] > 0,
                                 proposal=proposal, feedback=receipt))
    return dict(seed=seed, source=source, arm=arm, slots=slots, rows=rows)


def replay(binary):
    refs = first.study.room.reference()
    binary_hash = fingerprint(binary)
    archive_hashes = {}
    runs = []
    with TemporaryDirectory() as work:
        for name, verifier in SOURCES.items():
            path = verifier.RESULTS / "observations.json.gz"
            archive = runner.load(path)
            verifier.audit(archive)
            require(binary_hash == archive["provenance"]["motor_binary"], "wrong native executable")
            archive_hashes[name] = fingerprint(path)
            for data in archive["sessions"]:
                paired = [run(binary, Path(work), data, refs, name, arm) for arm in ARMS]
                if name != "varied":
                    require(paired[1]["rows"] == paired[2]["rows"], "single-context decisions differ")
                runs.extend(paired)
    return dict(archives=archive_hashes, motor_binary=binary_hash, runs=runs)


def summarize(bundle):
    summary = []
    for run in bundle["runs"]:
        slots = run["slots"]
        for phase in range(1, len(run["rows"]) // slots + 1):
            rows = run["rows"][(phase - 1) * slots:phase * slots]
            native = [row for row in rows if row["action"] == row["proposal"]["action"]]
            summary.append(dict(
                seed=run["seed"], source=run["source"], arm=run["arm"], phase=phase, slots=slots,
                visible=sum(row["visible"] for row in rows),
                native_visible=sum(row["visible"] for row in native),
                late_native_visible=sum(row["visible"] for row in native if row["index"] > slots // 2),
                wait=sum(row["action"] == "wait" for row in rows),
                interventions=[row["index"] for row in rows if row["action"] != row["proposal"]["action"]],
            ))
    return summary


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
    for row in summary:
        if row["source"] == "varied":
            print(row)


if __name__ == "__main__":
    main()
