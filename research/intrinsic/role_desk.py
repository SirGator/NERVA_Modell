"""H248. External Thunar setup and visible teaching only. No model connection."""
import argparse
import os
from pathlib import Path
import shutil
import time

from observatory import classroom, file_choice as bench, instruction, journal
from observatory.rig import now, snapshot
from . import folder_desk as desk
from .audit import require

TASKS = desk.TASKS
LESSON = (("Arenx","Xvale"), ("Areny","Xvale"), ("Arenx","Yvale"), ("Areny","Yvale"))
TRANSFER = (("Brinx","Ymint"), ("Briny","Ymint"), ("Brinx","Xmint"), ("Briny","Xmint"))


def questions(j):
    return (38,40) if j in (0,3) else (40,38)


def answer(pair, task):
    require(task in (38,40), "unexpected assignment")
    return pair[1][0].lower() if task == 38 else pair[0][-1]


def gestures(pair):
    require(pair in LESSON + TRANSFER, "unknown folders")
    yield ["alt","f2"],.65
    yield ["ctrl","a"],0.
    for index,key in enumerate("thunar"):
        yield [key],.69 if index==5 else .04
    yield ["ret"],1.65
    for name in pair:
        yield ["ctrl","shift","n"],.65
        for keys in instruction.keypresses(name):
            yield keys,.045
        yield ["ret"],1.
    yield ["alt","f4"],1.2


def sources():
    return {f:journal.fingerprint(Path(__file__).with_name(f))
            for f in ("H248.md","role_desk.py","follow_desk.py")}


def setup(guest, folder):
    require(not folder.exists() and shutil.disk_usage(guest).free>20*2**30, "private output or space")
    entries=[]
    with bench.record(guest,folder,desk.BASE) as (device,camera,take,tmp):
        devices=classroom.check_device(device.stream,guest,training=False)
        def see():
            t=take(tmp/"raw.ppm")
            return t,journal.save_frame(folder,tmp/"raw.ppm")
        def mark(tag,j,q):
            t=now()
            device.log(dict(t=t,type=tag,origin="extern",values=[j,q]))
            return t
        _,base=see()
        for j,pair in enumerate(LESSON):
            start=mark("source",j,8)
            if j:
                snapshot(device.stream,name=desk.BASE)
                time.sleep(.8)
            created=[]
            for keys,pause in gestures(pair):
                device.tap(keys)
                time.sleep(pause)
                if keys==["ret"]:
                    created.append(see()[1])
            initial=see()[1]
            for key in ("l","s","ret"):
                device.tap([key],"demo")
                time.sleep(.7 if key=="ret" else .25)
            listed=see()[1]
            for n,q in enumerate(questions(j)):
                doc=mark("document",j,q)
                desk.old.present(device,TASKS[q])
                question_at,question=see()
                time.sleep(.55)
                device.tap([answer(pair,q)],"demo")
                time.sleep(.55)
                answer_at,shown=see()
                time.sleep(.55)
                quiet_at,quiet=see()
                time.sleep(.65)
                entry=dict(pair=pair,task=q,example=len(entries),start=start,document=doc,created=created,
                           initial=initial,listed=listed,question_at=question_at,question=question,
                           answer_at=answer_at,answer=shown,quiet_at=quiet_at,quiet=quiet,end=now())
                entries.append(entry)
                print(j,n,pair,q,question,shown,flush=True)
                journal.store(folder/"progress.json",entries)
                if n==0:
                    device.tap(["backspace"],"demo")
                    time.sleep(.55)
        time.sleep(.5)
    journal.store(folder/"meta.json",dict(protocol="H248",role="setup",clock=camera.start,base=base,
                  devices=devices,entries=entries,iso=(guest/"iso.sha256").read_text().split()[0],
                  sources=sources(),completed=time.time(),
                  hashes={f:journal.fingerprint(folder/f) for f in ("actions.jsonl","clock.jsonl","guest.mp4")}))


if __name__=="__main__":
    os.umask(0o077)
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("guest",type=Path)
    cli.add_argument("folder",type=Path)
    args=cli.parse_args()
    setup(args.guest.resolve(),args.folder.resolve())
