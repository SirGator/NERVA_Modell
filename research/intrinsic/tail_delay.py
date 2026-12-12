"""H146. Four empty views without feedback, with two offline motor ablations."""
import argparse
from hashlib import sha256
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from observatory import journal
from .audit import require
from .hundred import budget, process, sizes
from .hundred_controls import memory_limit
from .letter_optics import sensor
from .long_audit import checked_lines
from . import tail_build as build, tail_motor as motor, tail_replay as replay
from . import terminal_audit as k, trace_replay, trace_study


def interrupt(rows, slot):
    """Disconnect one volley, leaving the measured cells, images and prior charges intact."""
    require(slot in (1, 2), "intervention timing")
    original = rows[slot]
    local = dict(original["net"]["local"], fired=[])
    altered = list(rows)
    altered[slot] = dict(original, net=dict(original["net"], local=local))
    return altered


def measure(root, ref, tmp, batch, state, binary, dims, peak):
    initial, exe, prior = state
    trial = batch[0]["trial"]
    prediction = prior[trial]["slow"]
    first, shown, erased = batch[:3]
    require(first["sensor"] == erased["sensor"] and first["after"] == shown["image"]
            and shown["after"] == erased["image"] and not shown["executed"] and not erased["executed"],
            "invalid erasure")
    guard = budget(tmp, k.N, dims, peak)
    ppm, end = tmp/"screen.ppm", tmp/"end.nvm"
    rows = []
    compared = 0
    with process(binary, k.N, root/"start.nvm", end, expected_tick=build.START) as (info, query):
        for slot, old in enumerate(batch):
            if slot < 3:
                frame = sensor(ref, old)
                ppm.write_bytes(b"P6\n1280 800\n255\n"+frame.tobytes())
            before = first["executed"] if slot == 0 else []
            net = query(ppm, before)
            require(net["start"] == (build.START+slot*32)*10000+1 and net["end"] == net["start"]+319999,
                    "clock")
            if compared == slot and old["executed"] == before:
                require(old["sensor"] == batch[min(2,slot)]["sensor"], "input mismatch")
                build.compare(net, old["net"])
                compared += 1
            if slot >= 3:
                require(not net["local"]["active"] and not net["local"]["fired"], "unexpected new local input")
            rows.append(dict(executed=before, net=net))
    require(info["peak"] < guard["reserve"] and compared >= 3, "memory or history")
    digest = journal.fingerprint(end)
    complete = motor.check(initial, motor.header(end, digest), exe, rows, "slow")
    end.unlink()
    require(complete["keys"][:3] == prediction["keys"][:3] and
            [[b["motor"] for b in r["net"]["bins"]] for r in rows[:3]] == prediction["spikes"][:3],
            "first choice changed")
    reports = {"intact": complete["keys"][2:]}
    for slot, name in ((1,"no_onset"),(2,"no_removal")):
        _, keys = motor.simulate(initial, exe, interrupt(rows,slot), "slow")
        reports[name] = keys[2:]
    windows = []
    for r in rows[2:]:
        net = r["net"]
        windows.append(dict(receptors=sha256(journal.compact(net["visual_trace"]).encode()).hexdigest(),
                            fired=net["local"]["fired"], charge=net["bins"][0]["relay"], motor=net["motor"]))
    return dict(trial=trial, cue=(first["cue"] or [None])[0], compared=compared,
                end=digest, windows=windows, peak=info["peak"], **reports)


def summary(items):
    require([r["cue"] for r in items] == list(k.PORTS[:26])+[None], "letter sample")
    result = dict(receptors=[len({r["windows"][i]["receptors"] for r in items}) for i in range(4)])
    for name in ("intact","no_onset","no_removal"):
        reports = []
        for i in range(4):
            choices = {r["cue"]:r[name][i] for r in items[:-1] if r[name][i] is not None}
            reports.append(dict(correct=[x for x,y in choices.items() if x==y],
                                wrong={x:y for x,y in choices.items() if x!=y},
                                pauses=26-len(choices), empty=items[-1][name][i]))
        result[name] = reports
    return result


def run(root, archive, tmp):
    study = build.verify(root)
    ref = root.parent/"H141"
    source = trace_study.verify(ref)
    folder = ref/"tests"
    meta = k.read(folder/"meta.json")
    require(study["reference"] == journal.fingerprint(folder/"meta.json")
            and meta["study"] == journal.fingerprint(ref/"study.json"), "H141 seal")
    rows = checked_lines(folder/"journal.jsonl", meta["hashes"]["journal.jsonl"])
    require(len(rows) == 324, "sample size")
    state = replay.motor_origin(root, study, archive)
    binary = root/build.program("slow")
    dims, peak = sizes(binary), 0
    outcomes = {arm:[] for arm in trace_study.ARMS}
    for entry, condition in zip(meta["runs"], trace_study.schedule(), strict=True):
        arm, _, i, _, _ = condition
        batch = rows[6*i:6*i+6]
        trace_replay.validate(source, entry, batch, condition)
        item = measure(root, folder, tmp, batch, state, binary, dims, peak)
        peak = max(peak, item["peak"])
        outcomes[arm].append(item)
        print(arm, i, item["cue"], item["intact"], item["no_onset"], item["no_removal"], flush=True)
    return dict(protocol="H146", peak=peak, reference=study["reference"], model=journal.fingerprint(binary),
                source=journal.fingerprint(Path(__file__)), plan=journal.fingerprint(Path(__file__).with_name("H146.md")),
                motor=journal.fingerprint(state[1]), outcomes=outcomes,
                summary={arm:summary(items) for arm,items in outcomes.items()})


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("motors", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    root, output = args.archive.resolve(), args.output.resolve()
    require(not output.exists() and not output.is_relative_to(root)
            and not output.is_relative_to(root.parent/"H141"), "private output")
    memory_limit(100_000_000)
    with TemporaryDirectory(dir=output.parent) as tmp:
        journal.store(output, run(root, args.motors.resolve(), Path(tmp)))
