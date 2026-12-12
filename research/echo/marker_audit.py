"""E9c. Audit displayed feedback, conditional demonstrations and independent frozen probes."""
import argparse
from collections import Counter, defaultdict
from copy import deepcopy
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from PIL import Image, ImageChops, ImageStat

from observatory import journal
from . import field_audit as field
from . import lesson_audit as lesson
from . import mixed_audit as mixed
from .audit import require
from .command_audit import visual_change
from .lesson import process
from .transfer_audit import FROZEN, WINDOW, archive, camera, restore

ARMS = ("N","P","Q","S")
CUES = ("x ","xx"," x","xx")*2
TRAIN = len(CUES)*3
PARENT = "x0"


def marker(arm, group, step, correct):
    """Visible text can depend only on an earlier physical reply or the fixed control list."""
    if step==0 or arm=="N":
        return None
    if arm=="S":
        p = ("ppqqqqpp"[group]=="p") == (step==1)
    else:
        p = (arm=="P") == correct
    return dict(source="environment",selection="rule",model=None,kind="marker",text="p" if p else "q")


def schedule(meta, rows):
    require(all(meta.get(k) is True for k in ("marker","field","lesson"))
            and meta["spacing"] is False and "lags" not in meta and meta["source"]=="environment"
            and meta.get("model") is None and meta.get("digest") is None
            and (meta["hidden"],meta["wiring"])==(field.WIDTH,field.WIRING)
            and (meta["seed"],meta["layout"]) in ((7811,"normal"),(7813,"reverse")),
            "unexpected E9c configuration")
    require(meta["rows"]==len(rows)==len(ARMS)*(TRAIN+mixed.N),"incomplete E9c recording")
    table = "ad" if meta["layout"]=="normal" else "da"
    blocks, pids, index = [],set(),0
    for arm in ARMS:
        end = 68*WINDOW
        for phase in ("lesson","blind"):
            blind = phase=="blind"
            stage = "immediate" if blind else "training"
            cues = mixed.probes(meta["seed"]) if blind else [c for c in CUES for _ in range(3)]
            pid = rows[index]["pid"]
            require(type(pid) is int and pid>0 and pid not in pids,"reused process")
            pids.add(pid)
            blocks.append(dict(arm=arm,stage=stage,phase=phase,start=index,count=len(cues),pid=pid,
                               parent=arm if blind else PARENT,child=None if blind else arm))
            for j,cue in enumerate(cues):
                r = rows[index]
                require((r["i"],r["j"],r["arm"],r["stage"],r["phase"],r["pid"]) ==
                        (index,j,arm,stage,phase,pid),f"process boundary at {index}")
                expected = mixed.expected(cue)
                feedback = example = None
                if not blind:
                    group,step = divmod(j,3)
                    if step:
                        prev = rows[index-1]
                        visible = meta["templates"].get(prev["answer"])
                        require(visible==prev["sent"] and (visible is not None or prev["answer"]==meta["blank"]),
                                f"unverified prior answer at {index}")
                        feedback = marker(arm,group,step,visible==expected)
                        if step==1 and visible!=expected:
                            example = expected
                require((r["cue"],r["example"],r["expected"])==(cue,example,expected)
                        and r["feedback"]==feedback and r["reply_to"]==(index-1 if feedback else None)
                        and r["misleading"] is False,f"cue, feedback or demonstration at {index}")
                net = r["net"]
                require((net["start"],net["end"])==(end+1,end+WINDOW),f"model clock at {index}")
                if blind:
                    require(all(net[k]==0 for k in FROZEN) and not net["views"][0] and not net["views"][2],
                            f"help or learning in blind test at {index}")
                lesson.verify_motor(r,table)
                index += 1
                end += WINDOW
    require(meta["units"]==blocks and set(meta["checkpoints"])=={PARENT,*ARMS},"incorrect ancestry")
    return table


def check_impulses(r, views, result, outgoing, *, gap=300):
    """Three screen changes at 0, 600-gap and 600 us share one refractory period."""
    net = r["net"]
    direct = [(t,s) for t,s in net["spikes"] if s<field.EXTRA]
    hidden = sorted((t,s) for t,s in net["spikes"] if s>=field.EXTRA)
    lesson.check_spikes(dict(r,net=dict(net,spikes=direct)),views,result,gap=gap)
    sensory = [(t,s) for t,s in direct if s<field.COPY]
    require(hidden==field.field_spikes(outgoing,sensory),f"field spike timing at {r['i']}")
    return hidden


def volleys(rows):
    """Distinguish selected retinal channels from actual spikes after an earlier display."""
    groups = {}
    for r in rows:
        if r["phase"]!="lesson":
            continue
        text = r["feedback"]["text"] if r["feedback"] else None
        key = text,r["cue"],r["example"]
        net = r["net"]
        start = net["start"]
        events = Counter(t-start for t,s in net["spikes"] if s<field.COPY or s>=field.EXTRA)
        waves, used = {},set()
        for label,lag,selected in zip(("marker","cue","example"),(0,300,600),net["views"],strict=True):
            suppressed = len(used.intersection(selected))
            require(len(selected)==events[lag]+suppressed,"inconsistent retinal suppression")
            waves[label] = dict(channels=len(selected),refractory=suppressed,
                                sensory_spikes=events[lag],field_spikes=events[lag+10])
            used.update(selected)
        entry = groups.setdefault(key,dict(text=text,cue=r["cue"],example=r["example"],waves=waves,indices=[]))
        require(entry["waves"]==waves,"inconsistent impulses for identical displays")
        entry["indices"].append(r["i"])
    return list(groups.values())


def device(events, rows, clock):
    data = lesson.verify_actions(events,rows,clock)
    spaces = sum(e["values"]==["spc"] for e in events)
    require(spaces==len(ARMS)*(12+23),"unexpected physical spaces")
    presses = [i for i,e in enumerate(events) if e["origin"]=="teacher" and e["values"]]
    require(len(presses)==48,"missing feedback key")
    windows = []
    for i,r in zip(presses,(r for r in rows if r["feedback"]),strict=True):
        clear = events[i+2]
        lo,hi = r["input_end"],clear["t"]
        require(clear["origin"]=="extern" and clear["values"]==["ctrl","u"]
                and lo+250_000<=hi<r["shown"],"feedback cleared too soon")
        windows.append(dict(i=r["i"],text=r["feedback"]["text"],lo=lo,hi=hi))
    return dict(**data,spaces=spaces,marker_windows=windows)


def marker_video(folder, windows, images, visual, frames):
    """Match the two terminal cells in a camera exposure inside each known display interval."""
    grid = visual["grid"]
    x,y = grid["origin"]
    w,h = 2*grid["width"],grid["height"]
    crop = x,y,x+w,y+h
    references = {}
    for symbol in ("","p","q"):
        with Image.open(images[visual["displays"][symbol]]) as picture:
            references[symbol] = picture.crop(crop).convert("L")
    command = ["ffmpeg","-v","error","-nostdin","-threads","2","-i",folder/"guest.mp4",
               "-vf",f"crop={w}:{h}:{x}:{y}:exact=1,format=gray","-f","rawvideo","pipe:1"]
    video = subprocess.check_output(command)
    require(len(video)==frames*w*h,"incorrect camera length")
    clock = list(map(json.loads,(folder/"clock.jsonl").read_text().splitlines()))
    measured = []
    for show in windows:
        lo,hi = show["lo"],show["hi"]
        choices = [c for c in clock if lo<c["captured"]<hi]
        require(choices,f"camera missed feedback at {show['i']}")
        frame = min(choices,key=lambda c:abs(c["captured"]-(lo+hi)/2))["frame"]
        picture = Image.frombytes("L",(w,h),video[frame*w*h:(frame+1)*w*h])
        error = {s:ImageStat.Stat(ImageChops.difference(picture,ref)).rms[0]
                 for s,ref in references.items()}
        symbol = show["text"]
        require(error[symbol]<10 and all(error[symbol]<v for s,v in error.items() if s!=symbol),
                f"camera marker mismatch at {show['i']}")
        measured.append(dict(i=show["i"],frame=frame,text=symbol,rms=error[symbol]))
    return measured


def pixels(meta, rows, images, reference, outgoing):
    """Only the new p and q glyphs may be absent from E9b. Check all RGB bytes and tiles."""
    texts,changes,active_field = {},{},set()
    channels, counts = {},defaultdict(Counter)

    def active(a,b):
        if (a,b) not in changes:
            changes[a,b] = visual_change(images[a],images[b])["sensors"]
            require(bool(changes[a,b])==(a!=b),"invisible change")
        return changes[a,b]

    for r in rows:
        cue = r["cue"]
        text = r["feedback"]["text"] if r["feedback"] else ""
        for key,s in (("before",""),("after",text),("stimulus",cue),
                      ("demonstration",cue+(r["example"] or "")),("answer",r["sent"] or "")):
            digest = r[key]
            require((s in ("p","q") or reference[s]==digest) and texts.setdefault(s,digest)==digest,
                    f"changed {key} image at {r['i']}")
        b,a,c,d,e = (r[key] for key in ("before","after","stimulus","demonstration","answer"))
        views = [active(b,a),active(b,c),active(c,d)]
        hidden = check_impulses(r,views,active(b,e),outgoing)
        active_field.update(s for t,s in hidden)
        pre = sum(t<=r["net"]["start"]+620 for t,s in hidden)
        counts[r["arm"]+"/"+r["phase"]].update(dict(pre_choice=pre,consequence=len(hidden)-pre))
        if text:
            channels[text] = views[0]
    require(set(images)==set(texts.values()) and len(images)==len(texts)
            and texts[""]==meta["blank"] and set(channels)=={"p","q"},"ambiguous or missing frame")
    grid = mixed.cursor.cursor_grid(texts,images)
    grid["cursor_x"] = [grid["origin"][0]+j*grid["width"] for j in range(4)]
    cues = {s:active(texts[""],texts[s]) for s in mixed.probes(meta["seed"])}
    totals = sum(counts.values(),Counter())
    return dict(displays=texts,grid=grid,cue_channels=cues,distinct_maps=len(set(map(tuple,cues.values()))),
                training_volleys=volleys(rows),
                marker_channels=channels,shared_channels=len(set(channels["p"]) & set(channels["q"])),
                field=dict(cells=len(active_field),spikes=sum(totals.values()),by_block=counts,**totals))


def parent_state(lab, name, folder, meta):
    """Match the copied checkpoint and rederive its pending plasticity from the prior trajectory."""
    parent = lab/"09/field"/name
    old,previous = archive(parent,meta["binary"])
    require(all(meta[k]==old[k] for k in ("iso","seed","layout","hidden","wiring","blank","templates"))
            and meta["parent_journal"]==old["hashes"]["journal.jsonl"]
            and meta["checkpoints"][PARENT]==old["checkpoints"][PARENT]==journal.fingerprint(folder/"x0.nvm"),
            "wrong E9b branch or templates")
    verified = field.audit(lab,name)
    state = verified["checkpoints"][PARENT]
    require(verified["journal"]==meta["parent_journal"] and state["sha256"]==meta["checkpoints"][PARENT]
            and state["next"]==68*WINDOW+1,"different regenerated E9b parent")
    history = field.Plasticity()
    for r in previous[:68]:
        history.advance(r["net"])
    require(history.end+1==state["next"] and len(history.edges)==state["plastic"],"incorrect x0 history")
    return verified["pixels"]["displays"],state,history


def replay(folder, work, binary, meta, rows, images, texts, table, fixed, parent, history):
    states = {PARENT:parent}
    source = folder/"x0.nvm"
    for arm in ARMS:
        state = deepcopy(history)
        dest = work/(arm+".nvm")
        for phase in ("lesson","blind"):
            learn = phase=="lesson"
            initial,save = (source,dest) if learn else (dest,None)
            with process(binary,initial,phase,save,field=(field.WIDTH,field.WIRING)) as (decide,observe,_):
                for r in rows:
                    if r["arm"]!=arm or r["phase"]!=phase:
                        continue
                    net = lesson.replay_turn(r,images,texts,table,decide,observe)
                    field.motor(r,state.edges,[])
                    if learn:
                        state.advance(net)
                    require(net["neurons"]==field.EXTRA+field.WIDTH and net["synapses"]==len(fixed)+len(state.edges)
                            and net["edges"]==[sum(p==i for s,p in state.edges) for i in (0,1)],
                            f"wrong population or connection count at {r['i']}")
            require(journal.fingerprint(initial)==states[initial.stem]["sha256"],"test modified source")
            if learn:
                sha = journal.fingerprint(dest)
                require(sha==meta["checkpoints"][arm]==journal.fingerprint(folder/dest.name),
                        f"checkpoint mismatch at {arm}")
                saved = json.loads(subprocess.check_output([binary,"--inspect",dest]))
                states[arm] = dict(sha256=sha,**field.graph(saved,state,fixed))
    return states


def audit(lab,name):
    binary,folder = lab/"09/echo-field",lab/"09/marker"/name
    meta,rows = archive(folder,journal.fingerprint(binary))
    table = schedule(meta,rows)
    events = list(map(json.loads,(folder/"actions.jsonl").read_text().splitlines()))
    actions = device(events,rows,meta["clock"])
    clock = camera(folder,meta,rows)
    reference,parent,history = parent_state(lab,name,folder,meta)
    outgoing = field.projection(field.WIDTH,field.WIRING)
    with TemporaryDirectory() as temp:
        work = Path(temp)
        extra = [dict(i=r["i"],before=r["stimulus"],after=r["demonstration"],answer=r["answer"])
                 for r in rows]
        images = restore(folder,rows+extra,work/"frames")
        visual = pixels(meta,rows,images,reference,outgoing)
        clock["markers"] = marker_video(folder,actions["marker_windows"],images,visual,clock["frames"])
        states = replay(folder,work,binary,meta,rows,images,visual["displays"],table,
                        field.fixed_edges(outgoing),parent,history)
    return dict(seed=meta["seed"],layout=meta["layout"],binary=meta["binary"],
                parent_journal=meta["parent_journal"],journal=meta["hashes"]["journal.jsonl"],
                units=meta["units"],hidden=meta["hidden"],wiring=meta["wiring"],
                checkpoints=states,device=actions,camera=clock,pixels=visual,
                markers={a:Counter(r["feedback"]["text"] for r in rows if r["arm"]==a and r["feedback"])
                         for a in ARMS},
                demonstrations=Counter(r["arm"] for r in rows if r["example"]),
                motor=dict(potentials=len(rows)*2),replay=Counter(r["phase"] for r in rows))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab",type=Path)
    parser.add_argument("name",choices=("7811-normal","7813-reverse"))
    args = parser.parse_args()
    print(journal.compact(audit(args.lab.resolve(),args.name)))
