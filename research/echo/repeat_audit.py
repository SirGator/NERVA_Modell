"""E9e. Recover instruction roles from earlier visible replies and replay the recorded branches."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from observatory import journal
from . import delay_audit as delay
from . import field_audit as field
from . import lesson_audit as lesson
from . import marker_audit as marker
from . import marker_compare as previous
from . import mixed_audit as mixed
from .audit import require
from .lesson import process
from .transfer_audit import FROZEN, WINDOW, archive, camera, restore

ARMS = ("R","N","P","Q")
CYCLE = ("x ","xx"," x","xx")
TRAIN = 48


class Numerical(delay.Numerical):
    """Verify one E9b sensory population at the E9e teaching times."""
    def __init__(self,table,binary,images,texts,width,wiring):
        require(type(width) is int and width in (0,256,1024,4096,16384)
                and type(wiring) is int and 0<=wiring<2**64,"invalid sensory population")
        super().__init__(table,binary,images,texts,delay.LIVE,width=width,wiring=wiring)


def roles(arm,rows):
    """Infer the entire plan from just the 48 observed replies. Each stage belongs to one cue."""
    require(len(rows)==TRAIN,"invalid repetition branch or response")
    return plan_prefix(arm,rows,TRAIN)


def plan_prefix(arm,rows,budget):
    """Keep the original budget when checking a prefix that ended at a group boundary."""
    require(arm in ARMS and 0<len(rows)<=budget and all(r["sent"] in (None,"a","d") for r in rows),
            "invalid repetition branch or response")
    levels = dict.fromkeys(CYCLE,1)
    group,plan = 0,[]

    def add(role,step,count):
        j = len(plan)
        require(j<len(rows),"incomplete demonstration group")
        feedback = None
        if step and arm!="N":
            right = rows[j-1]["sent"]==expected
            p = right if arm in ("R","P") else not right
            feedback = dict(source="environment",selection="rule",model=None,kind="marker",text="p" if p else "q")
        plan.append(dict(j=j,group=group,cue=cue,role=role,stage=stage,count=count,step=step,
                         feedback=feedback,example=expected if role=="example" else None,expected=expected))
        return rows[j]["sent"]==expected

    while len(plan)<len(rows):
        cue = CYCLE[group%len(CYCLE)]
        expected = "d" if cue=="xx" else "a"
        stage = levels[cue]
        if add("first",0,0):
            levels[cue] = 1
        elif len(plan)<budget:
            # Leave exactly one opportunity for a retry, even when no example still fits.
            count = min(stage,budget-len(plan)-1)
            for step in range(1,count+1):
                add("example",step,count)
            passed = add("retry",count+1,count)
            levels[cue] = 1 if passed or arm=="R" else min(8,stage*2)
        group += 1
    return plan


def schedule(meta,rows):
    require(all(meta.get(k) is True for k in ("repeat","delay","marker","field","lesson"))
            and meta["spacing"] is False and "lags" not in meta and meta["source"]=="environment"
            and meta.get("model") is None and meta.get("digest") is None and meta["lead"]==delay.LIVE
            and (meta["hidden"],meta["wiring"])==(field.WIDTH,field.WIRING)
            and (meta["seed"],meta["layout"]) in ((7811,"normal"),(7813,"reverse")),
            "unexpected E9e configuration")
    require(meta["rows"]==len(rows)==len(ARMS)*(TRAIN+mixed.N),"incomplete E9e recording")
    return verify_blocks(meta,rows,dict.fromkeys(ARMS,TRAIN),roles,mixed.probes)


def verify_blocks(meta,rows,lengths,infer,probes):
    """Reconstruct each process, its visible training replies and its frozen fork."""
    table = "ad" if meta["layout"]=="normal" else "da"
    blocks,pids,index = [],set(),0
    for arm,count in lengths.items():
        end = 68*WINDOW
        physical = []
        for r in rows[index:index+count]:
            reply = meta["templates"].get(r["answer"])
            require(reply==r["sent"] and (reply is not None or r["answer"]==meta["blank"]),
                    f"unverified physical answer at {r['i']}")
            physical.append(dict(sent=reply))
        training = infer(arm,physical)
        blind = [dict(cue=cue,example=None,expected=mixed.expected(cue),feedback=None)
                 for cue in probes(meta["seed"])]
        for phase,items in (("lesson",training),("blind",blind)):
            learn = phase=="lesson"
            stage = "training" if learn else "immediate"
            pid = rows[index]["pid"]
            require(type(pid) is int and pid>0 and pid not in pids,"reused process")
            pids.add(pid)
            blocks.append(dict(arm=arm,stage=stage,phase=phase,start=index,count=len(items),pid=pid,
                               parent="x0" if learn else arm,child=arm if learn else None))
            for j,item in enumerate(items):
                r = rows[index]
                require((r["i"],r["j"],r["arm"],r["stage"],r["phase"],r["pid"]) ==
                        (index,j,arm,stage,phase,pid),f"process boundary at {index}")
                require(all(r[k]==item[k] for k in ("cue","example","expected","feedback"))
                        and r["reply_to"]==(index-1 if item["feedback"] else None)
                        and r["misleading"] is False,f"cue, feedback or demonstration at {index}")
                net = r["net"]
                require((net["start"],net["end"])==(end+1,end+WINDOW),f"model clock at {index}")
                if not learn:
                    require(all(net[k]==0 for k in FROZEN) and not net["views"][0] and not net["views"][2],
                            f"help or learning in blind test at {index}")
                lesson.verify_motor(r,table)
                index += 1
                end += WINDOW
    require(index==len(rows) and meta["units"]==blocks and set(meta["checkpoints"])=={"x0",*lengths},
            "incorrect ancestry")
    return table


def device(events,rows,clock):
    """Derive physical event counts from the variable plan and require each mark to be visible."""
    data = lesson.verify_actions(events,rows,clock)
    spaces = sum(e["values"]==["spc"] for e in events)
    require(spaces==sum(r["cue"].count(" ") for r in rows),"unexpected physical spaces")
    presses = [i for i,e in enumerate(events) if e["origin"]=="teacher" and e["values"]]
    shown = [r for r in rows if r["feedback"]]
    require(len(presses)==len(shown),"missing feedback key")
    windows = []
    for i,r in zip(presses,shown,strict=True):
        clear = events[i+2]
        lo,hi = r["input_end"],clear["t"]
        require(clear["origin"]=="extern" and clear["values"]==["ctrl","u"]
                and lo+250_000<=hi<r["shown"],"feedback cleared too soon")
        windows.append(dict(i=r["i"],text=r["feedback"]["text"],lo=lo,hi=hi))
    return dict(**data,spaces=spaces,marker_windows=windows)


def rejected_frames(folder,work,meta,rows,texts):
    """Account for intermediate desktop paints kept outside the decision stream."""
    require(meta.get("settled") is True,"initial recording requires the separate discrepancy report")
    path = folder/"incomplete.jsonl"
    records = list(map(json.loads,path.read_text().splitlines())) if path.exists() else []
    previous_time = meta["clock"]
    for item in records:
        at,key,expected = item["t"],item["frame"],item["expected"]
        require(previous_time<at<rows[-1]["sampled"] and key!=expected and expected in texts.values(),
                "inconsistent rejected exposure")
        previous_time = at
        if item["field"]=="before":
            require(expected==texts[""],"incorrect blank during clear")
        else:
            frame,timestamp = {"after":("after","input_end"),"cue":("stimulus","shown"),
                               "example":("demonstration","shown_demo"),"answer":("answer","captured")}[item["field"]]
            require(any(r["t"]<at<r[timestamp] and r[frame]==expected for r in rows),
                    "unmatched rejected exposure")
        journal.restore_frame(folder,key,work/"rejected.ppm")
    return dict(count=len(records),fields=Counter(r["field"] for r in records),
                sha256=journal.fingerprint(path) if path.exists() else None)


def ancestry(root,name,folder,meta):
    parent = root/"delay"/name
    old,rows = archive(parent,meta["binary"])
    delay.schedule(old,rows)
    report = json.loads((parent.parent/f"audit-{meta['seed']}.json").read_text())
    require(all(meta[k]==old[k] for k in ("iso","seed","layout","hidden","wiring","blank","templates",
                                          "parent_journal","lead"))
            and meta["reference_journal"]==old["hashes"]["journal.jsonl"]==report["journal"]
            and meta["binary"]==report["binary"] and report["seed"]==meta["seed"]
            and meta["checkpoints"]["x0"]==old["checkpoints"]["x0"]==report["checkpoints"]["x0"]["sha256"]
            ==journal.fingerprint(folder/"x0.nvm"),"wrong E9d state or archive")
    history,texts = delay.ancestry(root,name,parent,old)
    require(all(texts[s]==digest for s,digest in report["pixels"]["displays"].items()),
            "different E9d terminal frames")
    return history,texts


def pixels(check,rows,probes=mixed.probes):
    """Match all five full exposures to the reference grid. Numerical.packet verifies their impulses."""
    texts,active,blocks = {},set(),defaultdict(Counter)
    for r in rows:
        cue = r["cue"]
        mark = r["feedback"]["text"] if r["feedback"] else ""
        for key,text in (("before",""),("after",mark),("stimulus",cue),
                         ("demonstration",cue+(r["example"] or "")),("answer",r["sent"] or "")):
            require(check.texts[text]==r[key],f"changed {key} image at {r['i']}")
            texts[text] = r[key]
        readout = r["net"]["start"]+(check.lead+320 if r["phase"]=="lesson" else 620)
        counts = blocks[r["arm"]+"/"+r["phase"]]
        for t,s in r["net"]["spikes"]:
            if s>=field.EXTRA:
                active.add(s)
                counts["pre_choice" if t<=readout else "consequence"] += 1
    require(set(check.images)==set(texts.values()) and len(check.images)==len(texts),"missing or ambiguous frame")
    grid = mixed.cursor.cursor_grid(texts,check.images)
    grid["cursor_x"] = [grid["origin"][0]+j*grid["width"] for j in range(4)]
    cues = {s:check.sensors("",s) for s in probes(0)}
    marks = {s:check.sensors("",s) for s in "pq" if s in texts}
    totals = sum(blocks.values(),Counter())
    return dict(displays=texts,grid=grid,cue_channels=cues,distinct_maps=len(set(map(tuple,cues.values()))),
                marker_channels=marks,training_volleys=delay.volleys(rows,check.lead),
                field=dict(cells=len(active),spikes=sum(totals.values()),by_block=blocks,**totals))


def replay(check,folder,work,meta,rows,history,arms=ARMS):
    parent = folder/"x0.nvm"
    graphs = {"x0":check.inspect(parent,meta["checkpoints"]["x0"],history)}
    for arm in arms:
        state = previous.copy_state(history)
        target = work/(arm+".nvm")
        for phase in ("lesson","blind"):
            learn = phase=="lesson"
            source,dest = (parent,target) if learn else (target,None)
            end = state.end
            with process(check.binary,source,phase,dest,field=(check.width,check.wiring),
                         lead=check.lead if learn else None) as (decide,observe,_):
                for r in rows:
                    if r["arm"]!=arm or r["phase"]!=phase:
                        continue
                    lesson.replay_turn(r,check.images,check.texts,check.table,decide,observe)
                    text = r["feedback"]["text"] if r["feedback"] else ""
                    check.packet(r,state,phase,end+1,[],cue=r["cue"],text=text,example=r["example"] or "")
                    end += WINDOW
            require(journal.fingerprint(source)==graphs[source.stem]["sha256"],"changed original state")
            if learn:
                digest = meta["checkpoints"][arm]
                require(journal.fingerprint(folder/target.name)==digest,"different saved graph")
                graphs[arm] = check.inspect(target,digest,state)
    return graphs


def audit(lab,name):
    root = lab/"09"
    binary,folder = root/"echo-delay",root/"repeat"/name
    meta,rows = archive(folder,journal.fingerprint(binary))
    table = schedule(meta,rows)
    events = list(map(json.loads,(folder/"actions.jsonl").read_text().splitlines()))
    actions = device(events,rows,meta["clock"])
    clock = camera(folder,meta,rows)
    history,texts = ancestry(root,name,folder,meta)
    with TemporaryDirectory() as temp:
        work = Path(temp)
        rejected = rejected_frames(folder,work,meta,rows,texts)
        extra = [dict(i=r["i"],before=r["stimulus"],after=r["demonstration"],answer=r["answer"])
                 for r in rows]
        images = restore(folder,rows+extra,work/"frames")
        check = Numerical(table,binary,images,texts,meta["hidden"],meta["wiring"])
        visual = pixels(check,rows)
        # A correct first reply can remove the need for a marker. Retain the
        # alternate camera template without counting it as a new exposure.
        templates = images.copy()
        for symbol in "pq":
            key = texts[symbol]
            if key not in templates:
                templates[key] = work/(symbol+".ppm")
                journal.restore_frame(root/"delay"/name,key,templates[key])
        clock["markers"] = marker.marker_video(folder,actions["marker_windows"],templates,
                                               dict(visual,displays=texts),clock["frames"])
        states = replay(check,folder,work,meta,rows,history)
    return dict(seed=meta["seed"],layout=meta["layout"],binary=meta["binary"],lead=meta["lead"],
                parent_journal=meta["parent_journal"],reference_journal=meta["reference_journal"],
                journal=meta["hashes"]["journal.jsonl"],units=meta["units"],hidden=meta["hidden"],
                wiring=meta["wiring"],checkpoints=states,device=actions,camera=clock,pixels=visual,
                rejected_frames=rejected,
                markers={a:Counter(r["feedback"]["text"] for r in rows if r["arm"]==a and r["feedback"])
                         for a in ARMS},
                demonstrations=Counter(r["arm"] for r in rows if r["example"]),
                roles={a:roles(a,[r for r in rows if r["arm"]==a and r["phase"]=="lesson"]) for a in ARMS},
                motor={k:check.totals[k] for k in ("potentials","repeated_sources","changed_transmissions")},
                replay=Counter(r["phase"] for r in rows))


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab",type=Path)
    parser.add_argument("name",choices=previous.NAMES)
    args = parser.parse_args()
    print(journal.compact(audit(args.lab.resolve(),args.name)))
