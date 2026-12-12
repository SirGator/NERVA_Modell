"""Visual motor association and transfer tests on a disposable Xfce desktop."""
import argparse
from contextlib import ExitStack, contextmanager
import json
import os
from pathlib import Path
import random
import string
import subprocess
import tempfile
import time

from observatory import journal
from observatory.live import versions
from observatory.monitor import Resources
from observatory.rig import Device, Recorder, now, request, session, snapshot

ROOT = Path(__file__).resolve().parents[1]
BINARY = ROOT / "target/release/examples/echo"
KEYS = string.ascii_lowercase


def schedule(seed, noise=False):
    rng = random.Random(seed)
    if noise:
        for _ in range(624):
            yield "practice", None
    for phase in ["practice"] * (0 if noise else 8) + ["shift", "zoom"]:
        for index in rng.sample(range(len(KEYS)), len(KEYS)):
            yield phase, index


@contextmanager
def circuit(binary, arm="plastic", *, depression=0.04, noise_seed=None, noise_steps=624,
            resume=None, save=None, save_at=312, width=None, asymmetric=False, ports=len(KEYS)):
    command = [binary]
    if asymmetric and width is None:
        raise ValueError("asymmetric inputs require a width")
    if width is not None:
        if resume:
            raise ValueError("width is a construction parameter")
        command.extend(["--asymmetric" if asymmetric else "--wide", *map(str, width)])
    elif resume:
        command.extend(["--resume", resume])
    elif save:
        command.append("--new")
    if save:
        command.extend(["--save-at", str(save_at), save])
    with subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True) as proc:
        config = dict(ports=ports, arm=arm)
        if depression != 0.04:
            config["depression"] = depression
        if noise_seed is not None:
            config.update(noise_seed=noise_seed, noise_steps=noise_steps)
        if not resume:
            print(journal.compact(config), file=proc.stdin, flush=True)

        def read():
            result = proc.stdout.readline()
            if not result:
                raise RuntimeError("model stopped")
            return json.loads(result)

        def query(before, after, port):
            data = dict(before=str(before), after=str(after), copy=port)
            print(journal.compact(data), file=proc.stdin, flush=True)
            return read()

        query.exploration = read
        try:
            yield query, proc.pid
        finally:
            proc.stdin.close()
        if proc.wait():
            raise RuntimeError("model failed")


def run(state, folder, seed, layout, *, depression=0.04, noise=False, parent=None, adapt=False, binary=BINARY):
    # All device codes, demonstration order and evaluation stay outside the model.
    table = KEYS if layout == "normal" else KEYS[::-1]
    if adapt and not parent:
        raise ValueError("adaptation needs an exploration archive")
    os.umask(0o077)
    if not (state / "machine.qcow2").is_file():
        raise ValueError("use the dedicated guest.sh lab")
    folder.mkdir(parents=True)
    (folder / "frames").mkdir()
    sources = [ROOT / "examples/echo.rs", ROOT / "examples/echo/retina.rs",
               ROOT / "echo/PLAN.md", Path(__file__), ROOT / "Cargo.lock"]
    if noise:
        sources.append(ROOT / "echo/E2.md")
    if parent:
        from . import transfer
        if noise:
            raise ValueError("transfer starts after exploration")
        sources.extend([ROOT / "echo/transfer.py", ROOT / ("echo/E4.md" if adapt else "echo/E3.md")])
    meta = dict(seed=seed, layout=layout, depression=depression, binary=journal.fingerprint(binary), revisions=versions(),
                sources={str(p.relative_to(ROOT)): journal.fingerprint(p) for p in sources},
                iso=(state / "iso.sha256").read_text().split()[0], created=time.time())
    if noise:
        meta.update(noise=True, restart_at=312)
    if adapt:
        meta.update(adapt=True, restart_at=208)
    model_file = folder / ("adapted.nvm" if adapt else "midway.nvm")
    initial = None
    trials = schedule(seed, noise)
    if parent:
        initial = folder / "trained.nvm"
        transfer.prepare(binary, parent, initial, meta)
        trials = transfer.schedule(seed, adapt)
    journal.store(folder / "meta.json", meta)
    with session(state / "qmp.sock", timeout=900) as stream, tempfile.TemporaryDirectory() as temp, \
            (folder / "actions.jsonl").open("x") as actions, (folder / "journal.jsonl").open("x") as log, \
            ExitStack() as processes:
        snapshot(stream, name="large")
        camera = Recorder(state, folder)
        device = Device(stream, lambda event: print(journal.compact(event), file=actions, flush=True))
        before, after, answer = [Path(temp) / (x + ".ppm") for x in ("a", "b", "c")]

        def take(path):
            camera.check()
            request(stream, "screendump", filename=str(path))
            return now()

        def tap(key, origin="extern"):
            device.tap([key], origin, 0.045)
            time.sleep(0.10)

        with camera.capture():
            meta["clock"] = camera.start
            journal.store(folder / "meta.json", meta)
            time.sleep(0.5)
            previous = None
            try:
                for i, (phase, index) in enumerate(trials):
                    if i == 0 or i == meta.get("restart_at"):
                        processes.close()
                        if i:
                            meta["checkpoint"] = journal.fingerprint(model_file)
                        query, pid = processes.enter_context(circuit(
                            binary, depression=depression, noise_seed=seed if noise else None,
                            save=model_file if (noise or adapt) and not i else None,
                            save_at=832 if adapt else 312, resume=model_file if i else initial))
                        resources = Resources(pid)
                    if phase != previous:
                        if parent:
                            transfer.configure(device, phase)
                        elif phase == "shift":
                            for _ in range(5):
                                tap("spc")
                        elif phase == "zoom":
                            for _ in range(3):
                                device.tap(["ctrl", "minus"])
                                time.sleep(0.25)
                        previous = phase
                        time.sleep(0.6)
                    practice = phase == "practice"
                    t = take(before)
                    exploration = {}
                    if practice and noise:
                        impulse = query.exploration()
                        exploration = dict(noise=impulse, proposed=now())
                        index = impulse["choice"]
                    copy = index if practice else None
                    stimulus = (table if practice else KEYS)[index] if index is not None else None
                    if stimulus:
                        origin = "spontaneous" if noise else "exploration"
                        tap(stimulus, origin if practice else "extern")
                    seen = take(after)
                    net = query(before, after, copy)
                    decided = now()
                    # Remove the stimulus before the answer. Keyboard drive
                    # depends only on the winner and static cable permutation.
                    if stimulus:
                        tap("backspace")
                    port = copy if practice else net["choice"]
                    sent = None if port is None else table[port]
                    if not practice and sent is not None:
                        tap(sent, "neuronal")
                    captured = take(answer)
                    if not practice and phase != "chain" and sent is not None:
                        tap("backspace")
                    if not stimulus:
                        time.sleep(0.31)
                    row = dict(i=i, pid=pid, **exploration, phase=phase, t=t, seen=seen, decided=decided, captured=captured,
                               port=port, sent=sent, expected=None if practice else stimulus, net=net,
                               system=resources.read(), sampled=now(), before=journal.save_frame(folder, before),
                               after=journal.save_frame(folder, after), answer=journal.save_frame(folder, answer))
                    print(journal.compact(row), file=log, flush=True)
                    if i % 26 == 25:
                        print(folder.name, i+1, phase, net["synapses"], flush=True)
            finally:
                device.release()
            time.sleep(1)
    hashes = {p: journal.fingerprint(folder / p)
              for p in ["journal.jsonl", "clock.jsonl", "actions.jsonl", "guest.mp4"]}
    meta.update(completed=time.time(), hashes=hashes)
    journal.store(folder / "meta.json", meta)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("state", type=Path)
    parser.add_argument("folder", type=Path)
    parser.add_argument("seed", type=int)
    parser.add_argument("layout", choices=["normal", "reverse"])
    parser.add_argument("--depression", type=float, choices=(0.04, 0.0004), default=0.04)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--noise", action="store_true", help="spontaneous motor exploration with a process restart")
    mode.add_argument("--transfer-from", type=Path, help="trusted E2b recording for E3")
    mode.add_argument("--adapt-from", type=Path, help="trusted E2b recording for E4 continued learning")
    parser.add_argument("--binary", type=Path, default=BINARY)
    args = parser.parse_args()
    run(args.state.resolve(), args.folder.resolve(), args.seed, args.layout, depression=args.depression,
        noise=args.noise, parent=args.transfer_from or args.adapt_from, adapt=bool(args.adapt_from),
        binary=args.binary.resolve())
