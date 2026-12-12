"""H166. Present counterbalanced clauses by physical keys in the isolated lab."""
import argparse
from pathlib import Path
import time
import shutil

from observatory import classroom, file_choice as bench, instruction, journal
from observatory.rig import now, request, snapshot
from .audit import require
from .order_desk import TASKS as OLD, BLANK, name as earlier
from . import terminal_audit as k

from .duration_desk import TASKS as PRIOR

TASKS = PRIOR + ("Please copy. Do not wait.", "Please wait. Do not copy.",
                 "Do not wait. Please copy.", "Do not copy. Please wait.")
INDICES = (20,21,30,31,34,35,36,37)


def taps(i):
    require(i in INDICES,"assignment")
    if i < len(OLD):
        return
    # Validate each sentence independently. Only the lab types the task.
    parts = TASKS[i].split(". ")
    require(len(parts)==(2 if i>=34 else 1),"clause count")
    for sentence in parts:
        instruction.validate(sentence)
    yield ["alt","tab"],.35
    for keys in instruction.keypresses(TASKS[i]):
        yield keys,.012
    yield ["ctrl","s"],.35
    yield ["alt","tab"],.55


def name(i):
    require(i in INDICES,"assignment")
    return earlier(i) if i<len(OLD) else f"terminalH166x{i}"


def arrange(device,i,trial):
    device.log(dict(t=now(),origin="extern",type="restore",values=[trial,0,i]))
    snapshot(device.stream,name=name(i))
    time.sleep(.6)


def check(state,folder):
    require(shutil.disk_usage(state).free>30*2**30,"space for six guest snapshots")
    entries = []
    with bench.record(state,folder,BLANK) as (device,camera,take,tmp):
        devices = classroom.check_device(device.stream,state,training=False)
        listed = request(device.stream,"human-monitor-command",**{"command-line":"info snapshots"})
        require(all((name(i) in listed)==(i<len(OLD)) for i in INDICES),"fresh H156 guest copy")
        for j,i in enumerate(INDICES):
            device.log(dict(t=now(),origin="extern",type="restore",values=[j,0,i]))
            snapshot(device.stream,name=name(i) if i<len(OLD) else BLANK)
            time.sleep(.9)
            for keys,pause in taps(i):
                device.tap(keys,"extern",.060)
                time.sleep(pause)
            time.sleep(2)
            end = take(tmp/"view.ppm")
            image = journal.save_frame(folder,tmp/"view.ppm")
            time.sleep(.65)
            if i>=len(OLD):
                device.log(dict(t=now(),type="store",origin="extern",values=[name(i)]))
                snapshot(device.stream,save=True,name=name(i))
            entries.append(dict(index=i,task=TASKS[i],end=end,image=image,name=name(i),stored=now()))
            print(i,image,flush=True)
            time.sleep(.4)
    journal.store(folder/"meta.json",dict(protocol="H166",role="setup",clock=camera.start,
        iso=(state/"iso.sha256").read_text().split()[0],entries=entries,devices=devices,
        source=journal.fingerprint(Path(__file__)),completed=time.time(),
        hashes={f:journal.fingerprint(folder/f) for f in ("actions.jsonl","clock.jsonl","guest.mp4")}))


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("guest",type=Path)
    cli.add_argument("folder",type=Path)
    args = cli.parse_args()
    check(args.guest.resolve(),args.folder.resolve())
