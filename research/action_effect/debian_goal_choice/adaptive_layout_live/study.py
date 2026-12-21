"""Measure learning after an invisible A/B layout reversal in an offline guest."""

import argparse
from contextlib import ExitStack
from pathlib import Path
from random import Random
from time import monotonic_ns

from baby0.state import fingerprint
from baby0.vm import require
from neural_scaling import runner

from ..adaptive_restart_vm.study import ask, host_process, provenance
from ..adaptive_motor.study import audit_proposal
from ..saturation_live import room
from ..saturation_live.capture import groups

SEEDS = {94531: "a", 94532: "b"}
ARMS = ("local", "frozen")
PHASES = (False, True, False)
SLOTS = 16


def mapped(action, swapped):
    if swapped and action in ("a", "b"):
        return "b" if action == "a" else "a"
    return action


def restore(vm, frames, before, letter, action, swapped):
    if action != "wait":
        room.capture.erase(vm)
        refill = room.lab.key(vm, mapped(letter, swapped))
        require(refill["key"] == letter, "wrong cleanup character")
    else:
        refill = None
    content = room.desktop.next_picture(vm, monotonic_ns() / 1e9)
    restored = room.capture.Image.save(frames, content)
    require(content == before.content, "physical start frame was not restored")
    return {"restored": restored.key, "refill": refill}


def check_outcome(outcome, expected, action, swapped):
    delivered = mapped(action, swapped)
    event = {} if action == "wait" else {
        "hid": action, "key": delivered, "hardware": room.lab.QCODE[action],
    }
    reports = [] if action == "wait" else [[action], []]
    require(outcome["action"] == action and outcome["event"] == event and outcome["reports"] == reports,
            "physical HID report differs")
    for actual, reference in (("before", "before"), ("after", "after"),
                              ("pixels", "pixels"), ("pulse", "feedback")):
        require(outcome[actual] == expected[reference], f"physical {actual} differs")


def session(root, seed, binary, *, letter=None, modes=None, controllers=None,
            schedule=None, slots=SLOTS):
    if modes is None:
        modes = {arm: arm for arm in ARMS}
    if controllers is None:
        controllers = {}
    fixed_context = schedule is None
    if fixed_context:
        if letter is None:
            letter = SEEDS[seed]
        schedule = [("pattern", letter, swapped) for swapped in PHASES]
    folder = root / str(seed)
    folder.mkdir(mode=0o700)
    frames = folder / "frames"
    frames.mkdir(mode=0o700)
    refs = room.reference()
    mapping = groups(seed)
    rng = Random(seed)
    records = []
    layouts = []
    contexts = []
    previous = None
    with room.lab.guest(folder, None, room.desktop.ORIGIN) as vm, ExitStack() as stack:
        models = {arm: stack.enter_context(host_process(binary, folder, arm)) for arm in modes}
        inventory = {arm: ask(proc, "init", seed=seed, mode=modes[arm], motor_groups=mapping)
                     for arm, proc in models.items()}
        for phase, (scene, letter, swapped) in enumerate(schedule, 1):
            layouts.append(room.lab.set_layout(vm, swapped))
            setup = []
            if previous != (scene, letter):
                refresh = previous is None or previous[0] != scene
                pre, setup = room.fill(vm, frames, scene, letter, refresh, previous is not None,
                                       physical_key=mapped(letter, swapped))
                previous = (scene, letter)
            expected = refs[scene, letter, "wait"]
            require(pre.key == expected["before"], f"{seed}/{phase}: wrong start image")
            phase_tonic = None
            for index in range(1, slots + 1):
                slot = (phase - 1) * slots + index
                before, tonic = room.prestate(vm, frames, pre)
                require(tonic == expected["tonic"], "tonic inputs changed")
                if phase_tonic is None:
                    phase_tonic = tonic
                proposals = {arm: ask(proc, "propose", tonic=tonic) for arm, proc in models.items()}
                for arm in rng.sample(tuple(modes), len(modes)):
                    proposal = proposals[arm]
                    require(proposal["opportunity"] == slot, "wrong proposal clock")
                    audit_proposal(proposal, mapping)
                    controller = controllers.get(arm)
                    action = proposal["action"]
                    if controller is not None:
                        action = controller.choose(action)
                    outcome = room.act(vm, frames, before, action)
                    check_outcome(outcome, refs[scene, letter, mapped(action, swapped)], action, swapped)
                    feedback = ask(models[arm], "feedback", motor=action, pulses=outcome["pulse"])
                    require(feedback["motor"] == action and feedback["opportunity"] == slot,
                            "wrong feedback receipt")
                    if controller is not None:
                        controller.observe(action, bool(feedback["observations"]))
                    cleanup = restore(vm, frames, before, letter, action, swapped)
                    records.append({"phase": phase, "index": index, "arm": arm, "proposal": proposal,
                                    "outcome": outcome, "feedback": feedback, **cleanup})
                if index % 8 == 0 or index == slots:
                    print(seed, phase, index, flush=True)
            contexts.append({"scene": scene, "letter": letter, "tonic": phase_tonic, "setup": setup})
    data = {"seed": seed, "layouts": layouts, "inventory": inventory, "records": records}
    if fixed_context:
        return data | {key: contexts[0][key] for key in ("letter", "tonic", "setup")}
    return data | {"contexts": contexts}


def capture(binary, root):
    require(not root.is_relative_to(room.LAB.parent), "keep private files outside the repository")
    root.mkdir(mode=0o700)
    dependencies = provenance(binary)
    dependencies["motor_binary"] = dependencies.pop("durable_binary")
    dependencies.pop("durable_commit")
    dependencies["plan"] = fingerprint(Path(__file__).with_name("PLAN.md"))
    dependencies["study"] = fingerprint(Path(__file__))
    results = [session(root, seed, binary) for seed in SEEDS]
    runner.save(root / "observations.json.gz", {"provenance": dependencies, "sessions": results})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", type=Path, required=True)
    parser.add_argument("--private", type=Path, required=True)
    args = parser.parse_args()
    capture(args.binary.resolve(strict=True), args.private.resolve())


if __name__ == "__main__":
    main()
