"""H192. Laboratory keyboard preparation of four visible assignments."""
import argparse
from pathlib import Path
import time

from observatory import classroom, file_choice as bench, instruction, journal
from observatory.rig import now, snapshot
from . import spacing_desk as old
from .audit import require

TASKS = old.TASKS + ("Display the files here.", "Print the current path.")
INDICES = (86,87,78,79)
BLANK, TOP = old.BLANK, old.TOP


def layout(task):
    require(task in INDICES,"assignment")
    return "A"


def plan(task, fresh):
    layout(task)
    if task in old.INDICES:
        yield from old.plan(task,fresh)
        return
    instruction.validate(TASKS[task])
    if not fresh:
        yield ["ctrl","u"], .12
    yield ["alt","tab"], .4
    yield ["ctrl","a"], .1
    for keys in instruction.keypresses(TASKS[task]):
        yield keys, .012
    yield ["ctrl","s"], .3
    yield ["alt","tab"], 1.


def arrange(device, task, trial, fresh):
    device.log(dict(t=now(),origin="extern",type="restore",values=[trial,0,task]))
    if fresh:
        snapshot(device.stream,name=BLANK)
        time.sleep(1)
    for keys,pause in plan(task,fresh):
        device.tap(keys,seconds=.06)
        time.sleep(pause)


def check(state,folder):
    entries = []
    with bench.record(state,folder,BLANK) as (device,camera,take,tmp):
        devices = classroom.check_device(device.stream,state,training=False)
        for j,t in enumerate(INDICES):
            arrange(device,t,j,j==0)
            end = take(tmp/"view.ppm")
            image = journal.save_frame(folder,tmp/"view.ppm")
            entries.append(dict(index=t,task=TASKS[t],scene=layout(t),fresh=j==0,end=end,image=image))
            print(j,t,TASKS[t],image,flush=True)
            time.sleep(.65)
    journal.store(folder/"meta.json",dict(protocol="H192",role="setup",clock=camera.start,
            iso=(state/"iso.sha256").read_text().split()[0],entries=entries,devices=devices,
            source=journal.fingerprint(Path(__file__)),completed=time.time(),
            plan=journal.fingerprint(Path(__file__).with_name("H192.md")),
            hashes={p:journal.fingerprint(folder/p) for p in ("actions.jsonl","clock.jsonl","guest.mp4")}))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("guest",type=Path)
    cli.add_argument("folder",type=Path)
    args = cli.parse_args()
    check(args.guest.resolve(),args.folder.resolve())
