"""Replay the layout reversal with a bounded intervention on movement experience."""

import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

from baby0.state import fingerprint
from baby0.vm import require
from neural_scaling import runner

from ..adaptive_layout_live import study as live
from ..adaptive_layout_live import verify

SOURCE = verify.RESULTS / "observations.json.gz"
RESULTS = Path(__file__).with_name("results")
DOSES = (1, 2, 4, 8)
ARMS = ("measured", "muted")


def branch(binary, folder, data, refs, dose, arm):
    seed, letter, tonic = (data[key] for key in ("seed", "letter", "tonic"))
    groups = live.groups(seed)
    trace = {(row["phase"], row["index"]): row for row in data["records"] if row["arm"] == "local"}
    outcomes = {action: refs["pattern", letter, live.mapped(action, True)]
                for action in ("a", "b", "wait")}
    effective, = (action for action, outcome in outcomes.items() if outcome["pixels"] > 0)
    with live.host_process(binary, folder, f"{seed}-{arm}-{dose}") as host:
        require(live.ask(host, "init", seed=seed, mode="local", motor_groups=groups)
                == data["inventory"]["local"], "native inventory differs")
        rows = []
        for phase in (1, 2):
            for index in range(1, live.SLOTS + 1):
                proposal = live.ask(host, "propose", tonic=tonic)
                live.audit_proposal(proposal, groups)
                require(proposal["opportunity"] == (phase - 1) * live.SLOTS + index,
                        "native opportunity differs")
                if phase == 1 or arm == "original":
                    archived = trace[phase, index]
                    require(proposal == archived["proposal"], "archived proposal differs")
                    receipt = live.ask(host, "feedback", motor=proposal["action"],
                                       pulses=archived["outcome"]["pulse"])
                    require(receipt == archived["feedback"], "archived feedback differs")
                    if phase == 1:
                        continue
                    action = proposal["action"]
                    pulses = archived["outcome"]["pulse"]
                else:
                    forced = index <= dose
                    action = effective if forced else proposal["action"]
                    pulses = [] if forced and arm == "muted" else outcomes[action]["feedback"]
                    receipt = live.ask(host, "feedback", motor=action, pulses=pulses)
                require(receipt["opportunity"] == proposal["opportunity"] and receipt["motor"] == action,
                        "native feedback receipt differs")
                rows.append(dict(index=index, forced=index <= dose, action=action,
                                 visible=outcomes[action]["pixels"] > 0, pulses=pulses,
                                 proposal=proposal, feedback=receipt))
    spontaneous = rows[dose:]
    return dict(seed=seed, arm=arm, dose=dose, effective=effective, rows=rows,
                first_spontaneous=spontaneous[0]["visible"],
                spontaneous_hits=sum(row["visible"] for row in spontaneous),
                spontaneous_total=len(spontaneous),
                last_half_hits=sum(row["visible"] for row in rows[live.SLOTS // 2:]))


def replay(binary):
    source = runner.load(SOURCE)
    verify.audit(source)
    binary_hash = fingerprint(binary)
    require(binary_hash == source["provenance"]["motor_binary"], "wrong motor executable")
    refs = live.room.reference()
    runs = []
    with TemporaryDirectory() as work:
        for data in source["sessions"]:
            runs.append(branch(binary, Path(work), data, refs, 0, "original"))
            for dose in DOSES:
                paired = [branch(binary, Path(work), data, refs, dose, arm) for arm in ARMS]
                expected_pair = [r["action"] for r in paired[0]["rows"][:dose]]
                require(expected_pair == [r["action"] for r in paired[1]["rows"][:dose]]
                        and all(r["forced"] and r["visible"] and not r["pulses"]
                                for r in paired[1]["rows"][:dose]),
                        "unmatched intervention or mute condition")
                runs.extend(paired)
    return dict(source_sha256=fingerprint(SOURCE), motor_binary=binary_hash, runs=runs)


def summary(bundle):
    return [{key: value for key, value in run.items() if key != "rows"} for run in bundle["runs"]]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", type=Path, required=True)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    bundle = replay(args.binary.resolve(strict=True))
    if args.write:
        RESULTS.mkdir(exist_ok=True)
        runner.save(RESULTS / "observations.json.gz", bundle)
        runner.save(RESULTS / "summary.json", summary(bundle))
    else:
        require(bundle == runner.load(RESULTS / "observations.json.gz"), "replayed records differ")
        require(summary(bundle) == runner.load(RESULTS / "summary.json"), "summary differs")
    for row in summary(bundle):
        print(row["seed"], row["arm"], row["dose"], row["first_spontaneous"],
              row["spontaneous_hits"], row["spontaneous_total"], row["last_half_hits"])


if __name__ == "__main__":
    main()
