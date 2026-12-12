"""E14. Reconstruct the fresh start, physical replies, interval and every blind fork."""
import argparse
import json
from pathlib import Path
import random
from tempfile import TemporaryDirectory

from observatory import journal
from . import contrast_audit, cursor_audit, field_audit as field, grid_audit, lesson_audit
from . import marker_compare, mixed_audit, mixed_score, repeat_audit
from .audit import require
from .lesson import process
from .lesson_audit import verify_actions as device
from .transfer_audit import FROZEN, WINDOW, archive, camera, restore

TRAIN = grid_audit.TRAIN
BASE = grid_audit.BASE
NEW = grid_audit.FRESH
FRESH = [s for x,y in ("ei","im","mw","we") for s in
         (x.ljust(3),x.center(3),x.rjust(3),(2*x).ljust(3),x+" "+x,(2*x).rjust(3),
          (x+y).ljust(3),x+" "+y,(x+y).rjust(3))]
GUEST = (65536,101)
LAGS = {"D":300,"L":600,"H":None,"N":None,"F":None}


def probes(seed):
    items = BASE+list(TRAIN)+FRESH+NEW
    require(len(items)==len(set(items))==80,"missing E14 item")
    return random.Random(seed).sample(items,80)


def blocks():
    yield "base","calibration","free",32,None,"base"
    yield "B","baseline","blind",80,"base",None
    for arm in "DLHNF":
        stage,phase = ("practice","free") if arm=="F" else ("training","lesson")
        yield arm,stage,phase,24,"base",arm
        yield arm,"immediate","blind",80,arm,None


def examples(arm,history):
    require(arm in tuple("DLHN") and len(history)==24,"wrong lesson")
    count = 0
    for j,row in enumerate(history):
        cue = TRAIN[j%12]
        answer = mixed_audit.expected(cue)
        show = arm in ("L","D") or (arm=="H" and j>=12 and history[j-12]["sent"]!=answer)
        require(row["sent"] in (None,"a","d") and row["cue"]==cue and
                row["example"]==(answer if show else None) and row.get("feedback") is None,
                "changed exercise, correction or response")
        count += show
    return count


def schedule(meta,rows):
    seed = meta["seed"]
    require(all(meta.get(k) is True for k in ("span","field","lesson","settled","spacing"))
            and not any(meta.get(k) for k in ("delay","stop","repeat","marker","grid","revision"))
            and meta["source"]=="environment" and meta.get("model") is None and meta.get("digest") is None
            and (meta["hidden"],meta["wiring"])==GUEST and meta["lags"]==LAGS
            and (seed,meta["layout"]) in ((7811,"normal"),(7813,"reverse"))
            and meta["rows"]==len(rows)==632,"wrong E14 configuration")
    return check_blocks(meta,rows,blocks(),probes(seed),examples,LAGS)


def check_blocks(meta,rows,plan,view,validate,lags,*,base_windows=0):
    """Verify recorded forks against an independent plan and physical exposure policy."""
    table = "ad" if meta["seed"]==7811 else "da"
    units,pids,index = [],set(),0
    elapsed = {"base":base_windows*WINDOW} if base_windows else {}
    templates = dict(meta["templates"]) if base_windows else {}
    for arm,stage,phase,n,parent,child in plan:
        pid = rows[index]["pid"]
        require(type(pid) is int and pid>0 and pid not in pids,"reused process")
        pids.add(pid)
        units.append(dict(arm=arm,stage=stage,phase=phase,start=index,count=n,
                          parent=parent,child=child,pid=pid))
        end = elapsed[parent] if parent else 0
        if phase=="lesson":
            validate(arm,rows[index:index+n])
        for j in range(n):
            r = rows[index]
            require((r["i"],r["j"],r["arm"],r["stage"],r["phase"],r["pid"])==
                    (index,j,arm,stage,phase,pid),f"block boundary at {index}")
            cue = view[j] if phase=="blind" else r["cue"] if phase=="lesson" else None
            expected = mixed_audit.expected(cue) if cue else None
            require((r["cue"],r["expected"],r["feedback"],r["reply_to"])==(cue,expected,None,None)
                    and r["misleading"] is False and "observed" not in r and "observed_at" not in r
                    and (phase=="lesson" or r["example"] is None),"unexpected lesson or intervention")
            if stage=="calibration":
                templates.setdefault(r["answer"],r["sent"])
            require(templates.get(r["answer"])==r["sent"] and
                    (r["sent"] is None)==(r["answer"]==meta["blank"]),"missing physical answer")
            net = r["net"]
            require((net["start"],net["end"])==(end+1,end+WINDOW),f"model time at {index}")
            lesson_audit.verify_motor(r,table)
            require(not net["views"][0] and bool(net["views"][2])==bool(r["example"])
                    and bool(net["views"][1])==bool(cue),"additional or missing prompt")
            if phase=="blind":
                require(all(net[k]==0 for k in FROZEN),"plasticity during testing")
            if phase=="lesson" and lags[arm]:
                require(r["shown_demo"]-r["shown"]>=lags[arm]*1000,"shortened demonstration")
            index += 1
            end += WINDOW
        if child:
            elapsed[child] = end
    require(templates==meta["templates"] and {"a","d"}<=set(templates.values()),"missing free effect")
    require(index==len(rows) and units==meta["units"] and set(meta["checkpoints"])==set(elapsed),"incorrect fork tree")
    return table


def ancestry(lab,name,meta):
    """E13 provides screen references only. Reconstruct those from the physical log."""
    old,rows = archive(lab/"13"/name,journal.fingerprint(lab/"09/echo-stop"))
    grid_audit.schedule(old,rows)
    require(all(old[k]==meta[k] for k in ("iso","seed","layout","blank"))
            and old["hashes"]["journal.jsonl"]==meta["reference_journal"],"wrong guest or E13 reference")
    known = {"":old["blank"]}
    for r in rows:
        cue = r["cue"] or ""
        if cue in BASE or cue in TRAIN or cue in NEW:
            screen = cue+(r["example"] or "")
            require(known.setdefault(screen,r["demonstration"])==r["demonstration"],"changed E13 display")
    require(len(known)==57,"incomplete E13 display set")
    return known


def stable(folder,meta,rows,known):
    path = folder/"stable.jsonl"
    samples = list(map(json.loads,path.read_text().splitlines()))
    require(journal.fingerprint(path)==meta["hashes"]["stable.jsonl"] and len(samples)==36
            and {r["cue"] for r in samples}==set(FRESH),"changed stable samples")
    complete = contrast_audit.confirm(samples,rows,known)
    require(len(complete)==len(set(complete.values()))==93,"ambiguous or missing E14 frames")
    return complete


class Numerical(marker_compare.Numerical):
    def packet(self,item,state,phase,start,carry,shown,*,gap=300):
        require(item["sent"]==shown and item.get("feedback") is None,"different observation or feedback")
        require(gap==300 or (gap==600 and phase=="lesson" and item["example"]),"unexpected spacing")
        result = super().packet(item,state,phase,start,carry,cue=item.get("cue") or "",
                                example=item.get("example") or "",gap=gap)
        self.totals["field_spikes"] += sum(cell>=field.EXTRA for _,cell in item["net"]["spikes"])
        return result


def replay(check,folder,work,meta,rows,*,lags=LAGS,base=None):
    states = {"base":base} if base is not None else {None:(field.Plasticity(),[])}
    hashes = meta["checkpoints"]
    graphs = {}
    if base is not None:
        graphs["base"] = check.inspect(folder/"base.nvm",hashes["base"],base[0])
    for unit in meta["units"]:
        parent,child,phase = (unit[k] for k in ("parent","child","phase"))
        snapshot,carry = states[parent]
        state = marker_compare.copy_state(snapshot)
        source = folder/(parent+".nvm") if parent else meta["seed"]
        target = work/(child+".nvm") if child else None
        lag = lags[unit["arm"]] if phase=="lesson" else None
        offset = state.end
        with process(check.binary,source,phase,target,field=GUEST,lag=lag) as (decide,observe,_):
            for j in range(unit["count"]):
                r = rows[unit["start"]+j]
                lesson_audit.replay_turn(r,check.images,check.texts,check.table,decide,observe)
                carry = check.packet(r,state,phase,offset+j*WINDOW+1,carry,r["sent"],gap=lag or 300)
        if parent:
            require(journal.fingerprint(source)==hashes[parent],"altered parent")
        if child:
            require(journal.fingerprint(folder/target.name)==hashes[child],"changed recorded state")
            graphs[child] = check.inspect(target,hashes[child],state)
            states[child] = state,carry
    return graphs


def audit(lab,name):
    return check_recording(lab,name,"14",schedule,ancestry,stable,LAGS)


def check_recording(lab,name,series,validate,origin,confirm,lags,*,initial=None):
    folder,binary = lab/series/name,lab/"14/echo-span"
    meta,rows = archive(folder,journal.fingerprint(binary))
    table = validate(meta,rows)
    events = list(map(json.loads,(folder/"actions.jsonl").read_text().splitlines()))
    actions = device(events,rows,meta["clock"])
    timing = camera(folder,meta,rows)
    texts = confirm(folder,meta,rows,origin(lab,name,meta))
    with TemporaryDirectory() as temp:
        work = Path(temp)
        rejected = repeat_audit.rejected_frames(folder,work,meta,rows,texts)
        extra = [dict(i=r["i"],before=r["stimulus"],after=r["demonstration"],answer=r["answer"])
                 for r in rows]
        images = restore(folder,rows+extra,work/"frames")
        require(set(images)==set(texts.values()),"missing RGB images")
        grid = cursor_audit.cursor_grid(texts,images)
        grid["cursor_x"].extend(grid["origin"][0]+i*grid["width"] for i in (3,4))
        check = Numerical(table,binary,images,texts,width=GUEST[0],wiring=GUEST[1])
        base = initial(lab,name,meta,check) if initial else None
        graphs = replay(check,folder,work,meta,rows,lags=lags,base=base)
    return dict(seed=meta["seed"],layout=meta["layout"],binary=meta["binary"],checkpoints=graphs,
                journal=meta["hashes"]["journal.jsonl"],units=meta["units"],rejected_frames=rejected,
                device=actions,camera=timing,pixels=dict(displays=texts,grid=grid),motor=check.totals,
                tests={a:{r["cue"]:r["sent"] for r in rows if r["arm"]==a and r["phase"]=="blind"}
                       for a in dict.fromkeys(r["arm"] for r in rows if r["phase"]=="blind")})


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab",type=Path)
    parser.add_argument("name",choices=mixed_score.NAMES)
    args = parser.parse_args()
    print(journal.compact(audit(args.lab.resolve(),args.name)))
