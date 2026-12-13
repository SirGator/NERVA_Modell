"""H223. Type ordinary assignment documents with the external laboratory keyboard."""
import argparse
import os
from pathlib import Path
import time

from observatory import classroom, file_choice as bench, instruction, journal
from observatory.rig import now
from . import anticipation_desk as old
from .audit import require

TASKS = old.TASKS + (
    "Show the contents here.", "Show the location here.",
    "Show the folder contents again.", "Show the folder location again.",
    "List the files in this directory.", "Print the full path of this directory.",
    "List the files again.", "Print the current path again.")
FIRST = (9,8,8,9,9,8,8,9)
SECOND = tuple(range(18,26))


def present(device,text):
    instruction.validate(text)
    device.tap(["alt","tab"])
    time.sleep(.65)
    device.tap(["ctrl","a"])
    time.sleep(.15)
    bench.write(device,text)
    device.tap(["ctrl","s"])
    time.sleep(.65)
    device.tap(["alt","tab"])
    time.sleep(1)


def setup(state,folder):
    require(not folder.exists() and len(set(TASKS))==26,"preserve calibration or duplicate task")
    entries = []
    with bench.record(state,folder,old.name(8)) as (device,camera,take,tmp):
        devices = classroom.check_device(device.stream,state,training=False)
        screen = tmp/"screen.ppm"
        take(screen)
        initial = journal.save_frame(folder,screen)
        for task in SECOND:
            start = now()
            device.log(dict(t=start,type="document",origin="extern",values=[task]))
            present(device,TASKS[task])
            end = take(screen)
            entries.append(dict(task=task,text=TASKS[task],start=start,end=end,
                                image=journal.save_frame(folder,screen)))
            print(task,entries[-1]["image"],flush=True)
            time.sleep(.65)
    journal.store(folder/"meta.json",dict(protocol="H223",role="setup",clock=camera.start,
        devices=devices,initial=initial,entries=entries,completed=time.time(),
        iso=(state/"iso.sha256").read_text().split()[0],source=journal.fingerprint(Path(__file__)),
        plan=journal.fingerprint(Path(__file__).with_name("H223.md")),
        hashes={p:journal.fingerprint(folder/p) for p in ("actions.jsonl","clock.jsonl","guest.mp4")}))


if __name__=="__main__":
    os.umask(0o077)
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("guest",type=Path)
    cli.add_argument("folder",type=Path)
    args=cli.parse_args()
    setup(args.guest.resolve(),args.folder.resolve())
