"""H135. Independently validate sealed recordings and replay every network state."""
import argparse
from hashlib import sha256
import os
from pathlib import Path
import struct

import numpy as np

from observatory import journal
from .audit import require
from .binding_audit import report, verify_run
from . import phase_prepare as prep, local_build as build, long_audit as history, terminal_audit as k
from .regulate_audit import trace
from .terminal_audit import N, read
from .local_study import SOURCES, TRAIN, TEST
from . import route_audit as ref
from .phase_build import MAGIC as PRIOR

def check_net(row, tick, previous, ever, fixed):
    net = row["net"]
    obs = net["local"]
    active = row["arm"].startswith("coupled")
    require(active == obs["coupled"] and (not fixed or obs["up"] == obs["down"] == 0), "condition")
    for j, b in enumerate(net["bins"]):
        expected = [int(active and 1 <= j <= 8 and p in obs["fired"]) for p in range(29)]
        require(b["relay"] == expected, "motor delay or coupling")
    return ref.check_net(row, tick, previous, ever, fixed, shape=build.SHAPE, relay=True)


def state(root, path, digest, profile, tick, pending):
    file = root/path
    with file.open("rb") as stream:
        magic, size = struct.unpack("<8sI", stream.read(12))
        require(magic.decode() == (PRIOR if tick == build.START else build.MAGIC)[profile] and size <= 32*2**20 and
                file.stat().st_size == 20+size+44*N and journal.fingerprint(file) == digest, "state integrity")
        stream.seek(12+size)
        cells = np.frombuffer(stream.read(44*N), dtype="<u4").reshape(N, 11)
    core = [int(np.count_nonzero(c[:, 4] == tick)) for c in np.split(cells, 8)]
    return dict(sha256=digest, tick=tick, last_action=pending, core=core,
                ever=int(np.count_nonzero(cells[:, 5])), weights=sha256(cells[:, 6:10].tobytes()).hexdigest())


def audit(root, phase, quick):
    folder, source = root/phase, Path(__file__).parent
    study, meta = build.verify(root), read(folder/"meta.json")
    test = phase == "tests"
    iso, bands, masks, camera_setup = prep.setup(root.parent/"H131")
    require(meta.get("completed") and (meta["protocol"], meta["role"], meta["iso"]) == ("H135", phase, iso)
            and sorted(meta["devices"]) == k.DEVICES and meta["setup"] == study["setup"] and
            meta["study"] == journal.fingerprint(root/"study.json"), "provenance")
    require(meta["sources"] == {p: journal.fingerprint(source/p) for p in SOURCES}
            and meta["hashes"] == {p: journal.fingerprint(folder/p) for p in
                                   ("guest.mp4", "journal.jsonl", "clock.jsonl", "actions.jsonl")}, "sources")
    rows = history.checked_lines(folder/"journal.jsonl", meta["hashes"]["journal.jsonl"])
    require(len(rows) == (272 if test else 256), "number of windows")
    start = study["parent"]
    record = state(root, "start.nvm", start["sha256"], "poisson", build.START, start["last_action"])
    require(record == start, "initial state")
    states = {"start.nvm": record}
    if test:
        prior = read(root/"train/audit-quick.json")
        require(prior["manifest_sha256"] == journal.fingerprint(root/"train/meta.json"), "training archive")
        states.update(prior["endpoints"])
        refs = [set(line) for line in prior["demo_line_hashes"]]
    else:
        refs = k.demos(folder, [dict(r, task=r["demo_task"]) for r in rows if r["role"] == "observe"])
    events = k.Events(folder, meta["clock"])
    arms = TEST if test else TRAIN
    last, peak = meta["clock"], 0
    endpoints, currents = {}, {}
    parts, count = (4, 17) if test else (2, 64)
    require(len(meta["runs"]) == len(arms)*parts, "run count")
    for j, run in enumerate(meta["runs"]):
        arm, part = arms[j//parts], j % parts
        profile = TRAIN[j//8] if test else arm
        binary = profile + ("/hold" if test else "/balanced")
        old = "start.nvm"
        if test:
            old = f"train/states/{profile}-{(j//4)%2}.nvm"
        elif part == 1:
            old = f"train/states/{arm}-0.nvm"
        save = f"{phase}/states/{arm}-{part}.nvm"
        start = states[old]
        require((run["first"], run["arm"], run["part"], run["binary"], run["count"], run["old"],
                 run["before"], run["save"], run["tick"], run["previous"]) ==
                (j*count, arm, part, binary, count, old, start["sha256"], save, start["tick"], start["last_action"]),
                f"branch {j}")
        end = state(root, save, run["after"], profile, run["tick"]+32*count, run["pending"])
        batch = rows[j*count:(j+1)*count]
        last, peak = verify_run(folder, run, start, end, batch, events, last, peak,
                                lessons=8, questions=(8, 9, 12, 13), check_net=check_net)
        currents[save] = trace(root, run, start, end, batch, test)
        states[save] = endpoints[save] = end
    events.finish()
    require(set(endpoints) == {str(p.relative_to(root)) for p in (folder/"states").iterdir()}, "unattached state")
    screens = k.images(folder, rows, bands)
    require(screens["matching_task_band"] == len(rows), "document not visible throughout")
    camera = k.camera(folder, meta["clock"], rows[0]["t"], rows[-1]["captured"], (r["decided"] for r in rows))
    groups = {arm: report(folder, [r for r in rows if r["arm"] == arm], refs, masks) for arm in arms}
    out = dict(protocol="H135", currents=currents, role=phase, manifest_sha256=journal.fingerprint(folder/"meta.json"),
               endpoints=endpoints, peak_acquisition=peak, camera=camera, historical_setup=camera_setup, screens=screens,
               arms=groups, demo_line_hashes=[sorted(v) for v in refs], windows=len(rows),
               trials=len(rows)//(17 if test else 16), primary=sum(v["primary"] for v in groups.values()), replayed=False)
    print("verified", phase, len(rows), out["primary"], "/", out["trials"], flush=True)
    if not quick:
        out["peak"] = k.replay(root, phase, study, meta, rows)
        out["replayed"] = True
    journal.store(folder/("audit-quick.json" if quick else "audit.json"), out)


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("phase", choices=("train", "tests"))
    cli.add_argument("--quick", action="store_true")
    args = cli.parse_args()
    audit(args.archive.resolve(), args.phase, args.quick)
