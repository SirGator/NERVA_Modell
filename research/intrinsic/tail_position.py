"""H147. Test translation sensitivity of the late H146 difference, with no guest."""
import argparse
from hashlib import sha256
import os
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from observatory import journal
from .audit import require
from .hundred import budget, process, sizes
from .hundred_controls import memory_limit
from .letter_optics import sensor
from .long_audit import checked_lines
from . import tail_build as build, tail_motor as motor, tail_replay as replay, terminal_audit as k

OFFSETS = (0, 1, 2, 4, 8, 16, 32, 64)
P = k.PORTS.index("backspace")


def translate(frame, dx):
    require(dx in OFFSETS and frame.shape == (800,1280,3), "position")
    result = frame.copy()
    old = frame[85:125,1:800]
    new = result[85:125,1:800]
    require(np.all(old[:,-64:] == old[:,-1:]), "right margin")
    if dx:
        new[:,dx:] = old[:,:-dx]
        new[:,:dx] = old[:,-1:]
    require(np.array_equal(new[:,dx:],old[:,:old.shape[1]-dx]) and
            np.count_nonzero(result != frame) == np.count_nonzero(new != old), "outside document")
    return result


def trial(root, tmp, binary, dims, state, frames, first, dx, peak, ref):
    ppm, end = tmp/"screen.ppm", tmp/"end.nvm"
    images = [translate(f,dx) for f in frames]
    require(np.array_equal(images[0], images[2]) and
            np.array_equal(images[1].astype(int)-images[0], frames[1].astype(int)-frames[0]), "changed transitions")
    guard = budget(tmp, k.N, dims, peak)
    rows = []
    with process(binary,k.N,root/"start.nvm",end,expected_tick=build.START) as (info,query):
        for slot in range(6):
            if slot < 3:
                ppm.write_bytes(b"P6\n1280 800\n255\n"+images[slot].tobytes())
            prior = first["executed"] if slot == 0 else []
            rows.append(dict(executed=prior,net=query(ppm,prior)))
    require(info["peak"] < guard["reserve"], "resources")
    digest = journal.fingerprint(end)
    result = motor.check(state[0],motor.header(end,digest),state[1],rows,"slow")
    end.unlink()
    if not dx:
        require(digest == ref["end"] and result["keys"][2:] == ref["intact"], "H146 not reproduced")
    cell = rows[4]["net"]
    return dict(dx=dx, peak=info["peak"], endpoint=digest, keys=result["keys"],
                images=[sha256(im.tobytes()).hexdigest() for im in images],
                local=[r["net"]["local"]["fired"] for r in rows],
                count=cell["motor"][P], hits=[i for i,b in enumerate(cell["bins"]) if b["motor"][P]],
                arrivals=[b["motor_arrivals"][P] for b in cell["bins"]],
                charge=[b["relay"][P] for b in cell["bins"]])


def run(root, archive, reference, tmp):
    study = build.verify(root)
    folder = root.parent/"H141/tests"
    meta = k.read(folder/"meta.json")
    rows = checked_lines(folder/"journal.jsonl", meta["hashes"]["journal.jsonl"])
    ref = k.read(reference)
    binary = root/build.program("slow")
    require(ref["protocol"] == "H146" and ref["reference"] == study["reference"]
            and ref["model"] == journal.fingerprint(binary), "reference")
    state = replay.motor_origin(root, study, archive)
    dims, peak = sizes(binary), 0
    results = {}
    for arm, index in (("damped",7),("quiet",34)):
        first = rows[6*index]
        require(first["cue"] == ["h"] and first["arm"] == arm, "case")
        frames = [sensor(folder,r) for r in rows[6*index:6*index+3]]
        items = []
        for dx in OFFSETS:
            data = trial(root,tmp,binary,dims,state,frames,first,dx,peak,ref["outcomes"][arm][7])
            peak = max(peak, data["peak"])
            print(arm,dx,data["keys"],data["hits"],flush=True)
            items.append(data)
        results[arm] = items
    return dict(protocol="H147", source=journal.fingerprint(Path(__file__)),
                plan=journal.fingerprint(Path(__file__).with_name("H147.md")),
                reference=journal.fingerprint(reference), peak=peak, results=results)


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("archive","motors","reference","output"):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    root, output = args.archive.resolve(), args.output.resolve()
    require(not output.exists() and not output.is_relative_to(root)
            and not output.is_relative_to(root.parent/"H141"), "private output")
    memory_limit(100_000_000)
    with TemporaryDirectory(dir=output.parent) as tmp:
        journal.store(output, run(root, args.motors.resolve(), args.reference.resolve(), Path(tmp)))
