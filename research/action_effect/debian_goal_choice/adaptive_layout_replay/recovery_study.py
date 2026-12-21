"""Evaluate bounded exploration against the archived autonomous trajectories."""

import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

from baby0.state import fingerprint
from baby0.vm import require
from neural_scaling import runner

from .recovery import Recovery
from .study import RESULTS, SOURCE, live, verify


def session(binary, folder, data, refs, assisted):
    seed, letter, tonic = (data[key] for key in ("seed", "letter", "tonic"))
    mapping = live.groups(seed)
    trace = {(row["phase"], row["index"]): row for row in data["records"] if row["arm"] == "local"}
    controller = Recovery()
    rows = []
    with live.host_process(binary, folder, f"{seed}-{assisted}") as host:
        inventory = live.ask(host, "init", seed=seed, mode="local", motor_groups=mapping)
        require(inventory == data["inventory"]["local"], "different host inventory")
        for (phase, index), archived in trace.items():
            proposal = live.ask(host, "propose", tonic=tonic)
            live.audit_proposal(proposal, mapping)
            require(proposal["opportunity"] == (phase - 1) * live.SLOTS + index, "wrong clock")
            proposed = proposal["action"]
            action = controller.choose(proposed) if assisted else proposed
            delivered = live.mapped(action, live.PHASES[phase - 1])
            outcome = refs["pattern", letter, delivered]
            receipt = live.ask(host, "feedback", motor=action, pulses=outcome["feedback"])
            require(receipt["opportunity"] == proposal["opportunity"] and receipt["motor"] == action,
                    "different native feedback receipt")
            if not assisted:
                require(proposal == archived["proposal"] and receipt == archived["feedback"],
                        "original trajectory differs")
            controller.observe(action, bool(receipt["observations"]))
            rows.append(dict(phase=phase, index=index, action=action, visible=outcome["pixels"] > 0,
                             proposal=proposal, feedback=receipt))
    return dict(seed=seed, assisted=assisted, rows=rows)


def summarize(bundle):
    results = []
    for run in bundle["runs"]:
        for phase in range(1, len(live.PHASES) + 1):
            rows = [row for row in run["rows"] if row["phase"] == phase]
            autonomous = [row for row in rows if row["action"] == row["proposal"]["action"]]
            recovery = [row for row in rows if row not in autonomous]
            results.append(dict(seed=run["seed"], assisted=run["assisted"], phase=phase,
                                visible=sum(row["visible"] for row in rows),
                                autonomous_visible=sum(row["visible"] for row in autonomous),
                                last_half_autonomous_visible=sum(row["visible"] for row in autonomous
                                                                 if row["index"] > live.SLOTS // 2),
                                interventions=[row["index"] for row in recovery]))
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", type=Path, required=True)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    binary = args.binary.resolve(strict=True)
    source = runner.load(SOURCE)
    verify.audit(source)
    binary_hash = fingerprint(binary)
    require(binary_hash == source["provenance"]["motor_binary"], "wrong motor executable")
    refs = live.room.reference()
    with TemporaryDirectory() as work:
        runs = [session(binary, Path(work), data, refs, assisted) for data in source["sessions"]
                for assisted in (False, True)]
    bundle = dict(source_sha256=fingerprint(SOURCE), motor_binary=binary_hash, runs=runs)
    summary = summarize(bundle)
    if args.write:
        runner.save(RESULTS / "recovery-observations.json.gz", bundle)
        runner.save(RESULTS / "recovery-summary.json", summary)
    else:
        require(bundle == runner.load(RESULTS / "recovery-observations.json.gz"), "replayed records differ")
        require(summary == runner.load(RESULTS / "recovery-summary.json"), "summary differs")
    for row in summary:
        print(row)


if __name__ == "__main__":
    main()
