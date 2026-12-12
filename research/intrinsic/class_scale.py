"""H101. Transfer a real H100 checkpoint through a classroom and two isolated file tasks."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import time
from typing import NamedTuple

from observatory import classroom, instruction, journal, partner
from observatory.monitor import Resources
from observatory.rig import Device, Recorder, now, request, session, snapshot

from . import hundred


TRIALS = {0: 100_000, 12: 100_000_000}
TASKS = {"equal": "Write four letters with equal numbers of each kind",
         "same": "Write four letters of the same kind"}
SPACING_US = 1_800_000
SEED = 71


class Fork(NamedTuple):
    trial: int
    teaching: str
    task: str | None = None

    @property
    def name(self):
        prefix = f"{self.trial}-{self.teaching}"
        return f"blind-{prefix}-{self.task}" if self.task else f"teach-{prefix}"

    @property
    def parent(self):
        return Fork(self.trial, self.teaching).name

    @property
    def cells(self):
        return TRIALS[self.trial]

    @property
    def tick(self):
        return 112 if self.task else 48

    @property
    def steps(self):
        return 6 if self.task else 16


CLASSES = tuple(Fork(t, mode) for t in TRIALS for mode in ("correct", "demo"))
BLIND = tuple(f._replace(task=task) for f in CLASSES for task in TASKS)
PLAN = CLASSES + BLIND


def read(path):
    return json.loads(path.read_text())


def guard_history(folder, meta, fork):
    """Select the matching parent, including its last physical echo outside the NVM."""
    path = folder / "journal.jsonl"
    if journal.fingerprint(path) != meta["hashes"][path.name]:
        raise ValueError("parent journal changed")
    with path.open() as stream:
        rows = [r for r in map(json.loads, stream) if r["trial"] == fork.trial]
    if fork.task:
        if (meta["name"] != fork.parent or meta["teaching"] != fork.teaching or meta["task"] is not None
                or meta["protocol"] not in ("H101", "H102") or not meta.get("completed")):
            raise ValueError("wrong classroom parent")
        old, count = folder / "model.nvm", 16
    else:
        if (meta["protocol"] != "H100" or not meta.get("completed") or
                meta["plan"][fork.trial] != [fork.cells, "a"] or any(r["cycle"] != "a" for r in rows)):
            raise ValueError("wrong H100 branch")
        old, count = folder / "states" / f"{fork.trial}-1.nvm", 12
    if len(rows) != count:
        raise ValueError("incomplete parent")
    for slot, r in enumerate(rows):
        if (r["slot"] != slot or r["seed"] != SEED or r["cells"] != fork.cells
                or r["sent"] not in ([], ["a"], ["d"]) or r["sent"] != r["net"]["keys"]
                or r["net"]["end"] != (fork.tick - 4*(count-slot-1))*10_000
                or slot and r["executed"] != rows[slot-1]["sent"]):
            raise ValueError("parent slot or pending feedback differs")
    if fork.task and journal.fingerprint(old) != meta["hashes"]["model.nvm"]:
        raise ValueError("classroom state changed")
    return old, rows[-1]["sent"]


def room_config(fork, state, port):
    args = argparse.Namespace(social="interactive", teaching=fork.teaching, mode="tap",
                              steps=fork.steps, act_every=1, min_reply_ms=1200,
                              partner_model=partner.MODEL, partner_port=port, resume=None,
                              apps=None, task=None, glyph_session=None, checkpoint=None)
    return args, classroom.configuration(args, state, {"keyboard": "ad"})


def observations(fork, folder, path, camera, sample, device, query, previous, log, *, attenuate=False):
    """No teaching text, task identifier or scoring function enters query()."""
    def capture():
        camera.check()
        request(device.stream, "screendump", filename=str(path))
        return now()

    for slot in range(fork.steps):
        t = capture()
        model_input = path
        if attenuate:
            from .exposure import filter_frame
            model_input = path.with_name("sensor.ppm")
            filter_frame(path, model_input)
        net = query(model_input, previous)
        decided = now()
        sent = net["keys"]
        start = (fork.tick + 4*slot)*10_000
        if (sent not in ([], ["a"], ["d"]) or net["neurons"] != fork.cells+260
                or len(net["bins"]) != 4 or net["start"] != start+1 or net["end"] != start+40_000):
            raise ValueError("unexpected H100 output, time or population")
        if sent:
            device.tap(sent, "neuronal", .045)
        released = now()
        row = dict(i=slot, slot=slot, **fork._asdict(), cells=fork.cells, seed=SEED, t=t,
                   image=journal.save_frame(folder, path), decided=decided, released=released,
                   executed=previous, sent=sent, motor=net["motor"], net=net, system=sample.read())
        if attenuate:
            row["sensor"] = journal.save_frame(folder, model_input)
        previous = sent
        if slot+1 == fork.steps:
            # Final evidence is outside the sensory sequence. Leave time for the last reply.
            time.sleep(1 if fork.task else 3)
            row["final_t"] = capture()
            row["final_image"] = journal.save_frame(folder, path)
        print(journal.compact(row), file=log, flush=True)
        if slot+1 < fork.steps:
            # The guest receives a full reply interval even after slow model calls.
            due = max(t+SPACING_US, released+(150_000 if fork.task else SPACING_US))
            time.sleep(max(0, due-now())/1e6)
    return previous


def record(fork, folder, state, binary, old, meta, panel, reference, port):
    folder.mkdir()
    (folder/"frames").mkdir()
    teaching = not fork.task
    save = folder/"model.nvm" if teaching else None
    if teaching:
        args, meta["social"] = room_config(fork, state, port)
    else:
        args = None
        text = TASKS[fork.task]
        meta["document"] = dict(sha256=sha256(text.encode()).hexdigest(), name="Aufgabe.txt",
                                preopened=True, fixed_clock=True,
                                setup_sha256=journal.fingerprint(Path(instruction.__file__)))
        meta["panel_reference"] = journal.fingerprint(panel)
        meta["start_reference"] = journal.fingerprint(reference) if reference else None
    journal.store(folder/"meta.json", meta)
    with hundred.process(binary, fork.cells, old, save, expected_tick=fork.tick) as (info, query), \
            session(state/"qmp.sock", timeout=900) as stream, TemporaryDirectory() as tmp, \
            (folder/"actions.jsonl").open("x") as actions, (folder/"journal.jsonl").open("x") as log:
        meta["process"] = info
        meta["guest_devices"] = classroom.check_device(stream, state, training=teaching)
        snapshot(stream)
        path = Path(tmp)/"screen.ppm"
        camera = Recorder(state, folder)
        device = Device(stream, lambda e: print(journal.compact(e), file=actions, flush=True))
        with camera.capture(), classroom.session(state, folder, device, args, meta.get("social")):
            meta["clock"] = camera.start
            journal.store(folder/"meta.json", meta)
            try:
                if teaching:
                    device.log(dict(t=now(), origin="extern", type="handover", values=[]))
                else:
                    instruction.present(device, text, path, preopened=True, fixed_clock=True,
                                        evidence=folder, match_panel=panel, match_start=reference)
                meta["last_sent"] = observations(fork, folder, path, camera, Resources(info["pid"]),
                                                 device, query, meta["previous"], log,
                                                 attenuate=meta.get("attenuate", False))
            finally:
                device.release()
    files = ["actions.jsonl", "journal.jsonl", "guest.mp4", "clock.jsonl"]
    if teaching:
        files += ["model.nvm", "dialogue.jsonl"]
    else:
        files += [p.name for p in sorted(folder.glob("*.png"))]
    meta.update(completed=time.time(), hashes={f: journal.fingerprint(folder/f) for f in files})
    journal.store(folder/"meta.json", meta)


def selection(stage, index):
    names = [f.name for f in PLAN]
    done = index["runs"]
    if index["plan"] != names or done != names[:len(done)]:
        raise ValueError("unexpected run order")
    if stage == "blind":
        if len(done) < len(CLASSES) or not index.get("teaching_completed"):
            raise ValueError("all classroom bridges must have exited first")
        return PLAN[len(done):]
    if stage != "teach" or len(done) > len(CLASSES):
        raise ValueError("invalid stage")
    return CLASSES[len(done):]


def run(stage, source, out, binary, state, port, panel, *, attenuate=False):
    os.umask(0o077)
    original = read(source/"meta.json")
    binary_hash = journal.fingerprint(binary)
    iso = (state/"iso.sha256").read_text().split()[0]
    if (original["protocol"] != "H100" or not original.get("completed")
            or original["iso"] != iso or original["seed"] != SEED or original["binary"] != binary_hash
            or original["dims"] != hundred.sizes(binary)):
        raise ValueError("expected completed H100 and matching guest and executable")
    if (state/"explore.sha256").exists() or (stage == "blind" and not panel):
        raise ValueError("use the dedicated classroom or a separate file guest with a panel reference")
    index_path = out/"meta.json"
    modules = [Path(p) for p in (__file__, hundred.__file__, classroom.__file__, partner.__file__,
                                instruction.__file__, journal.__file__)]
    modules += [Path(classroom.__file__).with_name(k) for k in ("rig.py", "monitor.py", "guest.sh")]
    protocol = "H102" if attenuate else "H101"
    if attenuate:
        modules.append(Path(__file__).with_name("exposure.py"))
    settings = dict(protocol=protocol, seed=SEED, iso=iso, binary=binary_hash, dims=original["dims"],
                    parent=str(source), parent_hash=journal.fingerprint(source/"meta.json"),
                    plan=[f.name for f in PLAN], sources={p.name: journal.fingerprint(p) for p in modules})
    if attenuate:
        settings["attenuate"] = True
    if not index_path.is_file():
        if stage != "teach":
            raise ValueError("start with teach")
        out.mkdir(parents=True)
        index = dict(**settings, created=time.time(), runs=[], run_hashes={}, prechecks=[])
        journal.store(index_path, index)
    else:
        index = read(index_path)
        if any(index[k] != v for k, v in settings.items()):
            raise ValueError("H101 settings or sources changed")
    todo = selection(stage, index)
    peak = 0
    for name in index["runs"]:
        path = out/name/"meta.json"
        if journal.fingerprint(path) != index["run_hashes"][name]:
            raise ValueError("completed run changed")
        peak = max(peak, read(path)["process"]["peak"])
    if not todo:
        return
    pre = hundred.budget(out, max(f.cells for f in todo), index["dims"], peak)
    # Reserve both new large checkpoints, header slack and room for video.
    pending = sum(f.cells * index["dims"]["cell"] + (16 << 20) + 20 for f in todo if not f.task)
    if pre["disk"] < pending + 4*hundred.GIB:
        raise OSError("insufficient space for remaining checkpoints")
    index[stage] = dict(state=str(state), preflight=pre, checkpoint_bytes=pending,
                        panel=str(panel) if panel else None, port=port if stage == "teach" else None)
    journal.store(index_path, index)
    for fork in todo:
        parent = out/fork.parent if fork.task else source
        old, previous = guard_history(parent, read(parent/"meta.json"), fork)
        folder = out/fork.name
        # The first file trial for each sentence supplies a reference
        # for matching every subsequent setup of that same sentence.
        first = CLASSES[0]._replace(task=fork.task)
        reference = out/first.name/"start.png" if fork.task and first != fork else None
        meta = dict(protocol=protocol, name=fork.name, **fork._asdict(), seed=SEED, cells=fork.cells,
                    iso=iso, binary=binary_hash, steps=fork.steps, delay=SPACING_US/1e6,
                    parent=str(parent), parent_hash=journal.fingerprint(parent/"meta.json"),
                    checkpoint=str(old), tick=fork.tick, previous=previous, isolated_test=bool(fork.task),
                    mode="tap", act_every=1, snapshot="desktop", plastic=True)
        if attenuate:
            meta["attenuate"] = True
        for attempt in range(1, 7):
            meta.update(created=time.time(), budget=hundred.budget(out, fork.cells, index["dims"], peak))
            print("starting", fork.name, attempt, flush=True)
            try:
                record(fork, folder, state, binary, old, meta, panel, reference, port)
                break
            except ValueError as exc:
                # A changed cursor or clock may prevent a matched setup.
                # Never repeat a trial after a handover or a neural query.
                if (not fork.task or str(exc) != "unmatched starting desktop, no handover"
                        or (folder/"journal.jsonl").stat().st_size
                        or any(json.loads(line)["type"] == "handover"
                               for line in (folder/"actions.jsonl").read_text().splitlines())):
                    raise
                reject = f"precheck-{len(index['prechecks'])+1}-{fork.name}"
                folder.rename(out/reject)
                index["prechecks"].append(reject)
                journal.store(index_path, index)
                if attempt == 6:
                    raise
        peak = max(peak, meta["process"]["peak"])
        index["runs"].append(fork.name)
        index["run_hashes"][fork.name] = journal.fingerprint(folder/"meta.json")
        if fork == CLASSES[-1]:
            index["teaching_completed"] = time.time()
        if fork == PLAN[-1]:
            index["completed"] = time.time()
        journal.store(index_path, index)
        print("completed", fork.name, meta["process"]["peak"], flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("teach", "blind"))
    for name in ("source", "out", "binary", "state"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--port", type=int, default=19872)
    parser.add_argument("--panel", type=Path)
    parser.add_argument("--attenuate", action="store_true", help="H102, fixed RGB // 5 for every image")
    options = parser.parse_args()
    run(options.stage, options.source.resolve(), options.out.resolve(), options.binary.resolve(),
        options.state.resolve(), options.port, options.panel.resolve() if options.panel else None,
        attenuate=options.attenuate)
