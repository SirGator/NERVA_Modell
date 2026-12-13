"""H176. Set up actual Xfce panels and save visible instructions by lab mouse and keys."""
import argparse
from pathlib import Path
import time

from observatory import classroom, file_choice as bench, instruction, journal
from observatory.rig import now, snapshot
from .audit import require
from . import correction_desk as old

BLANK = old.BLANK
LABELS = dict(A="Applications", B="Apps", C="Programs")
TOP = 27  # The panel border itself includes scan line 26.
NOW = tuple(s.replace("Please","Now") for s in old.TASKS[34:38])
TASKS = old.TASKS + old.TASKS[38:42] + NOW*3
INDICES = tuple(range(38,42))+tuple(range(46,62))


def layout(i):
    require(i in INDICES,"panel task")
    return "A" if i < 42 else "B" if i < 50 else "ABC"[(i-50)//4]


def actions(scene):
    """External equipment only. Open the panel menu's Properties, edit its label, close."""
    require(scene in ("B","C"),"custom label")
    yield "abs",[512,410],.4
    yield "click",["right"],.8
    yield "keys",["down"],.15
    yield "keys",["ret"],1.5
    yield "abs",[16640,16097],.25
    yield "click",["left"],.3
    yield "keys",["ctrl","a"],.15
    # The panel may resize the Properties field when its title changes.
    yield "keys",["backspace"],.6
    for keys in instruction.keypresses(LABELS[scene]):
        yield "keys",["end"],.12
        yield "keys",keys,.24
    yield "keys",["alt","f4"],1
    yield "abs",[30976,27860],2.55


def plan(i,fresh):
    scene = layout(i)
    for sentence in TASKS[i].split(". "):
        instruction.validate(sentence)
    if fresh and scene != "A":
        yield from actions(scene)
    if not fresh:
        # Blank any previous test response before switching to the editor.
        yield "keys",["ctrl","u"],.12
    yield "keys",["alt","tab"],.4
    yield "keys",["ctrl","a"],.1
    for keys in instruction.keypresses(TASKS[i]):
        yield "keys",keys,.012
    yield "keys",["ctrl","s"],.3
    yield "keys",["alt","tab"],1.


def arrange(device,i,trial,fresh):
    device.log(dict(t=now(),origin="extern",type="restore",values=[trial,0,i]))
    if fresh:
        snapshot(device.stream,name=BLANK)
        time.sleep(1)
    for kind,values,pause in plan(i,fresh):
        if kind=="keys":
            device.tap(values,seconds=.06)
        elif kind=="click":
            device.click(values[0],"extern")
        else:
            require(kind=="abs","pointer")
            device.move(*values,"extern",absolute=True)
        time.sleep(pause)


def check(state,folder):
    entries = []
    with bench.record(state,folder,BLANK) as (device,camera,take,tmp):
        devices = classroom.check_device(device.stream,state,training=False)
        last = None
        for j,i in enumerate(INDICES):
            scene = layout(i)
            fresh = last != scene
            arrange(device,i,j,fresh)
            end = take(tmp/"view.ppm")
            image = journal.save_frame(folder,tmp/"view.ppm")
            entries.append(dict(index=i,task=TASKS[i],scene=scene,fresh=fresh,end=end,image=image))
            last = scene
            print(j,scene,i,image,flush=True)
            time.sleep(.65)
    journal.store(folder/"meta.json",dict(protocol="H176",role="setup",clock=camera.start,
            iso=(state/"iso.sha256").read_text().split()[0],entries=entries,devices=devices,
            source=journal.fingerprint(Path(__file__)),completed=time.time(),
            hashes={p:journal.fingerprint(folder/p) for p in ("actions.jsonl","clock.jsonl","guest.mp4")}))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("guest",type=Path)
    cli.add_argument("folder",type=Path)
    args = cli.parse_args()
    check(args.guest.resolve(),args.folder.resolve())
