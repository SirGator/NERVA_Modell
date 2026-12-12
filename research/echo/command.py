"""E7. Exercise isolated transitions in an editor, then test in real terminal windows."""
import argparse
from contextlib import ExitStack
import json
import os
from pathlib import Path
import random
import shutil
import tempfile
import time

from observatory import journal
from observatory.live import versions
from observatory.monitor import Resources
from observatory.rig import Device, Recorder, now, request, session, snapshot
from .audit import require
from .context_scale import calibration, screens, WINDOW
from .run import BINARY, KEYS, ROOT, circuit
from .sequence import pulses

HIDDEN = 4096
WIRING = 91
PRACTICE = 160
SLOTS = 6
PLACES = {"home":"large", "usr":"eSevenUsr", "var":"eSevenVar"}
PAIRS = (("l","s"), ("s","ret"), ("p","w"), ("w","d"), ("d","ret"),
         ("z","q"), ("q","ret"), ("v","j"), ("j","k"), ("k","ret"))
TARGETS = {"l":("l","s","ret"), "p":("p","w","d","ret"),
           "z":("z","q","ret"), "v":("v","j","k","ret")}


def schedule(seed):
    """Lab events and scores only. During probes the lab supplies only the initial cue."""
    rng = random.Random(seed)
    for epoch in range(8):
        for j, pair in enumerate(rng.sample(PAIRS,len(PAIRS))):
            for slot, letter in enumerate(pair):
                yield "practice", epoch*len(PAIRS)+j, slot, letter, (600,WINDOW-600)[slot], slot == 1
    for phase in PLACES:
        for epoch in range(2):
            for j, cue in enumerate(rng.sample(tuple(TARGETS),len(TARGETS))):
                target = TARGETS[cue]
                for slot in range(SLOTS):
                    yield (phase, epoch*len(TARGETS)+j, slot, target[slot] if slot < len(target) else None,
                           WINDOW, slot == SLOTS-1)


def prepare(parent, initial, binary):
    """Extend the motor array before replay. Check every earlier response and spike."""
    rows = calibration(parent)
    with tempfile.TemporaryDirectory() as work:
        images = screens(parent, rows, Path(work)/"calibration")
        with circuit(binary, depression=0.0004, save=initial, save_at=208, ports=len(KEYS)+1,
                     width=(HIDDEN,WIRING,300), asymmetric=True) as (query, _):
            for row in rows:
                net = query(images[row["before"]],images[row["after"]],row["port"])
                require(net["drive"][-1] == 0 and net["edges"][-1] == 0, "unused port activated")
                original = dict(net, drive=net["drive"][:-1], edges=net["edges"][:-1],
                                neurons=net["neurons"]-HIDDEN-2, synapses=net["synapses"]-3*HIDDEN-1)
                require(original == row["net"], f"E2a calibration changed at {row['i']}")
    return journal.fingerprint(initial)


def run(state, parent, folder, seed, binary=BINARY):
    os.umask(0o077)
    source = json.loads((parent/"meta.json").read_text())
    layout = source["layout"]
    require(layout in ("normal","reverse") and source["iso"] == (state/"iso.sha256").read_text().split()[0],
            "wrong layout or guest")
    table = (*KEYS[::1 if layout == "normal" else -1], "ret")
    with session(state/"qmp.sock",timeout=900) as stream:
        existing = request(stream,"human-monitor-command",**{"command-line":"info snapshots"})
        require(set(PLACES.values()) <= set(existing.split()), "prepare the directory views first")
    folder.mkdir(parents=True)
    (folder/"frames").mkdir()
    initial, learned = folder/"initial.nvm", folder/"learned.nvm"
    files = ("echo/E7.md","echo/command_setup.py","echo/command.py","echo/run.py","echo/sequence.py",
             "echo/context_scale.py","examples/echo.rs","examples/echo/width.rs","examples/echo/pulses.rs",
             "examples/echo/retina.rs","Cargo.lock","observatory/rig.py")
    meta = dict(seed=seed, layout=layout, command=True, context=True, sequence=True, hidden=HIDDEN,
                ports=len(table), wiring=WIRING, motor_tau=300, asymmetric=True, restart_at=PRACTICE,
                parent_seed=source["seed"], parent_journal=source["hashes"]["journal.jsonl"],
                binary=journal.fingerprint(binary), initial=prepare(parent,initial,binary), threshold=0.25,
                iso=source["iso"], revisions=versions(), sources={f:journal.fingerprint(ROOT/f) for f in files},
                created=time.time())
    journal.store(folder/"meta.json",meta)
    with session(state/"qmp.sock",timeout=900) as stream, tempfile.TemporaryDirectory() as temp, \
            (folder/"actions.jsonl").open("x") as actions, (folder/"journal.jsonl").open("x") as log, \
            ExitStack() as processes:
        snapshot(stream,name="large")
        camera = Recorder(state,folder)
        device = Device(stream,lambda e: print(journal.compact(e),file=actions,flush=True))
        before, after, base, answer = [Path(temp)/(k+".ppm") for k in ("a","b","c","d")]

        def take(file):
            camera.check()
            request(stream,"screendump",filename=str(file))
            return now()

        def tap(*keys, origin="extern", delay=.15):
            device.tap(list(keys),origin,.055)
            time.sleep(delay)

        with camera.capture():
            meta["clock"] = camera.start
            journal.store(folder/"meta.json",meta)
            time.sleep(1)
            device.launch("mousepad")
            time.sleep(.8)
            previous = None
            try:
                for i,(phase,trial,slot,letter,span,end) in enumerate(schedule(seed)):
                    practice = phase == "practice"
                    if i in (0,PRACTICE):
                        processes.close()
                        if i:
                            meta["checkpoint"] = journal.fingerprint(learned)
                            journal.store(folder/"meta.json",meta)
                        query,pid = processes.enter_context(pulses(
                            binary,initial if practice else learned, context=True,
                            save=learned if practice else None,freeze=not practice))
                        resources = Resources(pid)
                    if phase != previous and not practice:
                        name = PLACES[phase]
                        device.log(dict(t=now(),origin="extern",type="snapshot",values=[name]))
                        snapshot(stream,name=name)
                        time.sleep(1)
                    previous = phase
                    if practice or not slot:
                        t = input_start = take(before)
                        tap(letter,origin="demonstration" if practice else "extern",
                            delay=.17 if practice else .45)
                        seen = input_end = take(after)
                        copy = table.index(letter) if practice else None
                    else:
                        t = now()
                        input_start,input_end,copy = ready,captured,port
                        shutil.copyfile(base,before)
                        shutil.copyfile(answer,after)
                        seen = now()
                    net = query(before,after,copy,span)
                    decided = now()
                    port = copy if practice else net["choice"]
                    sent = None if port is None else table[port]
                    if practice:
                        ready = t
                        shutil.copyfile(before,base)
                        captured = take(answer)
                        if end:
                            tap("ctrl","a")
                            tap("backspace")
                    else:
                        if not slot:
                            tap("backspace")
                        ready = take(base)
                        if sent is not None:
                            tap(sent,origin="neuronal",delay=.68 if sent == "ret" else .23)
                        else:
                            time.sleep(.26)
                        captured = take(answer)
                        if end:
                            time.sleep(.6)
                            tap("ctrl","u")
                            tap("ctrl","l",delay=.45)
                    row = dict(i=i,pid=pid,phase=phase,trial=trial,slot=slot,t=t,seen=seen,
                               input_start=input_start,input_end=input_end,ready=ready,decided=decided,
                               captured=captured,port=port,copy=copy,sent=sent,expected=None if practice else letter,
                               net=net,system=resources.read(),sampled=now(),
                               before=journal.save_frame(folder,before),after=journal.save_frame(folder,after),
                               base=journal.save_frame(folder,base),answer=journal.save_frame(folder,answer))
                    print(journal.compact(row),file=log,flush=True)
                    if (practice and (i+1)%20 == 0) or (not practice and end):
                        print(folder.name,i+1,phase,trial,net["routes"],flush=True)
            finally:
                device.release()
            time.sleep(1)
    meta.update(completed=time.time(),hashes={f:journal.fingerprint(folder/f)
                for f in ("actions.jsonl","clock.jsonl","guest.mp4","journal.jsonl")})
    journal.store(folder/"meta.json",meta)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("state",type=Path)
    parser.add_argument("parent",type=Path)
    parser.add_argument("folder",type=Path)
    parser.add_argument("seed",type=int)
    parser.add_argument("--binary",type=Path,default=BINARY)
    args = parser.parse_args()
    run(args.state.resolve(),args.parent.resolve(),args.folder.resolve(),args.seed,args.binary.resolve())
