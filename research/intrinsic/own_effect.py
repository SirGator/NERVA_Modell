"""H191. Matched external and self-produced visual transitions in the H186 tests.

Remove the local -128 term for the copied channel only. Replay one motor
window at its real pre-state with the physical copy and all arrivals intact.
Missing and exchanged images are local sensory probes, never motor inputs.
"""
import argparse
from functools import lru_cache
import os
from pathlib import Path

import numpy as np
from observatory import journal
from . import spacing_study as lab, tail_motor, terminal_audit as k, wait_intervention as motor
from .audit import require
from .letter_optics import sensor
from .local_check import history
from .local_pattern import patterns
from .long_audit import checked_lines


def local(contacts, active, copied, *, remove=False):
    """Read the fixed visual contacts before subtracting the efference copy."""
    require(contacts.ndim == 2 and contacts.dtype == np.bool_
            and all(0 <= i < contacts.shape[1] for i in active)
            and active == sorted(set(active)), "pattern contacts")
    require(copied is None or 0 <= copied < len(contacts), "copy channel")
    require(not remove or copied is not None, "no local copy term to remove")
    drive = 32*contacts[:, active].sum(1)-16*contacts.sum(1)-15*len(active)
    if copied is not None and not remove:
        drive[copied] -= 128
    return dict(drive=drive.tolist(), fired=np.flatnonzero(drive >= 8).tolist())


def paired(batch):
    """No matching across trials. A no-key trial has no self-produced sample."""
    a, shown, blank, own = batch[:4]
    require(not a["sent"] and not shown["sent"] and not shown["executed"]
            and blank["sent"] == own["executed"] and a["after"] == shown["image"]
            and shown["after"] == blank["image"] and blank["after"] == own["image"], "action timing")
    if not blank["sent"]:
        return False
    require(blank["sent"] == a["external"] and shown["external"] == ["backspace"]
            and not blank["external"] and not own["external"], "inconsistent appearance")
    for key in ("image", "sensor"):
        require(a[key] == blank[key] and shown[key] == own[key], "unmatched visual transition")
    return True


def motor_probe(state, exe, row, port, fired):
    """Only change the local event list. Preserve the motor reset on the copied key."""
    data = motor.inputs(row)
    require(data["executed"] == [k.PORTS[port]] and data["net"]["bins"][0]["copy"][port],
            "physical copy missing")
    data["net"]["local"]["fired"] = fired
    _, ticks, record = motor.step(state, exe, data, row["net"]["dendritic"]["current"], port)
    for t, real in zip(ticks, row["net"]["bins"], strict=True):
        for field in ("motor", "relay", "current"):
            a, b = t[field], real[field]
            require(tail_motor.m.same_state(a[:port]+a[port+1:], b[:port]+b[port+1:]),
                    "unrelated motor channel changed")
    require(ticks[0]["relay"][port] == 0, "motor trace reset")
    return record


def summarize(results):
    matches = [r for r in results if r["pair"]]
    return dict(trials=len(results), paired=len(matches),
                external=sum(r["shown"]["fired"] == [r["port"]] for r in matches),
                suppressed=sum(r["port"] not in r["own"]["fired"] and r["port"] in r["removed"]["fired"]
                               for r in matches),
                missing_quiet=sum(not r["missing"]["fired"] for r in matches),
                swapped=sum(r["swapped"]["fired"] == [r["other"]] for r in matches),
                repeated=sum(r["actual"]["key"] == r["cue"] for r in matches),
                would_repeat=sum(r["without_local_term"]["key"] == r["cue"] for r in matches))


def measure(root):
    folder = root/"tests"
    study = lab.verify(root)
    meta, audit = (k.read(folder/f) for f in ("meta.json", "audit.json"))
    require(meta["protocol"] == audit["protocol"] == "H186" and meta["completed"] and audit["replayed"]
            and meta["role"] == audit["role"] == "tests" and meta["study"] == journal.fingerprint(root/"study.json")
            and audit["manifest_sha256"] == journal.fingerprint(folder/"meta.json")
            and meta["lessons"] == journal.fingerprint(root/"train/meta.json"), "archived tests")
    rows = checked_lines(folder/"journal.jsonl", meta["hashes"]["journal.jsonl"])
    require(len(rows) == audit["windows"] == 288 and len(meta["runs"]) == audit["trials"] == 48, "extent")
    exe = tail_motor.verified(root.parent/"setup-H144")
    starts, trials, results = {}, {}, []
    for i, (run, case) in enumerate(zip(meta["runs"], lab.schedule(), strict=True)):
        batch = rows[6*i:6*i+6]
        motor.duration_replay.validate(case, i, 6*i, run, batch)
        old, before, tick, binary = lab.origin(root, study, "tests", case.arm)
        require((run["old"], run["before"], run["tick"], run["binary"]) == (old, before, tick, binary)
                and run["save"] == f"tests/states/{case.arm}-{case.part}.nvm"
                and run["after"] == audit["endpoints"][run["save"]]["sha256"], "test state")
        require(not any(r["sent"] for r in batch[3:]), "later own action requires separate pairing")
        if old not in starts:
            model, _, _ = history(root/old, tick)
            starts[old] = tail_motor.header(root/old, before), model.w > 0
        trials[case.arm, case.task, case.cue] = run, batch
    require(len(trials) == 48, "duplicate trial")

    @lru_cache(maxsize=24)
    def grid(raw, key):
        return sensor(folder, dict(image=raw, sensor=key)).sum(2, dtype=np.int16)

    def view(r):
        return grid(r["image"], r["sensor"])

    for (arm, task, cue), (run, batch) in trials.items():
        start, contacts = starts[run["old"]]
        end = tail_motor.header(root/run["save"], run["after"])
        pair = paired(batch)
        port = k.PORTS.index(batch[3]["executed"][0] if pair else cue)
        states, observed = motor.reference(start, end, exe, batch, [motor.inputs(r) for r in batch],
                                           [r["net"]["dendritic"]["current"] for r in batch], port)
        result = dict(trial=batch[0]["trial"], arm=arm, task=task, cue=cue, port=port, pair=pair)
        results.append(result)
        if not result["pair"]:
            continue
        a, shown, blank, own = batch[:4]
        other = "z" if cue == "p" else "p"
        _, twin = trials[arm, task, other]
        require(all(twin[0][key] == blank[key] for key in ("image", "sensor")), "other background")
        active = patterns(view(blank), view(own))
        exchanged = patterns(view(blank), view(twin[1]))
        for name, row, fields, copy in (("shown", shown, active, None), ("own", own, active, port),
                                        ("other_shown", twin[1], exchanged, None)):
            response = local(contacts, fields, copy)
            saved = row["net"]["local"]
            require(saved["active"] == fields and saved["coupled"] and
                    all(saved[key] == value for key, value in response.items()), "local response")
            result[name] = response
        removed = local(contacts, active, port, remove=True)
        require(removed == result["shown"], "local effect beyond copied channel")
        result.update(other=k.PORTS.index(other), other_trial=twin[0]["trial"],
                      images=[a["image"], shown["image"]], sensors=[a["sensor"], shown["sensor"]],
                      missing=local(contacts, patterns(view(blank), view(blank)), port),
                      swapped=local(contacts, exchanged, port), removed=removed,
                      initial_tail=states[3]["tail"][port], actual=observed[3],
                      without_local_term=motor_probe(states[3], exe, own, port, removed["fired"]))
    return dict(protocol="H191", archive="H186", source=journal.fingerprint(Path(__file__)),
                motor=tail_motor.receipt(exe.parent), reference=journal.fingerprint(Path(motor.__file__)),
                study=meta["study"], recording=audit["manifest_sha256"], audit=journal.fingerprint(folder/"audit.json"),
                ports=list(k.PORTS), ticks=32*len(rows), summary=summarize(results),
                arms={a:summarize([r for r in results if r["arm"] == a]) for a in lab.ARMS}, results=results)


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    root = args.archive.resolve()
    require(not args.output.exists() and not args.output.is_symlink() and
            not args.output.resolve().is_relative_to(root), "preserve archive and results")
    report = measure(root)
    content = journal.compact(report)
    args.output.parent.mkdir(exist_ok=True, parents=True)
    with args.output.open("x") as stream:
        stream.write(content)
    print(report["summary"], journal.fingerprint(args.output))
