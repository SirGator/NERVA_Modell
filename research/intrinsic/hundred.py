"""H100. Guarded, checkpointed free exploration. Only the guest can move the lights."""
import argparse
from contextlib import contextmanager
import json
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
import time

from observatory import journal
from observatory.live import versions
from observatory.monitor import Resources
from observatory.rig import Device, Recorder, now, request, session

SIZES = (100_000, 1_000_000, 5_000_000, 10_000_000, 25_000_000, 50_000_000, 100_000_000)
SEED = 71
STEPS = 12
GIB = 2**30
NEUTRAL = "e00a0fcad96813fdc761fb5c03bd7401d5c4d6e7a845ab031b2c7dc51fd146ac"


def plan():
    return [(n, cycle) for n in SIZES for cycle in "ad"]


def sizes(binary):
    dims = json.loads(subprocess.check_output([binary, "--sizes"]))
    if (dims["cell"], dims["pending"], dims["plastic"]) != (44, 2, 20):
        raise ValueError("unexpected memory layout")
    return dims


def budget(folder, n, dims, previous):
    if n not in SIZES:
        raise ValueError("invalid study size")
    info = {q[0].rstrip(":"): int(q[1])*1024 for q in
            map(str.split, Path("/proc/meminfo").read_text().splitlines()) if len(q) == 3}
    required = n*(dims["cell"]+dims["pending"])
    # Actual packed sizes and last measured high water mark, plus working margin.
    reserve = max(required + GIB, previous + 256*2**20)
    disk = shutil.disk_usage(folder).free
    if reserve > 7*GIB or info["MemAvailable"] < reserve + 6*GIB:
        raise MemoryError("insufficient free memory for next stage")
    if disk < 2*n*dims["cell"] + 4*GIB:
        raise OSError("insufficient space for private checkpoints")
    return dict(raw_bytes=required, reserve=reserve, previous_peak=previous,
                available=info["MemAvailable"], disk=disk)


@contextmanager
def process(binary, n, old=None, save=None, *, expected_tick=24):
    command = [binary, str(n), str(SEED), old or "-", save or "-"]
    start = now()
    with subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True) as proc:
        try:
            head = json.loads(proc.stdout.readline())
            if head != dict(n=n, tick=expected_tick if old else 0, seed=SEED):
                raise ValueError("wrong network or restart")
            meta = dict(start=start, ready=now(), pid=proc.pid, header=head)

            def query(frame, previous):
                print(journal.compact(dict(frame=str(frame), feedback=previous)), file=proc.stdin, flush=True)
                return json.loads(proc.stdout.readline())

            yield meta, query
            meta["saving"] = now()
            proc.stdin.close()
            _, status, usage = os.wait4(proc.pid, 0)
            proc.returncode = os.waitstatus_to_exitcode(status)
            if proc.returncode:
                raise RuntimeError(f"model exited with {proc.returncode}")
            meta.update(finished=now(), peak=usage.ru_maxrss*1024,
                        user_s=usage.ru_utime, system_s=usage.ru_stime, faults=usage.ru_majflt)
            if save:
                meta["bytes"] = save.stat().st_size
        except BaseException:
            if proc.poll() is None:
                proc.terminate()
            raise


def run(state, folder, binary):
    os.umask(0o077)
    app = Path(__file__).parent
    files = ("hundred.py", "H100.md", "guest.py", "build.sh", "../examples/hundred.rs",
             "../examples/hundred/plastic.rs", "../examples/hundred/checkpoint.rs")
    sources = {f: journal.fingerprint(app/f) for f in files}
    if (state/"explore.sha256").read_text() != "".join(f"{sources[f]}  {f}\n" for f in ("build.sh", "guest.py")):
        raise ValueError("board changed")
    folder.mkdir(parents=True)
    (folder/"frames").mkdir()
    (folder/"states").mkdir()
    meta = dict(protocol="H100", steps=STEPS, plan=plan(), seed=SEED, dims=sizes(binary),
                binary=journal.fingerprint(binary), created=time.time(), revisions=versions(),
                iso=(state/"iso.sha256").read_text().split()[0], sources=sources, runs=[])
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
            time.sleep(.8)
            device.move(32500, 32500, "extern", True)
            time.sleep(.5)
            peak = 0
            for trial, (n, cycle) in enumerate(plan()):
                entry = dict(trial=trial, cells=n, cycle=cycle, budget=budget(folder, n, meta["dims"], peak), parts=[])
                meta["runs"].append(entry)
                journal.store(folder/"meta.json", meta)
                device.tap(["f1" if cycle == "a" else "f2"])
                time.sleep(.5)
                capture()
                if journal.save_frame(folder, path) != NEUTRAL:
                    raise ValueError("unexpected starting desktop")
                previous, old = [], None
                for part in range(2):
                    dest = folder/"states"/f"{trial}-{part}.nvm"
                    with process(binary, n, old, dest) as (info, query):
                        sample = Resources(info["pid"])
                        if not part:
                            device.log(dict(t=now(), origin="extern", type="handover", values=[trial]))
                        for slot in range(part*6, part*6+6):
                            t = capture()
                            net = query(path, previous)
                            decided = now()
                            sent = net["keys"]
                            if sent not in ([], ["a"], ["d"]) or net["neurons"] != n+260:
                                raise ValueError("invalid physical output or population")
                            if sent:
                                device.tap(sent, "neuronal", .045)
                            row = dict(i=trial*STEPS+slot, trial=trial, slot=slot, seed=SEED, cells=n,
                                       cycle=cycle, image=journal.save_frame(folder, path), t=t, decided=decided,
                                       executed=previous, sent=sent, motor=net["motor"], net=net, system=sample.read())
                            previous = sent
                            time.sleep(.15)
                            if slot == STEPS-1:
                                row["final_t"] = capture()
                                row["final_image"] = journal.save_frame(folder, path)
                            print(journal.compact(row), file=log, flush=True)
                    entry["parts"].append(info)
                    peak = max(peak, info["peak"])
                    old = dest
                    journal.store(folder/"meta.json", meta)
                    print(trial, n, cycle, part, info["peak"], info["bytes"], flush=True)
                time.sleep(.45)
            time.sleep(.75)
    meta.update(completed=time.time(), hashes={f: journal.fingerprint(folder/f)
                for f in ("actions.jsonl", "journal.jsonl", "clock.jsonl", "guest.mp4")})
    journal.store(folder/"meta.json", meta)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("state", type=Path)
    parser.add_argument("folder", type=Path)
    parser.add_argument("binary", type=Path)
    args = parser.parse_args()
    run(args.state.resolve(), args.folder.resolve(), args.binary.resolve())
