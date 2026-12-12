"""I02. Passive visual exposure and free physical choice in one neural lifetime."""
import argparse
from itertools import product
import os
from pathlib import Path
import random
from tempfile import TemporaryDirectory
import time

from observatory import journal
from observatory.live import versions
from observatory.monitor import Resources
from observatory.rig import Device, Recorder, now, request, session

from . import run as i01

SEEDS = (71, 73, 79, 83)
CELLS = 128
GAPS = (1, 9)
REPEAT = 12
FREE = 12
PROBE = 2
STEPS = 11 + REPEAT + PROBE + FREE
PERIOD = .16


def plan():
    rng = random.Random(1904)
    blocks = list(product(SEEDS, (False, True), "ad", GAPS))
    rng.shuffle(blocks)
    return [(*block, key) for block in blocks for key in rng.sample("ad", 2)]


def stages(seed, exposure, gap, probe):
    if gap not in GAPS or exposure not in ("a", "d") or probe not in ("a", "d"):
        raise ValueError("invalid exposure")
    # A reset and one lab tap show the indicated position. The model
    # never receives lab key copies, mode names or trial counters.
    def cue(key):
        return ("f1" if key == "a" else "f2", key)

    return (("lead", 11-gap, ("f1",)), ("repeat", REPEAT, cue(exposure)),
            ("gap", gap, ("f1",)), ("probe", PROBE, cue(probe)),
            ("free", FREE, ("f"+str(1+SEEDS.index(seed)),)))


def settings(seed, field):
    config = i01.settings("hippo", seed, CELLS)
    return dict(config, neuromodulation=field)


def run(state, folder):
    os.umask(0o077)
    app = Path(__file__).parent
    files = ("build.sh", "guest.py", "I02.md", "run.py", "habituation.py",
             "../examples/observe.rs", "../examples/observe/protocol.rs")
    sources = {f: journal.fingerprint(app/f) for f in files}
    if (state/"explore.sha256").read_text() != "".join(
            f"{sources[k]}  {k}\n" for k in ("build.sh", "guest.py")):
        raise ValueError("the I01 board must be unchanged")
    folder.mkdir(parents=True)
    for name in ("frames", "net", "states"):
        (folder/name).mkdir()
    meta = dict(protocol="I02", seed=1904, steps=STEPS, period=PERIOD, plan=plan(),
                created=time.time(), revisions=versions(), binary=journal.fingerprint(),
                iso=(state/"iso.sha256").read_text().split()[0], sources=sources)
    journal.store(folder/"meta.json", meta)
    with session(state/"qmp.sock", timeout=900) as stream, TemporaryDirectory() as tmp, \
            (folder/"actions.jsonl").open("x") as actions, (folder/"journal.jsonl").open("x") as log:
        camera = Recorder(state, folder)
        device = Device(stream, lambda e: print(journal.compact(e), file=actions, flush=True))
        path = Path(tmp)/"screen.ppm"

        def capture():
            camera.check()
            request(stream, "screendump", filename=str(path))
            return now()

        def mark(kind, value):
            device.log(dict(t=now(), type=kind, origin="extern", values=[value]))

        with camera.capture():
            meta["clock"] = camera.start
            journal.store(folder/"meta.json", meta)
            time.sleep(.8)
            device.move(32500, 32500, "extern", True)
            time.sleep(.5)
            for trial, (seed, field, exposure, gap, probe) in enumerate(plan()):
                mark("trial", trial)
                stem = folder/"states"/str(trial)
                config = settings(seed, field)
                cycle = "ad"[SEEDS.index(seed) % 2]
                with journal.process(config, save_model=stem.with_suffix(".nvm")) as (header, query, pid):
                    journal.store(stem.with_suffix(".json.gz"), dict(header=header, config=config))
                    sample = Resources(pid)
                    previous, slot = [], 0
                    for phase, count, lab_keys in stages(seed, exposure, gap, probe):
                        mark("stage", phase)
                        for key in lab_keys:
                            device.tap([key])
                            time.sleep(.16)
                        time.sleep(.15)
                        if phase == "free":
                            mark("handover", trial)
                        for _ in range(count):
                            i = trial*STEPS+slot
                            t = capture()
                            net = query(dict(frame=str(path), feedback=previous))
                            decided = now()
                            if net["identical"] is not True:
                                raise ValueError("observer changed the simulated step")
                            if net["keys"] not in ([], ["a"], ["d"]) or ("chemical" in net) != field:
                                raise ValueError("observer configuration or motor mismatch")
                            sent = net["keys"] if phase == "free" else []
                            if sent:
                                device.tap(sent, "neuronal", .045)
                            key = journal.save_frame(folder, path)
                            row = dict(i=i, trial=trial, slot=slot, seed=seed, cells=CELLS, field=field,
                                       exposure=exposure, gap=gap, probe=probe, cycle=cycle, phase=phase,
                                       image=key, t=t, decided=decided, executed=previous,
                                       proposed=net["keys"], sent=sent, motor=net["motor"], system=sample.read())
                            journal.store(folder/"net"/f"{i}.json.gz", net)
                            previous = sent
                            time.sleep(max(.075 if sent else .02, PERIOD-(now()-t)/1e6))
                            if slot == STEPS-1:
                                row["final_t"] = capture()
                                row["final_image"] = journal.save_frame(folder, path)
                            print(journal.compact(row), file=log, flush=True)
                            slot += 1
                print(trial, seed, field, exposure, gap, probe, flush=True)
                time.sleep(.45)
            time.sleep(.75)
    meta.update(completed=time.time(), hashes={f: journal.fingerprint(folder/f)
                for f in ("actions.jsonl", "journal.jsonl", "clock.jsonl", "guest.mp4")})
    journal.store(folder/"meta.json", meta)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("state", type=Path)
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    run(args.state.resolve(), args.folder.resolve())
