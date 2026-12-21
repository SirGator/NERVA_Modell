"""Audit the guest transcript and optionally replay the native learning sessions."""

import argparse
import json
from contextlib import ExitStack
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory

from baby0.state import fingerprint
from baby0.vm import require
from neural_scaling import runner

from . import study

RESULTS = Path(__file__).with_name("results")


def verify_session(data, refs, binary=None, private=None, *, letter=None, modes=None, controllers=None):
    seed = data["seed"]
    if letter is None:
        letter = study.SEEDS[seed]
    if modes is None:
        modes = {arm: arm for arm in study.ARMS}
    if controllers is None:
        controllers = {}
    mapping = study.groups(seed)
    wait = refs["pattern", letter, "wait"]
    require(data["letter"] == letter and data["tonic"] == wait["tonic"], "wrong sensor context")
    require(len(data["setup"]) == 48 and all(
        event == {"hid": letter, "key": letter, "hardware": study.room.lab.QCODE[letter]}
        for event in data["setup"]
    ), "wrong setup receipts")
    require(len(data["layouts"]) == len(study.PHASES), "missing layout receipt")
    original = data["layouts"][0]["original"]
    rng = Random(seed)
    records = iter(data["records"])
    phases = []
    measurements = {}
    with ExitStack() as stack:
        hosts = {}
        if binary is not None:
            work = Path(stack.enter_context(TemporaryDirectory()))
            for arm in modes:
                proc = stack.enter_context(study.host_process(binary, work, arm))
                require(study.ask(proc, "init", seed=seed, mode=modes[arm], motor_groups=mapping)
                        == data["inventory"][arm], "native inventory differs")
                hosts[arm] = proc
        for phase, swapped in enumerate(study.PHASES, 1):
            layout = data["layouts"][phase - 1]
            require(layout["layout"] == (["b", "a"] if swapped else ["a", "b"])
                    and layout["original"] == original and layout["matching_rows"]
                    and (layout["digest"] != original) == swapped, "invalid layout")
            panels = {arm: {"visible": 0, "last_half": 0, "wait": 0, "first": None}
                      for arm in modes}
            if controllers:
                for panel in panels.values():
                    panel.update(autonomous_visible=0, last_half_autonomous_visible=0, interventions=[])
            for index in range(1, study.SLOTS + 1):
                slot = (phase - 1) * study.SLOTS + index
                for arm in rng.sample(tuple(modes), len(modes)):
                    row = next(records, None)
                    require(row is not None and (row["phase"], row["index"], row["arm"]) ==
                            (phase, index, arm), "missing or out-of-order physical outcome")
                    proposal, outcome, receipt = (row[k] for k in ("proposal", "outcome", "feedback"))
                    action = proposal["action"]
                    require(action in ("a", "b", "wait") and proposal["opportunity"] == slot,
                            "wrong action or opportunity")
                    study.audit_proposal(proposal, mapping)
                    controller = controllers.get(arm)
                    if controller is not None:
                        action = controller.choose(action)
                    expected = refs["pattern", letter, study.mapped(action, swapped)]
                    study.check_outcome(outcome, expected, action, swapped)
                    require(row["restored"] == wait["before"], "restore differs from original RGB")
                    cleanup_hid = study.mapped(letter, swapped)
                    cleanup = None if action == "wait" else {
                        "hid": cleanup_hid, "key": letter, "hardware": study.room.lab.QCODE[cleanup_hid],
                    }
                    require(row["refill"] == cleanup, "wrong cleanup receipt")
                    require(receipt["opportunity"] == slot and receipt["motor"] == action,
                            "wrong native feedback receipt")
                    if arm in hosts:
                        require(study.ask(hosts[arm], "propose", tonic=data["tonic"]) == proposal,
                                "native proposal differs on replay")
                        require(study.ask(hosts[arm], "feedback", motor=action, pulses=outcome["pulse"])
                                == receipt, "native feedback differs on replay")
                    if controller is not None:
                        controller.observe(action, bool(receipt["observations"]))
                    if private is not None:
                        key = outcome["before"], outcome["after"]
                        if (measured := measurements.get(key)) is None:
                            before, after = [study.room.desktop.read_rgb(private, item)
                                             for item in key]
                            measured = measurements[key] = study.room.feedback(before, after)
                        require(all(measured[field] == outcome[field] for field in measured),
                                "fresh RGB transduction differs")
                    hit = outcome["pixels"] > 0
                    panels[arm]["visible"] += hit
                    panels[arm]["wait"] += action == "wait"
                    if controllers:
                        if action == proposal["action"]:
                            panels[arm]["autonomous_visible"] += hit
                            if index > study.SLOTS // 2:
                                panels[arm]["last_half_autonomous_visible"] += hit
                        else:
                            panels[arm]["interventions"].append(index)
                    if index == 1:
                        panels[arm]["first"] = {"visible": hit, "action": action}
                    if index > study.SLOTS // 2:
                        panels[arm]["last_half"] += hit
            phases.append({"phase": phase, "swapped": swapped, "arms": panels})
        require(next(records, None) is None, "unexpected trailing outcomes")
    return {"seed": seed, "context": letter, "phases": phases}


def audit(bundle, binary=None, private=None):
    if binary is not None:
        require(fingerprint(binary) == bundle["provenance"]["motor_binary"], "wrong motor executable")
    refs = study.room.reference()
    require([data["seed"] for data in bundle["sessions"]] == list(study.SEEDS), "wrong seed set")
    sessions = []
    for data in bundle["sessions"]:
        frames = None if private is None else private / str(data["seed"]) / "frames"
        sessions.append(verify_session(data, refs, binary, frames))
    aggregate = []
    for phase in range(len(study.PHASES)):
        arms = {arm: {field: sum(session["phases"][phase]["arms"][arm][field]
                                 for session in sessions)
                      for field in ("visible", "last_half", "wait")}
                for arm in study.ARMS}
        aggregate.append(arms)
    gate = all(phase["local"]["last_half"] >= 12 and
               phase["local"]["last_half"] > phase["frozen"]["last_half"] for phase in aggregate[1:])
    return {"criterion_met": gate, "aggregate": aggregate, "sessions": sessions}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--binary", type=lambda path: Path(path).resolve(strict=True))
    parser.add_argument("--private", type=Path)
    parser.add_argument("--write", type=Path)
    args = parser.parse_args()
    summary = audit(runner.load(args.archive), args.binary, args.private)
    if args.write is not None:
        runner.save(args.write, summary)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
