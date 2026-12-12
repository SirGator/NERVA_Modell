"""I01. Live, unprompted exploration with a physically controlled Debian guest."""
import argparse
from contextlib import nullcontext
import os
from pathlib import Path
import random
from tempfile import TemporaryDirectory
import time

from observatory import journal
from observatory.live import versions
from observatory.monitor import Resources
from observatory.rig import Device, Recorder, now, request, session

STEPS = 64
ARMS = ("frozen", "pair", "rate", "hippo")
SEEDS = (71, 73)
SIZES = (128, 256)
PERIOD = .17


def plan():
    groups = [(arm, seed, n) for arm in ARMS for seed in SEEDS for n in SIZES]
    groups.extend(("random", seed, 0) for seed in SEEDS)
    trials = [(*g, cycle) for g in groups for cycle in ("a", "d")]
    random.Random(1903).shuffle(trials)
    return trials


def settings(arm, seed, cells):
    if arm not in ARMS:
        raise ValueError("expected a neural arm")
    return dict(seed=seed, cells=cells, resolution=16, coding="poisson", rgb=False, keyboard="ad",
                plastic=arm != "frozen", feedback=True, fanout=4, distributed=True, verify=True,
                architecture="hippocampal" if arm == "hippo" else "cortical", pair_stdp=True,
                motor_scale=8/102, rate_correction=arm != "pair")


def reset_key(seed, cycle):
    return "f"+str(1+2*SEEDS.index(seed)+("a", "d").index(cycle))


def run(state, folder):
    os.umask(0o077)
    app = Path(__file__).parent
    for line in (state/"explore.sha256").read_text().splitlines():
        digest, name = line.split()
        if journal.fingerprint(app/name) != digest:
            raise ValueError("guest build mismatch")
    folder.mkdir(parents=True)
    for name in ("frames", "net", "states"):
        (folder/name).mkdir()
    meta = dict(protocol="I01", seed=1903, steps=STEPS, period=PERIOD, plan=plan(),
                created=time.time(), revisions=versions(), binary=journal.fingerprint(),
                iso=(state/"iso.sha256").read_text().split()[0],
                sources={f: journal.fingerprint(app/f) for f in ("run.py", "guest.py", "build.sh", "I01.md")})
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

        with camera.capture():
            meta["clock"] = camera.start
            journal.store(folder/"meta.json", meta)
            time.sleep(.8)
            device.move(32500, 32500, "extern", True)
            time.sleep(.5)
            for trial, (arm, seed, cells, cycle) in enumerate(plan()):
                device.tap([reset_key(seed, cycle)])
                time.sleep(.45)
                rng = random.Random(seed+8100)
                stem = folder/"states"/str(trial)
                random_control = arm == "random"
                config = None if random_control else settings(arm, seed, cells)
                process = (nullcontext((None, None, None)) if random_control else
                           journal.process(config, save_model=stem.with_suffix(".nvm")))
                with process as (header, query, pid):
                    if header is not None:
                        journal.store(stem.with_suffix(".json.gz"), dict(header=header, config=config))
                        sample = Resources(pid)
                    previous = []
                    device.log(dict(t=now(), type="handover", origin="extern", values=[trial]))
                    for slot in range(STEPS):
                        i = trial*STEPS+slot
                        t = capture()
                        if random_control:
                            sent, net = [rng.choice(("a", "d"))], None
                        else:
                            net = query(dict(frame=str(path), feedback=previous))
                            sent = net["keys"]
                            if net["identical"] is not True:
                                raise ValueError("observer changed the simulated step")
                        decided = now()
                        if sent not in ([], ["a"], ["d"]):
                            raise ValueError("invalid physical output")
                        if sent:
                            device.tap(sent, "random" if random_control else "neuronal", .045)
                        key = journal.save_frame(folder, path)
                        row = dict(i=i, trial=trial, slot=slot, arm=arm, seed=seed, cells=cells,
                                   cycle=cycle, image=key, t=t, decided=decided, executed=previous,
                                   sent=sent, motor=None if net is None else net["motor"])
                        if net is not None:
                            row["system"] = sample.read()
                            journal.store(folder/"net"/f"{i}.json.gz", net)
                        previous = sent
                        time.sleep(max(.075 if sent else .02, PERIOD-(now()-t)/1e6))
                        if slot == STEPS-1:
                            row["final_t"] = capture()
                            row["final_image"] = journal.save_frame(folder, path)
                        print(journal.compact(row), file=log, flush=True)
                print(trial, arm, seed, cells, cycle, flush=True)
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
