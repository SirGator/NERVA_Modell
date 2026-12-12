"""H144. Frozen motor-only checks on H141 and the new student in H145."""
import argparse
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
from tempfile import TemporaryDirectory

import numpy as np
from observatory import journal
from .audit import require
from . import local_motor as m, trace_study, trace_replay
from .long_audit import checked_lines
from .terminal_audit import PORTS, read

NAME = "tail_motor"
SOURCE = m.ROOT/"examples"/(NAME+".rs")
PROFILES = ("fast", "slow", "charge", "open")
Q = 65536


def receipt(dest):
    return {f.name: journal.fingerprint(f) for f in
            (SOURCE, m.ROOT/"Cargo.lock", m.ROOT/"Cargo.toml", dest/NAME)}


def verified(dest):
    require(read(dest/"build.json") == receipt(dest), "motor executable changed")
    return dest/NAME


def build(dest):
    dest.mkdir(parents=True, exist_ok=True)
    if (dest/"build.json").exists():
        return verified(dest)
    target = Path(os.environ.get("CARGO_TARGET_DIR", dest/"target")).resolve()
    with TemporaryDirectory(dir=dest) as tmp:
        work = Path(tmp)
        manifest = (m.ROOT/"Cargo.toml").read_text()
        for path in ("../../NERVA", "../Modell", "../nerva-qemu"):
            manifest = m.change(manifest, json.dumps(path), json.dumps(str((m.ROOT/path).resolve()), ensure_ascii=False))
        (work/"Cargo.toml").write_text(manifest)
        shutil.copyfile(m.ROOT/"Cargo.lock", work/"Cargo.lock")
        (work/"examples").mkdir()
        shutil.copyfile(SOURCE, work/"examples"/SOURCE.name)
        for task in ("test", "build"):
            subprocess.run(["cargo", task, "--offline", "--release", "--locked", "-j2", "--example", NAME],
                           env=dict(os.environ, CARGO_TARGET_DIR=str(target), RUST_TEST_THREADS="2"),
                           cwd=work, check=True)
        shutil.copy2(target/"release/examples"/NAME, dest)
    journal.store(dest/"build.json", receipt(dest))
    return verified(dest)


def header(path, digest):
    require(journal.fingerprint(path) == digest, "state digest")
    with path.open("rb") as stream:
        magic, size = struct.unpack("<8sI", stream.read(12))
        require(magic[:2] == b"NV" and 0 < size < 32*2**20 and
                path.stat().st_size == 20+size+44*m.N, "state format")
        h = json.loads(stream.read(size))
    require((h["n"], h["seed"]) == (m.N, 71), "network")
    return dict(tick=h["tick"], motor=h["motor"], tail=h.get("tail", [0]*len(PORTS)))


def advance(charge, copied, fired, profile):
    require(profile in PROFILES and 0 <= charge <= Q, "bad charge")
    used = 0 if copied and profile != "open" else charge
    return used, Q if fired else used*(56 if profile == "fast" else 63)//64


def simulate(start, exe, rows, profile):
    windows = []
    for r in rows:
        net = r["net"]
        bins = net["bins"]
        copy = [r["executed"] == [key] for key in PORTS]
        require(all(b["copy"] == [j == 0 and c for c in copy] for j,b in enumerate(bins)), "copy history")
        windows.append(dict(arrivals=m.matrix(bins, "motor_arrivals", 256).tolist(),
                            copy=copy, fired=net["local"]["fired"]))
    payload = dict(**start, profile=profile, windows=windows)
    out = json.loads(subprocess.check_output([exe], input=journal.compact(payload).encode()))
    charge, keys = start["tail"].copy(), []
    for step, win in zip(windows, out["windows"], strict=True):
        spikes = m.matrix(win, "motor", 1)
        keys.append(m.decode(spikes, np.asarray(step["arrivals"])))
        for j, b in enumerate(win):
            for p, q in enumerate(charge):
                if profile == "reference":
                    expected = int(1 <= j <= 8 and p in step["fired"])
                else:
                    expected, charge[p] = advance(q, j == 0 and step["copy"][p],
                                                  j == 0 and p in step["fired"], profile)
                require(b["relay"][p] == expected, "projection timing")
    require(charge == out["tail"] and out["tick"] == start["tick"]+32*len(rows), "motor clock or charge")
    return out, keys


def check(start, end, exe, rows, profile):
    out, keys = simulate(start, exe, rows, profile)
    for r, ticks, key in zip(rows, out.pop("windows"), keys, strict=True):
        net = r["net"]
        require(net["keys"] == ([] if key is None else [key])
                and m.matrix(ticks, "motor", 1).sum(axis=0).tolist() == net["motor"], "choice or count")
        for a,b in zip(net["bins"], ticks, strict=True):
            require(all(m.same_state(a[k],b[k]) for k in ("current","motor","relay")), "tick mismatch")
    require(m.same_state(out, end), "motor end state")
    return dict(keys=keys, tail=out["tail"], ticks=32*len(rows),
                spikes=sum(sum(r["net"]["motor"]) for r in rows))


def predict(root, dest):
    study = trace_study.verify(root)
    folder = root/"tests"
    meta, audit = (read(folder/f) for f in ("meta.json","audit.json"))
    digest = journal.fingerprint(folder/"meta.json")
    require(meta["completed"] and audit["replayed"] and digest == audit["manifest_sha256"]
            and meta["study"] == journal.fingerprint(root/"study.json"), "H141 seal")
    rows = checked_lines(folder/"journal.jsonl", meta["hashes"]["journal.jsonl"])
    require(len(rows) == 324 and not (dest/"predictions.json").exists(), "length or stale output")
    start = header(root/"start.nvm", study["parent"]["sha256"])
    exe = build(dest)
    trials = []
    for run, condition in zip(meta["runs"], trace_study.schedule(), strict=True):
        arm, _, i, _, cue = condition
        batch = rows[i*6:i*6+6]
        trace_replay.validate(study, run, batch, condition)
        end = header(root/run["save"], run["after"])
        actual = check(start, end, exe, batch, "reference")
        trials.append(dict(arm=arm, trial=i, cue=cue, reference=actual))
    print("reference windows", len(rows), flush=True)
    for profile in PROFILES:
        for i, t in enumerate(trials):
            batch = rows[i*6:i*6+6]
            out, keys = simulate(start, exe, batch, profile)
            stop = next((j+1 for j in range(2,6) if keys[j] != t["reference"]["keys"][j]),6)
            t[profile] = dict(keys=keys[:stop], spikes=[[b["motor"] for b in win] for win in out["windows"][:stop]])
        for arm in trace_study.ARMS:
            subset = [t for t in trials if t["arm"] == arm]
            require(len(subset) == 27 and subset[-1]["cue"] == [], "alphabet")
            pairs = [(t["cue"][0], t[profile]["keys"][2]) for t in subset[:-1]]
            print(profile, arm, [(x,y) for x,y in pairs if y], "empty", subset[-1][profile]["keys"][2], flush=True)
    journal.store(dest/"predictions.json", dict(manifest=digest, source=journal.fingerprint(Path(__file__)),
                  build=receipt(dest), plan=journal.fingerprint(Path(__file__).with_name("H144.md")), trials=trials))


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("target", type=Path)
    args = cli.parse_args()
    require(not args.target.resolve().is_relative_to(args.archive.resolve()), "private target")
    predict(args.archive.resolve(), args.target.resolve())
