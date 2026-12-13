"""H239. External, recorded Thunar setup and visual teaching references only."""
import argparse
import os
from pathlib import Path
import shutil
import time

from observatory import classroom, file_choice as bench, journal
from observatory.rig import now, snapshot
from . import need_desk as old
from .audit import require

TASKS = old.TASKS
NAMES = tuple(initial+suffix for suffix in ("arch","bell","blue") for initial in "ABCD")
BASE = old.old.name(8)


def prepare_keys(name):
    """External setup only. Open the file manager, create one folder and close it."""
    require(name in NAMES, "folder")
    yield ["alt","f2"],.65
    yield ["ctrl","a"],0.
    for index,key in enumerate("thunar"):
        yield [key],.69 if index==5 else .04
    yield ["ret"],1.65
    yield ["ctrl","shift","n"], .65
    for keys in bench.instruction.keypresses(name):
        yield keys,.045
    yield ["ret"],1.
    yield ["alt","f4"],1.2


def setup(state,folder):
    require(not folder.exists() and shutil.disk_usage(state).free>40*2**30,"new calibration folder and space")
    iso = (state/"iso.sha256").read_text().split()[0]
    entries = []
    with bench.record(state,folder,BASE) as (device,camera,take,tmp):
        devices = classroom.check_device(device.stream,state,training=False)
        def see():
            take(tmp/"raw.ppm")
            return journal.save_frame(folder,tmp/"raw.ppm")
        def mark(tag,n):
            device.log(dict(t=now(),origin="extern",type=tag,values=[n]))
        base = see()
        for i,name in enumerate(NAMES):
            start = now()
            mark("source",name)
            if i:
                snapshot(device.stream,name=BASE)
                time.sleep(.8)
            for index,(keys,pause) in enumerate(prepare_keys(name)):
                device.tap(keys)
                time.sleep(pause)
                if index==8:
                    opened = see()
                elif index>8 and keys==["ret"]:
                    created = see()
            initial = see()
            require(opened!=created and initial!=created,"folder setup")
            for key in ("l","s"):
                device.tap([key],"demo")
                time.sleep(.25)
            typed = see()
            device.tap(["ret"],"demo")
            time.sleep(.7)
            shown = see()
            mark("document",name)
            old.present(device,TASKS[34])
            question_at = now()
            question = see()
            answer = answer_at = quiet = quiet_at = None
            if i<8:
                device.tap([name[0].lower()],"demo")
                time.sleep(.5)
                answer_at = now()
                answer = see()
                time.sleep(.4)
                quiet_at = now()
                quiet = see()
            entries.append(dict(name=name,opened=opened,created=created,initial=initial,typed=typed,
                                listed=shown,question=question,answer=answer,quiet=quiet,
                                question_at=question_at,answer_at=answer_at,quiet_at=quiet_at,start=start,end=now()))
            journal.store(folder/"progress.json",entries)
            print(name,initial,shown,question,flush=True)
            time.sleep(.35)
    journal.store(folder/"meta.json",dict(protocol="H239",role="setup",clock=camera.start,base=base,
                  devices=devices,entries=entries,iso=iso,completed=time.time(),
                  plan=journal.fingerprint(Path(__file__).with_name("H239.md")),
                  source=journal.fingerprint(Path(__file__)),
                  hashes={f:journal.fingerprint(folder/f) for f in ("actions.jsonl","clock.jsonl","guest.mp4")}))


if __name__=="__main__":
    os.umask(0o077)
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("guest",type=Path)
    cli.add_argument("folder",type=Path)
    args=cli.parse_args()
    setup(args.guest.resolve(),args.folder.resolve())
