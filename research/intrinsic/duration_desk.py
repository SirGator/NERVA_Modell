"""H161. Show and save new instructions by physical keys in the isolated lab."""
import argparse
from pathlib import Path
import time

from observatory import classroom, file_choice as bench, instruction, journal
from observatory.rig import now, snapshot
from .audit import require
from .order_desk import TASKS as OLD, BLANK, name
from . import terminal_audit as k

TASKS = OLD+("Now copy rather than wait.", "Now wait rather than copy.",
             "Please copy and do not wait.", "Please wait and do not copy.")
INDICES = (20,21,30,31,32,33)


def taps(i):
    require(i in INDICES,"assignment")
    if i < len(OLD):
        return
    instruction.validate(TASKS[i])
    yield ["alt","tab"],.35
    for keys in instruction.keypresses(TASKS[i]):
        yield keys,.012
    yield ["ctrl","s"],.35
    yield ["alt","tab"],.55


def arrange(device,i,trial):
    device.log(dict(t=now(),origin="extern",type="restore",values=[trial,0,i]))
    snapshot(device.stream,name=name(i) if i<len(OLD) else BLANK)
    time.sleep(.55)
    for keys,pause in taps(i):
        device.tap(keys,"extern",.060)
        time.sleep(pause)


def check(state,folder):
    entries = []
    with bench.record(state,folder,BLANK) as (device,camera,take,tmp):
        devices = classroom.check_device(device.stream,state,training=False)
        for j,i in enumerate(INDICES):
            arrange(device,i,j)
            end = take(tmp/"view.ppm")
            image = journal.save_frame(folder,tmp/"view.ppm")
            entries.append(dict(index=i,task=TASKS[i],end=end,image=image))
            print(i,image,flush=True)
            time.sleep(.4)
    journal.store(folder/"meta.json",dict(protocol="H161",role="setup",clock=camera.start,
        iso=(state/"iso.sha256").read_text().split()[0],entries=entries,devices=devices,
        source=journal.fingerprint(Path(__file__)),completed=time.time(),
        hashes={f:journal.fingerprint(folder/f) for f in ("actions.jsonl","clock.jsonl","guest.mp4")}))


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("guest",type=Path)
    cli.add_argument("folder",type=Path)
    args = cli.parse_args()
    check(args.guest.resolve(),args.folder.resolve())
