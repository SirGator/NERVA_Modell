"""H128. Reconstruct the recorded visual channels and replay isolated H123 motors.

python -B -m intrinsic.binding_check H128 PRIVATE build
python -B -m intrinsic.binding_check H128 PRIVATE train
python -B -m intrinsic.binding_check H128 PRIVATE tests

The motor reference receives measured arrivals only. Its local clock continues
from H124, including the fractional interval before the next maintenance event.
Full motor state is checked at every checkpoint, currents and spikes every tick.
"""
import argparse
from functools import lru_cache
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

import numpy as np

from observatory import journal, sensory_audit
from .audit import require
from .hundred_controls import change, memory_limit
from .letter_optics import sensor
from .pool_check import SIDE, checkpoint, fanout, verify
from .regulate_motors import ROOT, SOURCE
from .route_build import MAGIC
from .route_regulation import decode, motors, same_state, stats
from .terminal_audit import N, PORTS, read

SWITCH, START, TICKS = 4144, 8240, 32
TRAIN = ("aligned", "crossed", "fixed", "fixed_cross")
TESTS = ("start", *(a+str(n) for a in TRAIN for n in (8, 16)))


def source():
    """Keep the original H123 neuron and learning code. Resume the local clock."""
    src = change(SOURCE.read_text(), "const START: u64 = 480_000;", f"const SWITCH: u64 = {SWITCH};")
    src = change(src, "struct Trace {", "struct Trace {\n    tick: u64,\n    rate: Option<f32>,")
    src = change(src, """    if rate.is_some() {
        for cell in &mut motors {
            cell.reset_homeostasis_time_anchor(SimTime(START)).unwrap();
        }
    }""", "    assert!(trace.tick >= SWITCH);")
    src = change(src, "let time = SimTime(START + elapsed);", "let time = SimTime(trace.tick * DT + elapsed);")
    src = change(src, "elapsed.is_multiple_of(conf.update_interval_us)",
                 "((trace.tick - SWITCH) * DT + elapsed).is_multiple_of(conf.update_interval_us)")
    src = change(src, "j + 1 == 64 * 32", "j + 1 == 128 * 32")
    src = change(src, "[None, Some(0.001), Some(0.1), Some(1.0)].map(|r| run(&trace, r))",
                 "run(&trace, trace.rate)")
    # The original unit fixtures, unlike the loaded neurons, need a first anchor.
    src = change(src, "initial: (0..P).map(|p| fresh(p as u64)).collect(),", """tick: SWITCH,
            rate: None,
            initial: (0..P).map(|p| {
                let mut cell = fresh(p as u64);
                cell.reset_homeostasis_time_anchor(SimTime(SWITCH * DT)).unwrap();
                cell
            }).collect(),""")
    return change(src, "    #[test]\n    fn silent_without_drive()", """    #[test]
    fn resumed_interval() {
        for (start, due) in [(8240u64, 8244u64), (12336, 12344)] {
            let mut t = trace(10);
            t.tick = start;
            for c in &mut t.initial {
                c.reset_homeostasis_time_anchor(SimTime((due-10)*DT)).unwrap();
                c.advance_to(SimTime(start * DT)).unwrap();
            }
            t.arrivals.truncate((due-start-1) as usize);
            assert_eq!(run(&t, Some(1.))["maintenance"], json!([]));
            t.arrivals.push([10; P]);
            assert_eq!(run(&t, Some(1.))["maintenance"][0][0][0], 0.5);
            assert_eq!(run(&t, None)["maintenance"], json!([]));
        }
    }

    #[test]
    fn silent_without_drive()""")


def provenance(dest):
    return dict(original=journal.fingerprint(SOURCE), lock=journal.fingerprint(ROOT/"Cargo.lock"),
                derived=hashlib.sha256(source().encode()).hexdigest(), binary=journal.fingerprint(dest/"motor"))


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
        (work/"examples/motor.rs").write_text(source())
        for task in ("test", "build"):
            subprocess.run(["cargo", task, "--offline", "--release", "--locked", "-j2", "--example", "motor"],
                           env=dict(os.environ, CARGO_TARGET_DIR=str(target), RUST_TEST_THREADS="2"),
                           cwd=work, check=True)
        shutil.copy2(target/"release/examples/motor", dest)
    journal.store(dest/"build.json", provenance(dest))


def last_due(tick):
    return tick-(tick-SWITCH) % 10


def replay(binary, tick, initial, arrivals, active):
    request = dict(n=N, tick=tick, rate=1.0 if active else None, initial=initial, arrivals=arrivals.tolist())
    return json.loads(subprocess.check_output([binary], input=journal.compact(request).encode()))


def compare(binary, tick, initial, end, rows, active):
    """Audit every emitted pulse and every post-maintenance f32 current."""
    ids = [N+256, N+257] + [N+256+2*k for k in range(2, 29)]
    require([c["id"] for c in initial] == ids, "motor order")
    clock = initial[0]["last_homeostasis_update"]
    require(all(c["last_homeostasis_update"] == clock for c in initial) and
            (not active or clock == last_due(tick)*10_000), "inherited clock")
    bins = [b for row in rows for b in row["net"]["bins"]]
    ticks = TICKS*len(rows)
    arrivals = np.asarray([b["motor_arrivals"] for b in bins])
    require(arrivals.shape == (ticks, 29) and arrivals.dtype.kind in "iu" and
            arrivals.min() >= 0 and arrivals.max() <= 256, "arrival array")
    result = replay(binary, tick, initial, arrivals, active)
    require(result["rate"] == (1.0 if active else None) and same_state(result["states"], [end]),
            "complete motor state mismatch")
    due = list(range(last_due(tick)+10, tick+ticks+1, 10)) if active else []
    require(len(result["maintenance"]) == len(due) and all(c["last_homeostasis_update"] ==
            (due[-1]*10_000 if due else clock) for c in end), "maintenance count or time")
    samples = np.asarray(result["maintenance"], np.float32).reshape(len(due), 29, 4)
    inherited = np.asarray([c["intrinsic_current"] for c in initial], np.float32)
    levels = np.vstack((inherited, samples[:, :, 0]))
    index = np.searchsorted(due, tick+np.arange(1, ticks+1), side="right")
    actual = np.asarray([b["current"] for b in bins], np.float32)
    require(np.array_equal(levels[index].view(np.uint32), actual.view(np.uint32)) and
            np.all(abs(actual) <= 25), "wrong current or timing")
    changed = np.flatnonzero((actual != np.vstack((inherited, actual[:-1]))).any(axis=1))
    require(set((tick+1+changed).tolist()) <= set(due), "change between updates")
    spikes = np.asarray(result["spikes"]).reshape(len(rows), TICKS, 29)
    require(np.array_equal(spikes.reshape(ticks, 29), [b["motor"] for b in bins]) and
            np.array_equal(spikes.sum(axis=1), [r["net"]["motor"] for r in rows]) and
            not ((arrivals == 0) & spikes.reshape(ticks, 29)).any(), "motor impulses")
    keys = [decode(s, a) for s, a in zip(spikes, arrivals.reshape(spikes.shape), strict=True)]
    for row, key in zip(rows, keys, strict=True):
        choice = [] if key is None else [key]
        require(choice == row["net"]["keys"] and row["sent"] == (choice if row["role"] == "own" else []),
                f"decoded or released choice at {row['i']}")
    own = [i for i, r in enumerate(rows) if r["role"] == "own"]
    out = dict(rate=result["rate"], ticks=ticks, motor_samples=ticks*29, spikes=int(spikes.sum()),
               own=stats(own, keys, spikes), clock_before_us=clock, clock_after_us=end[0]["last_homeostasis_update"],
               first_due=due[0] if due else None, last_due=due[-1] if due else None, maintenance=len(due),
               first_change=tick+1+int(changed[0]) if len(changed) else None, changes=len(changed),
               updated_cells=int((levels[1:] != levels[:-1]).sum()), at_limit=int((abs(levels[1:]) == 25).sum()),
               initial=inherited.tolist(), final=actual[-1].tolist(), mean=float(actual[-1].mean(dtype=np.float64)))
    return out, arrivals, result


def continuous(binary, active, initial, parts):
    """Also process the entire training sequence without deserializing at 12,336."""
    result = replay(binary, START, initial, np.concatenate([a for a, _ in parts]), active)
    for field in ("spikes", "maintenance", "states"):
        require(result[field] == [v for _, part in parts for v in part[field]], f"restart changed {field}")
    return dict(samples=len(result["spikes"])*len(PORTS), maintenance=len(result["maintenance"]),
                motor_states=len(result["states"])*len(PORTS))


def validate_rows(run, rows, test):
    """Check that the only pending input is the previous own release."""
    previous = run["previous"]
    arm = run["arm"]
    for j, r in enumerate(rows):
        i = run["first"]+j
        trial, slot = divmod(i, 17 if test else 16)
        episode = trial % (4 if test else 16)
        task = 8+episode if test else (8, 9, 9, 8)[episode % 4]
        role = ("preview" if test and slot == 0 else
                "observe" if not test and slot < 6 else "own")
        demo = (task % 2) ^ int(arm in ("crossed", "fixed_cross")) if role == "observe" else -1
        sequence = (("l", "s", "ret"), ("p", "w", "d", "ret"))[demo] if demo != -1 else ()
        external = [sequence[slot]] if slot < len(sequence) else []
        require((r["i"], r["arm"], r["trial"], r["episode"], r["slot"], r["task"], r["role"],
                 r["demo_task"], r["external"], r["executed"]) ==
                (i, arm, trial, episode, slot, task, role, demo, external, previous), f"history at {i}")
        for k, b in enumerate(r["net"]["bins"]):
            require(b["copy"] == [k == 0 and previous == [key] for key in PORTS], f"motor copy at {i}/{k}")
        previous = r["sent"]
    require(run["pending"] == previous, "pending action")


def origins(root, phase):
    """Each test starts independently. Each training half inherits the preceding checkpoint."""
    from .binding_prepare import verify as identity
    study = identity(root)
    test = phase == "tests"
    parent = study["parent"]
    require(study["rate"] == 1 and parent["tick"] == START, "wrong H124 parent")
    states = {"start": ("start.nvm", parent["sha256"], parent["last_action"], START, last_due(START))}
    for section in (("train", "tests") if test else ("train",)):
        meta = read(root/section/"meta.json")
        require(meta.get("completed") and (meta["protocol"], meta["role"], meta["study"], meta["setup"]) ==
                ("H128", section, journal.fingerprint(root/"study.json"), study["setup"]), "unsealed manifest")
        check = section == "tests"
        arms, parts, steps = (TESTS, 4, 17) if check else (TRAIN, 2, 128)
        require(len(meta["runs"]) == len(arms)*parts, "run count")
        records = []
        for i, run in enumerate(meta["runs"]):
            arm, part = arms[i//parts], i % parts
            active = not check and arm in ("aligned", "crossed")
            binary = "fast/balanced" if active else "fast/hold"
            source = arm if check else "start" if not part else arm+"8"
            old, before, previous, tick, clock = states[source]
            save = f"{section}/states/{arm}-{part}.nvm"
            require((run["first"], run["arm"], run["part"], run["count"], run["tick"], run["binary"],
                     run["old"], run["before"], run["previous"], run["save"]) ==
                    (i*steps, arm, part, steps, tick, binary, old, before, previous, save), "branch origin")
            records.append((run, active, clock))
            if not check:
                stop = tick+steps*TICKS
                states[arm+str((part+1)*8)] = (save, run["after"], run["pending"], stop,
                                              last_due(stop) if active else clock)
    return meta, records


def audit(root, dest, phase):
    output = dest/(phase+".json")
    require(not output.exists() and read(dest/"build.json") == provenance(dest), "output or build identity")
    folder = root/phase
    meta, runs = origins(root, phase)
    digest = journal.fingerprint(folder/"journal.jsonl")
    require(digest == meta["hashes"]["journal.jsonl"], "journal mismatch")
    entries = iter(journal.entries(folder))
    fan = fanout()

    @lru_cache(maxsize=256)
    def frames(image, key):
        rgb = sensor(folder, dict(image=image, sensor=key))
        return sensory_audit.features(rgb, SIDE)["gray"]

    @lru_cache(maxsize=3)
    def load(name, sha, tick):
        path = root/name
        return checkpoint(path, sha, MAGIC["shift"].encode(), tick), motors(path, sha, tick, N)

    reports, joined = [], {}
    test = phase == "tests"
    for run, active, clock in runs:
        arm, part, tick = run["arm"], run["part"], run["tick"]
        rows = [next(entries) for _ in range(run["count"])]
        validate_rows(run, rows, test)
        optical, initial = load(run["old"], run["before"], tick)
        final, end = load(run["save"], run["after"], tick+len(rows)*TICKS)
        require(initial[0]["last_homeostasis_update"] == clock*10_000, "wrong inherited maintenance time")
        sensory = verify(rows, "mixed", tick, optical, final, fan, frames)
        motor, arrivals, result = compare(dest/"motor", tick, initial, end, rows, active)
        if not test:
            if part == 0:
                start, parts = initial, []
            parts.append((arrivals, result))
            if part == 1:
                joined[arm] = continuous(dest/"motor", active, start, parts)
        reports.append(dict(arm=arm, part=part, first=run["first"], tick=tick,
                            before=run["before"], after=run["after"], motor=motor, **sensory))
        print(arm, part, sensory["planes"], sensory["fan"], motor["spikes"], motor["first_due"],
              motor["last_due"], motor["maintenance"], flush=True)
    require(next(entries, None) is None, "unattached windows")
    report = dict(protocol="H128", role=phase, switch=SWITCH, ports=PORTS, runs=reports, continuous=joined,
                  plane_order=["brightness", "on", "off"], window_order=["planes", "fan"], journal=digest,
                  windows=sum(r["count"] for r, _, _ in runs), manifest=journal.fingerprint(folder/"meta.json"),
                  training=journal.fingerprint(root/"train/meta.json"), build=journal.fingerprint(dest/"build.json"),
                  source=journal.fingerprint(Path(__file__)))
    journal.store(output, report)


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("private", type=Path)
    cli.add_argument("phase", choices=("build", "train", "tests"))
    args = cli.parse_args()
    root, dest = args.archive.resolve(), args.private.resolve()
    require(not dest.is_relative_to(root), "keep outputs outside the archive")
    memory_limit(100_000_000)
    dest.mkdir(exist_ok=True)
    if args.phase == "build":
        build(dest)
    else:
        audit(root, dest, args.phase)
