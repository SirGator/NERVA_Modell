"""Replay H124's recorded motor arrivals with H123, disconnected from the core.

Run python -B -m intrinsic.regulate_motors ARCHIVE PRIVATE build, then repeat
with train and tests. The only Rust edit in the temporary examples is START.
Logged currents and spikes are checked every tick. Complete neuron state is
available only at checkpoints. No causal inference about the upstream drive.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

import numpy as np

from observatory import journal
from .audit import require
from .hundred_controls import change, memory_limit
from .long_audit import checked_lines
from .route_regulation import decode, motors, same_state, stats
from .terminal_audit import N, PORTS, read

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT/"examples/terminal_regulation.rs"
START = {"train": 4144, "tests": 8240}
RATES = {"baseline": None, "medium": 0.1, "fast": 1.0}


def sources():
    return {phase: change(SOURCE.read_text(), "const START: u64 = 480_000;",
                          f"const START: u64 = {tick * 10_000};").encode()
            for phase, tick in START.items()}


def provenance(dest):
    return dict(original=journal.fingerprint(SOURCE), lock=journal.fingerprint(ROOT/"Cargo.lock"),
                sources={k: hashlib.sha256(v).hexdigest() for k, v in sources().items()},
                binaries={k: journal.fingerprint(dest/("reg_"+k)) for k in START}, starts=START)


def build(dest):
    require(not (dest/"build.json").exists(), "use a fresh private build directory")
    target = dest/"target"
    with TemporaryDirectory(dir=dest) as tmp:
        work = Path(tmp)
        manifest = (ROOT/"Cargo.toml").read_text()
        for path in ("../../NERVA", "../Modell", "../nerva-qemu"):
            manifest = change(manifest, json.dumps(path), json.dumps(str((ROOT/path).resolve()), ensure_ascii=False))
        (work/"Cargo.toml").write_text(manifest)
        shutil.copyfile(ROOT/"Cargo.lock", work/"Cargo.lock")
        (work/"examples").mkdir()
        for phase, data in sources().items():
            (work/"examples"/f"reg_{phase}.rs").write_bytes(data)
        for task in ("test", "build"):
            subprocess.run(["cargo", task, "--offline", "--release", "--locked", "-j2",
                            "--example", "reg_train", "--example", "reg_tests"],
                           env=dict(os.environ, CARGO_TARGET_DIR=str(target), RUST_TEST_THREADS="2"),
                           cwd=work, check=True)
        for phase in START:
            shutil.copy2(target/"release/examples"/("reg_"+phase), dest)
    journal.store(dest/"build.json", provenance(dest))


def compare(binary, phase, rate, rows, initial, endpoints):
    """Keep the original H123 clock continuous through the training checkpoint."""
    ticks = len(rows)*32
    require(len(initial) == 29 and [c["id"] for c in initial] ==
            [N+256, N+257] + [N+256+2*k for k in range(2, 29)], "motor order")
    bins = [b for r in rows for b in r["net"]["bins"]]
    arrivals = np.asarray([b["motor_arrivals"] for b in bins])
    require(arrivals.shape == (ticks, 29) and arrivals.dtype.kind in "iu" and
            arrivals.min() >= 0 and arrivals.max() <= 256, "arrival array")
    payload = dict(n=N, initial=initial, arrivals=arrivals.tolist())
    runs = json.loads(subprocess.check_output([binary], input=journal.compact(payload).encode()))
    require(same_state([r["rate"] for r in runs], [None, .001, .1, 1.]), "unexpected rate table")
    result, = (r for r in runs if same_state(r["rate"], rate))
    require(same_state(result["states"], endpoints), "complete neuron state mismatch")

    # Currents are sampled after integration and any maintenance at that tick.
    # Index zero is the initial state, index one the first 100 ms update.
    events = 0 if rate is None else ticks//10
    require(len(result["maintenance"]) == events, "maintenance count")
    initial_current = [c["intrinsic_current"] for c in initial]
    updates = np.asarray(result["maintenance"], dtype=np.float32).reshape(events, 29, 4)
    sample = np.vstack((np.asarray(initial_current, np.float32), updates[:, :, 0]))
    indices = np.arange(1, ticks+1)//10 if events else np.zeros(ticks, dtype=int)
    logged = np.asarray([b["current"] for b in bins], dtype=np.float32)
    require(np.array_equal(sample[indices].view(np.uint32), logged.view(np.uint32)) and
            np.all(abs(logged) <= 25), "current mismatch")
    spikes = np.asarray(result["spikes"]).reshape(len(rows), 32, len(PORTS))
    require(np.array_equal(spikes.reshape(ticks, 29), [b["motor"] for b in bins]) and
            np.array_equal(spikes.sum(axis=1), [r["net"]["motor"] for r in rows]) and
            not np.any((arrivals == 0) & spikes.reshape(ticks, 29)), "motor impulse mismatch")
    keys = [decode(s, a) for s, a in zip(spikes, arrivals.reshape(spikes.shape), strict=True)]
    for j, (row, key) in enumerate(zip(rows, keys, strict=True)):
        slot = j % (16 if phase == "train" else 9)
        role = ("preview" if phase == "tests" and slot == 0 else
                "observe" if phase == "train" and slot < 6 else "own")
        choice = [] if key is None else [key]
        tick = START[phase]+32*j
        net = row["net"]
        require((row["slot"], row["role"], net["start"], net["end"], len(net["bins"])) ==
                (slot, role, tick*10_000+1, (tick+32)*10_000, 32) and net["keys"] == choice and
                row["sent"] == (choice if role == "own" else []), f"window {row['i']}")

    states = []
    for part, end in enumerate(endpoints, 1):
        elapsed = part*ticks//len(endpoints)
        last = [(START[phase]+elapsed//10*10)*10_000 if events else c["last_homeostasis_update"]
                for c in initial]
        require(last == [c["last_homeostasis_update"] for c in end], "maintenance clock")
        current = logged[elapsed-1]
        states.append(dict(tick=START[phase]+elapsed, last_maintenance_us=last[0],
                           current=current.tolist(), mean=float(current.mean(dtype=np.float64)),
                           low=float(current.min()), high=float(current.max()),
                           clamped=int((abs(current) == 25).sum()),
                           structural_nonzero=sum(c["structural_drive"] != 0 for c in end)))
    own = [i for i, r in enumerate(rows) if r["role"] == "own"]
    later = [i for i in own if rows[i]["slot"] > (6 if phase == "train" else 1)]
    return dict(rate=rate, ticks=ticks, motor_samples=ticks*29, maintenance=events,
                maintenance_cells=events*29, updated_cells=int((sample[1:] != sample[:-1]).sum()),
                at_limit=int((abs(sample[1:]) == 25).sum()), states=states,
                spikes=int(spikes.sum()), own=stats(own, keys, spikes), later=stats(later, keys, spikes))


def sealed(root, phase):
    meta = read(root/phase/"meta.json")
    require(meta.get("completed") and (meta["protocol"], meta["role"], meta["study"]) ==
            ("H124", phase, journal.fingerprint(root/"study.json")), "unsealed or wrong archive")
    return meta


def audit(root, dest, phase):
    output = dest/(phase+".json")
    require(not output.exists() and read(dest/"build.json") == provenance(dest), "output or build identity")
    study = read(root/"study.json")
    require(study["study"] == "H124" and study["rates"] == RATES and
            study["parent"]["tick"] == START["train"] and
            study["parent"]["sha256"] == study["artifacts"]["start.nvm"], "unexpected study")
    train = sealed(root, "train")
    test = phase == "tests"
    meta = sealed(root, phase)
    rows = checked_lines(root/phase/"journal.jsonl", meta["hashes"]["journal.jsonl"])
    parts, windows = (6, 9) if test else (2, 64)
    require(len(rows) == len(RATES)*parts*windows and len(meta["runs"]) == len(RATES)*parts,
            "incomplete series")
    reports = {}
    for j, (arm, value) in enumerate(RATES.items()):
        binary = arm+("/hold" if test else "/balanced")
        require(journal.fingerprint(root/binary) == study["artifacts"][binary], "model identity")
        if test:
            previous, = (r for r in train["runs"] if r["arm"] == arm and r["part"] == 1)
            path, digest = previous["save"], previous["after"]
            require(path == f"train/states/{arm}-1.nvm" and
                    previous["tick"]+32*previous["count"] == START[phase], "training endpoint")
        else:
            path, digest = "start.nvm", study["artifacts"]["start.nvm"]
        tick = START[phase]
        initial = motors(root/path, digest, tick, N)
        batch, checkpoints, reports[arm] = [], [], []
        for part in range(parts):
            i = j*parts+part
            run = meta["runs"][i]
            save = f"{phase}/states/{arm}-{part}.nvm"
            require((run["first"], run["arm"], run["part"], run["count"], run["tick"], run["binary"],
                     run["old"], run["before"], run["save"]) ==
                    (i*windows, arm, part, windows, tick, binary, path, digest, save), "branch identity")
            segment = rows[i*windows:(i+1)*windows]
            require(all(r["arm"] == arm for r in segment), "mixed branches")
            batch.extend(segment)
            checkpoints.append(motors(root/save, run["after"], tick+32*windows, N))
            if test or part == parts-1:
                record = compare(dest/("reg_"+phase), phase, None if test else value, batch, initial, checkpoints)
                reports[arm].append(record)
                batch, checkpoints = [], []
            else:
                path, digest, tick = save, run["after"], tick+32*windows
        print(phase, arm, "ticks", sum(r["ticks"] for r in reports[arm]),
              "spikes", sum(r["spikes"] for r in reports[arm]), flush=True)
    journal.store(output, dict(protocol="H124", phase=phase, ports=PORTS, arms=reports,
                               manifest=journal.fingerprint(root/phase/"meta.json"),
                               training=journal.fingerprint(root/"train/meta.json"),
                               build=journal.fingerprint(dest/"build.json"), source=journal.fingerprint(Path(__file__))))


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("private", type=Path)
    cli.add_argument("phase", choices=("build", *START))
    args = cli.parse_args()
    root, dest = args.archive.resolve(), args.private.resolve()
    require(not dest.is_relative_to(root), "keep outputs outside the archive")
    memory_limit(100_000_000)
    dest.mkdir(exist_ok=True)
    if args.phase == "build":
        build(dest)
    else:
        audit(root, dest, args.phase)
