"""E8f. Verify measured cursor movement, exact glyph positions and six independent blind probes."""
import argparse
import json
from pathlib import Path
import random
from tempfile import TemporaryDirectory

from PIL import Image, ImageChops

from observatory import journal
from . import dose_audit as dose
from . import lesson_audit as lesson
from .audit import require
from .command_audit import reconstruct, visual_change
from .lesson import process
from .transfer_audit import FROZEN, WINDOW, archive, camera, restore

ARMS = ("base","wrong","x300-24","y300-24","x450-24","y450-24")
GLYPHS = "xoimvu"
N = 26


def probes(seed):
    items = [c for g in GLYPHS for c in (g,g+" "," "+g,g+g)]
    return random.Random(seed).sample(items+[" ","  "],N)


def schedule(meta, rows):
    require(meta.get("cursor") is True and meta.get("lesson") is True and meta["source"] is None
            and meta.get("model") is None and meta.get("digest") is None
            and (meta["seed"],meta["layout"]) in ((7811,"normal"),(7813,"reverse"))
            and set(meta["checkpoints"]) == set(ARMS),"wrong blind settings")
    require(len(rows) == meta["rows"] == N*len(ARMS),"incomplete E8f recording")
    table = "ad" if meta["layout"] == "normal" else "da"
    blocks, pids = [],set()
    for pos,arm in enumerate(ARMS):
        start = pos*N
        pid = rows[start]["pid"]
        require(type(pid) is int and pid > 0 and pid not in pids,"reused blind process")
        pids.add(pid)
        blocks.append(dict(arm=arm,stage="immediate",phase="blind",start=start,count=N,
                           parent=arm,child=None,pid=pid))
        elapsed = {"base":32,"wrong":44}.get(arm,68)*WINDOW
        for j,cue in enumerate(probes(meta["seed"])):
            i = start+j
            r = rows[i]
            expected = (None,"a","d")[len(cue.replace(" ",""))]
            require((r["i"],r["j"],r["arm"],r["stage"],r["phase"],r["pid"]) ==
                    (i,j,arm,"immediate","blind",pid),f"blind branch at {i}")
            require((r["cue"],r["expected"]) == (cue,expected) and r["example"] is None
                    and r["feedback"] is None and r["reply_to"] is None and r["misleading"] is False,
                    f"blind cue or help at {i}")
            net = r["net"]
            require((net["start"],net["end"]) == (elapsed+1,elapsed+WINDOW)
                    and all(net[k] == 0 for k in FROZEN),f"clock or plasticity at {i}")
            lesson.verify_motor(r,table)
            elapsed += WINDOW
    require(meta["units"] == blocks,"unexpected checkpoint ancestry")
    return table


def cursor_grid(texts, images):
    """Infer cell pitch from the displaced block. A space must be pure background."""
    grid = lesson.glyph_grid(texts,images)
    with Image.open(images[texts[""]]) as blank, Image.open(images[texts["a"]]) as mark:
        x,y,_,_ = ImageChops.difference(blank,mark).getbbox()
        width,height = grid["width"],grid["height"]

        def tile(pic, j):
            left = x+j*width
            return pic.crop((left,y,left+width,y+height)).tobytes()

        cursor,background = tile(blank,0),tile(blank,1)
        require(background == tile(blank,2) and cursor != background,"invalid cursor reference")
        for text,key in texts.items():
            with Image.open(images[key]) as picture:
                require(tile(picture,len(text)) == cursor,f"wrong cursor position for {text!r}")
                for j,char in enumerate(text):
                    actual = tile(picture,j)
                    require((actual == background) == (char == " ") and actual != cursor,
                            f"unexpected blank or glyph in {text!r}")
    return dict(**grid,origin=[x,y],cursor_x=[x,x+width,x+2*width])


def pixels(rows, images, reference):
    """Observe all RGB bytes for every input and consequence, including pure spaces."""
    texts = {k:reference[k] for k in ("","a","d","x","xx","o","oo")}
    sensors = {}

    def active(key):
        if key not in sensors:
            sensors[key] = visual_change(images[texts[""]],images[key])["sensors"]
            require(bool(sensors[key]) == (key != texts[""]),"invisible change")
        return sensors[key]

    for r in rows:
        key = texts.setdefault(r["cue"],r["stimulus"])
        answer = texts[r["sent"] or ""]
        require((r["before"],r["after"],r["stimulus"],r["demonstration"],r["answer"]) ==
                (texts[""],texts[""],key,key,answer),f"additional image or changed reply at {r['i']}")
        lesson.check_spikes(r,[[],active(key),[]],active(answer))
    require(len(set(texts.values())) == len(texts) == N+3,"indistinguishable displays")
    return dict(displays=texts,grid=cursor_grid(texts,images),
                cue_channels={k:sensors[texts[k]] for k in probes(0)})


def history(arm, earlier, spaced, trained):
    if arm == "base":
        trace = [r["net"] for r in earlier if r["stage"]=="calibration"]
    elif arm == "wrong":
        trace = [r["net"] for r in earlier if r["stage"] in ("calibration","mislead")]
    else:
        trace = dose.ancestry(arm.split("-")[0],earlier,spaced)
        trace.extend(r["net"] for r in trained if r["arm"] == arm and r["phase"] == "lesson")
    require(len(trace) == {"base":32,"wrong":44}.get(arm,68) and all(
            (net["start"],net["end"]) == (i*WINDOW+1,(i+1)*WINDOW)
            for i,net in enumerate(trace)),"wrong plastic history")
    return trace


def replay_arm(binary, checkpoint, digest, chain, batch, table, images, displays):
    """The learner receives only views and then its own previously calibrated visual effect."""
    require(journal.fingerprint(checkpoint) == digest,"changed input checkpoint")
    topology = lesson.graph(binary,checkpoint,chain)
    weights = reconstruct(chain)
    with process(binary,checkpoint,"blind") as (decide,observe,_):
        for row in batch:
            net = lesson.replay_turn(row,images,displays,table,decide,observe)
            require(lesson.independent_drive(row,chain,weights) == net["drive"],
                    f"blind motor potential at {row['i']}")
            require(all(net[k] == chain[-1][k] for k in ("edges","neurons","synapses"))
                    and all(net[k] == 0 for k in FROZEN),f"changed blind circuit at {row['i']}")
    # Separate negative control. No actual space key is represented by the empty
    # image. Without any image change the frozen circuit must not issue a key.
    blank = images[displays[""]]
    with process(binary,checkpoint,"blind") as (decide,observe,_):
        for _ in batch:
            decision = decide(blank,blank,blank,blank)
            require(decision == dict(choice=None,noise=None),"action without an input")
            net = observe(blank)
            require(not net["spikes"] and lesson.select(net["drive"],False) is None
                    and all(net[k] == 0 for k in FROZEN),"activity in blank control")
    require(journal.fingerprint(checkpoint) == digest,"modified blind checkpoint")
    return dict(sha256=digest,blank_controls=len(batch),**topology)


def audit(lab,name):
    folder,base,spacing,training = (lab/sub/name for sub in ("cursor","long","spacing","dose"))
    binary = lab/"echo-space"
    meta,rows = archive(folder,journal.fingerprint(binary))
    table = schedule(meta,rows)
    events = list(map(json.loads,(folder/"actions.jsonl").read_text().splitlines()))
    device = lesson.verify_actions(events,rows,meta["clock"])
    device["spaces"] = sum(e["values"] == ["spc"] for e in events)
    require(device["spaces"] == len(ARMS)*(2*len(GLYPHS)+3),"unexpected count of physical spaces")
    clock = camera(folder,meta,rows)
    verified = dose.audit(lab,name)
    old = json.loads((base/"meta.json").read_text())
    require(all(meta[k] == old[k] for k in ("seed","layout","iso","blank","templates"))
            and meta["base_journal"] == verified["initial_journal"] == journal.fingerprint(base/"journal.jsonl")
            and verified["parent_journal"] == journal.fingerprint(spacing/"journal.jsonl")
            and meta["parent_journal"] == verified["journal"] == journal.fingerprint(training/"journal.jsonl"),
            "wrong parent recording")
    earlier,spaced,trained = (list(journal.entries(d)) for d in (base,spacing,training))
    states = {}
    with TemporaryDirectory() as temp:
        extra = [dict(i=r["i"],before=r["stimulus"],after=r["demonstration"],answer=r["answer"])
                 for r in rows]
        images = restore(folder,rows+extra,Path(temp)/"frames")
        visual = pixels(rows,images,verified["pixels"]["displays"])
        for pos,arm in enumerate(ARMS):
            source,digest = ((base,old["checkpoints"][arm]) if arm in ("base","wrong")
                             else (training,verified["checkpoints"][arm]["sha256"]))
            checkpoint = folder/(arm+".nvm")
            require(meta["checkpoints"][arm] == digest == journal.fingerprint(source/checkpoint.name),
                    f"wrong source file for {arm}")
            chain = history(arm,earlier,spaced,trained)
            states[arm] = replay_arm(binary,checkpoint,digest,chain,rows[pos*N:(pos+1)*N],
                                     table,images,visual["displays"])
    return dict(seed=meta["seed"],layout=meta["layout"],binary=meta["binary"],
                base_journal=meta["base_journal"],parent_journal=meta["parent_journal"],
                journal=meta["hashes"]["journal.jsonl"],units=meta["units"],checkpoints=states,
                device=device,camera=clock,pixels=visual,motor=dict(potentials=len(rows)*2),
                replay=dict(blind=len(rows),unscored_spaces=2*len(ARMS),unchanged_screen=len(rows)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab",type=Path)
    parser.add_argument("name",choices=("7811-normal","7813-reverse"))
    args = parser.parse_args()
    print(journal.compact(audit(args.lab.resolve(),args.name)))
