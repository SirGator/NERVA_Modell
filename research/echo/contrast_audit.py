"""E11. Independently validate the choice of examples, actual guest and unaided probes."""
import argparse
import json
from pathlib import Path
import random
from tempfile import TemporaryDirectory

from observatory import journal
from . import cursor_audit, field_audit as field, lesson_audit as lesson
from . import marker_compare, mixed_audit, mixed_score, repeat_audit, revision_audit, stop_audit, stop_birth
from .audit import require
from .lesson import process
from .transfer_audit import FROZEN, WINDOW, archive, camera, restore

TRAIN = ("g ","gl"," l","lg","l ","gg"," g","ll")
FRESH = ([s for c in "cfns" for s in (c,c+" "," "+c,c*2)]
         +[a+b for a in "cfns" for b in "cfns" if a!=b])
GUEST = (32768,101)


def probes(seed):
    original = ["a","d","x","x "," x","xx"," ","  "]+stop_audit.FRESH
    return random.Random(seed).sample(original+list(TRAIN)+FRESH,72)


def blocks():
    yield "B","baseline","blind",72,"V64",None
    for arm in "ADUF":
        if arm=="F":
            yield arm,"practice","free",56,"V64",arm
        else:
            yield arm,"training","lesson",56,"V64",arm
        yield arm,"immediate","blind",72,arm,None


def examples(arm,history,adaptive=None):
    """Reconstruct interventions from the recorded independent first response of each group."""
    require(arm in ("A","D","U","R","P") and len(history)==56,"invalid exercise arm or length")
    if arm in ("R","P"):
        require(isinstance(adaptive,(list,tuple)) and len(adaptive)==8
                and all(type(b) is bool for b in adaptive),"missing choices from A")
    mask = []
    for group,cue in enumerate(TRAIN):
        rows = history[7*group:7*group+7]
        target = "ad"[group%2]
        first = rows[0]["sent"]
        require(first in ("a","d",None),"invalid first answer")
        if arm in ("R","P"):
            show = adaptive[group-(1 if arm=="R" else 2)]
        else:
            show = arm=="D" or (arm=="A" and first!=target)
        mask.append(show)
        for j,r in enumerate(rows):
            require(r["cue"]==cue and r["example"]==(target if show and 1<=j<=5 else None),
                    "exercise or example does not follow the observed choice")
    return mask


def schedule(meta,rows):
    return schedule_from_v64(meta,rows,"contrast",probes(meta["seed"]),list(blocks()),examples)


def schedule_from_v64(meta,rows,flag,view,plan,verify_examples,*,markers=False):
    """Common time, image, teacher isolation and fork checks for exercises starting at V64."""
    seed = meta["seed"]
    require(all(meta.get(k) is True for k in (flag,"field","lesson","settled"))
            and not any(meta.get(k) for k in ("delay","stop","repeat","marker","spacing","revision"))
            and meta["source"]=="environment" and meta.get("model") is None and meta.get("digest") is None
            and (meta["hidden"],meta["wiring"])==GUEST
            and (seed,meta["layout"]) in ((7811,"normal"),(7813,"reverse"))
            and meta["rows"]==len(rows)==sum(b[3] for b in plan),"wrong configuration or length")
    table = "ad" if seed==7811 else "da"
    units,pids,index = [],set(),0
    elapsed = {"V64":200*WINDOW}
    for arm,stage,phase,n,parent,child in plan:
        pid = rows[index]["pid"]
        require(type(pid) is int and pid>0 and pid not in pids,"reused process")
        pids.add(pid)
        units.append(dict(arm=arm,stage=stage,phase=phase,start=index,count=n,
                          parent=parent,child=child,pid=pid))
        end = elapsed[parent]
        if phase=="lesson":
            verify_examples(arm,rows[index:index+n])
        for j in range(n):
            r = rows[index]
            require((r["i"],r["j"],r["arm"],r["stage"],r["phase"],r["pid"])==
                    (index,j,arm,stage,phase,pid),f"block boundary at {index}")
            cue = view[j] if phase=="blind" else r["cue"] if phase=="lesson" else None
            expected = mixed_audit.expected(cue) if cue else None
            # Only an independently checked lesson may have a response to the preceding trial.
            feedback = r["feedback"] if markers and phase=="lesson" else None
            reply_to = index-1 if feedback is not None else None
            require((r["cue"],r["expected"],r["feedback"],r["reply_to"])==(cue,expected,feedback,reply_to)
                    and r["misleading"] is False and "observed" not in r and "observed_at" not in r
                    and (phase=="lesson" or r["example"] is None),"unexpected lesson or intervention")
            require(meta["templates"].get(r["answer"])==r["sent"]
                    and (r["sent"] is not None or r["answer"]==meta["blank"]),"missing physical answer")
            net = r["net"]
            require((net["start"],net["end"])==(end+1,end+WINDOW),f"model time at {index}")
            lesson.verify_motor(r,table)
            require(bool(net["views"][0])==(feedback is not None) and bool(net["views"][2])==bool(r["example"])
                    and bool(net["views"][1])==bool(cue),"additional or missing prompt")
            if phase=="blind":
                require(all(net[k]==0 for k in FROZEN),"plasticity during testing")
            index += 1
            end += WINDOW
        if child:
            elapsed[child] = end
    require(units==meta["units"] and set(meta["checkpoints"])==set(elapsed),"incorrect fork tree")
    return table


def history(lab,name,pair):
    """Recover pending plasticity and residual free current from the V64 ancestry."""
    model,initial,source = revision_audit.history(lab,name,pair)
    folder = lab/"10/scale"/name/stop_birth.label(*pair)
    path = folder/"results.json"
    stats = json.loads(path.read_text())
    summary = json.loads((lab/"10/comparison.json").read_text())
    seed = int(name[:4])
    case, = [c for c in summary["cases"] if (c["seed"],c["hidden"],c["wiring"])==(seed,*pair)]
    digest = journal.fingerprint(path)
    require(stats["initial"]==initial and stats["source"]==source and case["source"]==digest
            and stats["binary"]==journal.fingerprint(lab/"09/echo-stop"),"incorrect starting branch")
    series = marker_compare.load(folder/"W.json.gz",stats["trace"])["history"]
    require(len(series)==36,"incomplete misleading lesson")
    for j,r in enumerate(series):
        require((r["cue"],r["example"])==revision_audit.demonstration(seed,j),"changed E10 lesson")
        model.advance(r["net"])
    visible = marker_compare.load(folder/"V.json.gz",stats["branches"]["V"]["trace"])
    require([b["step"] for b in visible]==[16,64,256,512],"different observation times")
    carry = []
    for block in visible[:2]:
        for r in block["free"]:
            require(r["sent"]==r["shown"],"not an authentic V observation")
            row = dict(r,i=model.end+1,phase="free",port=r["net"]["choice"])
            carry = field.motor(row,model.edges,carry)
            model.advance(r["net"])
        require(model.end==(136+block["step"])*WINDOW,"incorrect parent time")
    sha = journal.fingerprint(folder/"V-64.nvm")
    require(sha==visible[1]["sha256"],"different E10 V64")
    return model,carry,sha,digest,visible[2]["free"][:120]


def ancestry(lab,name,meta):
    folder = lab/"10"/name
    old,rows = archive(folder,journal.fingerprint(lab/"09/echo-stop"))
    revision_audit.schedule(old,rows)
    model,carry,sha,_,_ = history(lab,name,GUEST)
    require(all(old[k]==meta[k] for k in ("seed","layout","iso","templates","blank","hidden","wiring","binary"))
            and old["hashes"]["journal.jsonl"]==meta["parent_journal"]
            and sha==old["checkpoints"]["V64"]==journal.fingerprint(folder/"V64.nvm")==meta["checkpoints"]["V64"],
            "incorrect guest history")
    reference = {"":old["blank"]}
    for r in rows:
        if r["phase"]=="blind":
            require(reference.setdefault(r["cue"],r["stimulus"])==r["stimulus"],"unresolved V64 display")
    require(len(reference)==37,"missing E10 templates")
    return model,carry,reference


def confirm(samples,rows,texts,*,markers=False):
    """Every first appearance needs three concordant full captures before its decision."""
    known = dict(texts)
    index = 0
    for r in rows:
        cue = r["cue"] or ""
        example = cue+(r["example"] or "")
        require(r["before"]==known[""] and r["answer"]==known[r["sent"] or ""],
                "different initial screen or physical response")
        hint = r["feedback"]["text"] if markers and r["feedback"] else ""
        for text,field,lo,hi in ((hint,"after","t","input_end"),
                                 (cue,"stimulus","input_end" if markers else "t","shown"),
                                 (example,"demonstration","shown","shown_demo")):
            key = r[field]
            if text not in known:
                require(index<len(samples) and key not in known.values(),"missing or ambiguous new image")
                item = samples[index]
                index += 1
                require(item["cue"]==text and len(item["samples"])==3,"wrong stable sample count or display")
                previous = r[lo]
                for at,digest in item["samples"]:
                    require(type(at) is int and previous<at<=r[hi] and digest==key,"unstable image or timestamp")
                    previous = at
                require(previous==r[hi],"wrong selected exposure")
                known[text] = key
            require(known[text]==key,"inconsistent exposure")
    require(index==len(samples),"extra exposures")
    return known


def stable(folder,meta,rows,texts):
    path = folder/"stable.jsonl"
    samples = list(map(json.loads,path.read_text().splitlines()))
    require(journal.fingerprint(path)==meta["hashes"]["stable.jsonl"] and len(samples)==44,
            "changed or incomplete display log")
    complete = confirm(samples,rows,texts)
    require(len(complete)==len(set(complete.values()))==81,"ambiguous screen set")
    return complete


class Numerical(marker_compare.Numerical):
    markers = False

    def packet(self,item,state,phase,start,carry,shown):
        require(item["sent"]==shown,"not the observed action")
        text = item["feedback"]["text"] if self.markers and item.get("feedback") else ""
        result = super().packet(item,state,phase,start,carry,cue=item.get("cue") or "",
                                text=text,example=item.get("example") or "")
        self.totals["field_spikes"] += sum(cell>=field.EXTRA for _,cell in item["net"]["spikes"])
        return result


def audit(lab,name):
    return check_recording(lab,name,"11",schedule,ancestry,stable)


def check_recording(lab,name,series,validate,origin,confirm_images,*,validator=Numerical,
                    device=lesson.verify_actions,check_video=None):
    folder,binary = lab/series/name,lab/"09/echo-stop"
    meta,rows = archive(folder,journal.fingerprint(binary))
    table = validate(meta,rows)
    events = list(map(json.loads,(folder/"actions.jsonl").read_text().splitlines()))
    actions = device(events,rows,meta["clock"])
    timing = camera(folder,meta,rows)
    state,carry,reference = origin(lab,name,meta)
    texts = confirm_images(folder,meta,rows,reference)
    with TemporaryDirectory() as temp:
        work = Path(temp)
        rejected = repeat_audit.rejected_frames(folder,work,meta,rows,texts)
        extra = [dict(i=r["i"],before=r["stimulus"],after=r["demonstration"],answer=r["answer"])
                 for r in rows]
        images = restore(folder,rows+extra,work/"frames")
        require(set(images)==set(texts.values()),"missing RGB images")
        grid = cursor_audit.cursor_grid(texts,images)
        if check_video:
            check_video(folder,actions,images,dict(displays=texts,grid=grid),timing)
        check = validator(table,binary,images,texts,width=GUEST[0],wiring=GUEST[1])
        graphs = revision_audit.replay(check,folder,work,meta,rows,state,
                                       origin="V64",residual=carry,lesson_lag=None,markers=check.markers)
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
