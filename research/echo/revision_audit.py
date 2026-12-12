"""E10. Separate the physical action from the delivered RGB frame and reconstruct every branch."""
import argparse
from collections import Counter
import json
from pathlib import Path
import random
from tempfile import TemporaryDirectory

from observatory import journal
from . import cursor_audit, field_audit as field, lesson_audit as lesson
from . import marker_compare, mixed_audit, mixed_score, repeat_audit, revision, stop_audit, stop_birth
from .audit import require
from .lesson import process
from .transfer_audit import FROZEN, WINDOW, archive, camera, restore

CONTROL = ("C16","C64")
GUEST = (32768,101)


def probes(seed):
    cues = ["a","d","x","x "," x","xx"," ","  "]+stop_audit.FRESH
    return random.Random(seed).sample(cues,36)


def blocks():
    yield "B","baseline","blind",36,"K",None
    yield "wrong","mislead","lesson",36,"K","W"
    yield "W","immediate","blind",36,"W",None
    for first,last in (("V16","V64"),("C16","C64")):
        yield first,"practice","free",16,"W",first
        yield first,"immediate","blind",36,first,None
        yield last,"practice","free",48,first,last
        yield last,"immediate","blind",36,last,None


def demonstration(seed,j):
    cue = "ad"[(j+int(seed==7813))%2]
    return cue,"a" if cue=="d" else "d"


def schedule(meta,rows):
    require(all(meta.get(k) is True for k in ("revision","spacing","field","lesson","settled"))
            and not any(meta.get(k) for k in ("delay","stop","repeat","marker"))
            and meta["source"]=="demonstration" and meta.get("model") is None and meta.get("digest") is None
            and meta["lags"]=={"wrong":600} and (meta["hidden"],meta["wiring"])==GUEST
            and (meta["seed"],meta["layout"]) in ((7811,"normal"),(7813,"reverse"))
            and meta["rows"]==len(rows)==380,"unexpected E10 configuration")
    seed = meta["seed"]
    table = "ad" if seed==7811 else "da"
    view = probes(seed)
    units,pids,index = [],set(),0
    elapsed = {"K":100*WINDOW}
    for arm,stage,phase,n,parent,child in blocks():
        pid = rows[index]["pid"]
        require(type(pid) is int and pid>0 and pid not in pids,"reused process")
        pids.add(pid)
        units.append(dict(arm=arm,stage=stage,phase=phase,start=index,count=n,
                          parent=parent,child=child,pid=pid))
        end = elapsed[parent]
        for j in range(n):
            r = rows[index]
            require((r["i"],r["j"],r["arm"],r["stage"],r["phase"],r["pid"])==
                    (index,j,arm,stage,phase,pid),f"block boundary at {index}")
            cue,example = (demonstration(seed,j) if phase=="lesson" else
                           (view[j] if phase=="blind" else None,None))
            expected = mixed_audit.expected(cue) if cue else None
            require((r["cue"],r["example"],r["expected"],r["feedback"],r["reply_to"])==
                    (cue,example,expected,None,None) and r["misleading"] is (phase=="lesson"),
                    f"unexpected exercise or intervention at {index}")
            sent = meta["templates"].get(r["answer"])
            require(sent==r["sent"] and (sent is not None or r["answer"]==meta["blank"]),
                    f"missing physical answer at {index}")
            net = r["net"]
            require((net["start"],net["end"])==(end+1,end+WINDOW),f"model time at {index}")
            lesson.verify_motor(r,table)
            if phase=="blind":
                require(all(net[k]==0 for k in FROZEN) and not net["views"][0] and not net["views"][2],
                        "learning or hint in a blind test")
            if phase=="free":
                require(net["views"]==[[],[],[]],"stimulus before spontaneous decision")
            if phase=="free" and arm in CONTROL:
                require(r.get("observed")==meta["blank"] and not net["consequence"]
                        and type(r.get("observed_at")) is int and r["captured"]<r["observed_at"]<=r["completed"],
                        "missing or early cleared input")
            else:
                require("observed_at" not in r and "observed" not in r,"incorrect observation mode")
            index += 1
            end += WINDOW
        if child:
            elapsed[child] = end
    require(units==meta["units"] and set(meta["checkpoints"])==set(elapsed),"incorrect fork tree")
    return table


def device(events,rows,clock):
    return lesson.verify_actions(events,rows,clock,after_clear=CONTROL)


def history(lab,name,pair):
    source,initial,state = stop_audit.history(lab,name,pair)
    folder = lab/"09/stop/scale"/name/stop_birth.label(*pair)
    path = folder/"results.json"
    previous = json.loads(path.read_text())
    branch = previous["branches"]["K"]
    require(previous["initial"]==initial and previous["birth"]==journal.fingerprint(source.parent/"results.json")
            and previous["binary"]==journal.fingerprint(lab/"09/echo-stop")
            and branch["state"]==journal.fingerprint(folder/"K.nvm"),"wrong E9f basis")
    training = marker_compare.load(folder/"K.json.gz",branch["trace"])["history"]
    require(len(training)==32,"incomplete E9f K")
    for r in training:
        state.advance(r["net"])
    require(state.end==100*WINDOW,"incorrect initial time")
    return state,branch["state"],journal.fingerprint(path)


def ancestry(lab,name,meta):
    parent = lab/"09/stop"/name
    old,rows = archive(parent,journal.fingerprint(lab/"09/echo-stop"))
    stop_audit.schedule(old,rows)
    state,sha,_ = history(lab,name,GUEST)
    require(all(old[k]==meta[k] for k in ("seed","layout","iso","templates","blank","hidden","wiring","binary"))
            and old["hashes"]["journal.jsonl"]==meta["parent_journal"]
            and sha==old["checkpoints"]["K"]==journal.fingerprint(parent/"K.nvm")==meta["checkpoints"]["K"]
            and meta["reference_journal"]==journal.fingerprint(lab/"08/long"/name/"journal.jsonl"),
            "incorrect guest history")
    return state,revision.references(lab,meta)


def check_spikes(row,views,result,outgoing):
    net = row["net"]
    direct = [(t,s) for t,s in net["spikes"] if s<field.EXTRA]
    projected = dict(row,net=dict(net,spikes=direct))
    lesson.check_spikes(projected,views,result,gap=600 if row["phase"]=="lesson" else 300)
    extra = sorted((t,s) for t,s in net["spikes"] if s>=field.EXTRA)
    require(extra==field.field_spikes(outgoing,[(t,s) for t,s in direct if s<field.COPY]),
            "invalid impulses in the additional cells")
    return extra


class Numerical(marker_compare.Numerical):
    def packet(self,item,state,phase,start,carry,shown):
        net = item["net"]
        r = dict(item,i=start,phase=phase,port=net["choice"])
        require((net["start"],net["end"])==(start,start+WINDOW-1),"wrong model clock")
        lesson.verify_motor(r,self.table)
        cue,example = r.get("cue") or "",r.get("example") or ""
        require((phase=="free")== (not cue) and (phase=="lesson")==bool(example),"unexpected input")
        views = [[],self.sensors("",cue),self.sensors(cue,cue+example)]
        effect = self.sensors("",shown or "")
        require(net["views"]==views and net["active"]==views[1] and net["consequence"]==effect,
                "changed sensory event")
        key = phase,cue,example,r["port"],shown
        pattern = [(t-start,c) for t,c in net["spikes"]]
        if key not in self.patterns:
            check_spikes(r,views,effect,self.outgoing)
            self.patterns[key] = pattern
        require(pattern==self.patterns[key],"unexpected impulse train")
        following = field.motor(r,state.edges,carry)
        if phase=="blind":
            require(all(net[k]==0 for k in FROZEN),"plasticity during testing")
        else:
            state.advance(net)
        require(net["neurons"]==field.EXTRA+self.width and net["synapses"]==len(self.fixed)+len(state.edges)
                and net["edges"]==[sum(p==i for s,p in state.edges) for i in (0,1)],"wrong topology")
        self.totals.update({phase:1,"potentials":2,"spikes":len(pattern),
                            "field_spikes":sum(s>=field.EXTRA for _,s in pattern)})
        return following


def replay(check,folder,work,meta,rows,initial,*,origin="K",residual=(),lesson_lag=600,markers=False):
    """Replay the physical forks. A free parent may have nonzero residual current."""
    states = {origin:(initial,residual)}
    hashes = meta["checkpoints"]
    graphs = {origin:check.inspect(folder/(origin+".nvm"),hashes[origin],initial)}
    for unit in meta["units"]:
        parent,child,phase = (unit[k] for k in ("parent","child","phase"))
        snapshot,carry = states[parent]
        state = marker_compare.copy_state(snapshot)
        source = folder/(parent+".nvm")
        target = work/(child+".nvm") if child else None
        lag = lesson_lag if phase=="lesson" else None
        offset = state.end
        delayed = phase=="free" and unit["arm"] in CONTROL
        with process(check.binary,source,phase,target,field=GUEST,lag=lag) as (decide,observe,_):
            for j in range(unit["count"]):
                r = rows[unit["start"]+j]
                cue = r["cue"] or ""
                shown = None if delayed else r["sent"]
                hint = r["feedback"]["text"] if markers and r["feedback"] else ""
                for key,text in (("before",""),("after",hint),("stimulus",cue),
                                 ("demonstration",cue+(r["example"] or "")),("answer",r["sent"] or "")):
                    require(check.texts[text]==r[key],f"changed {key} image at {r['i']}")
                choice = decide(*(check.images[r[k]] for k in ("before","after","stimulus","demonstration")))
                require(choice==dict(choice=r["port"],noise=r.get("noise")),"changed physical choice")
                key = check.table[choice["choice"]] if choice["choice"] is not None else ""
                observation = check.texts["" if delayed else key]
                require(observation==r.get("observed",r["answer"]) and observe(check.images[observation])==r["net"],
                        f"changed actual observation at {r['i']}")
                carry = check.packet(r,state,phase,offset+j*WINDOW+1,carry,shown)
        require(journal.fingerprint(source)==hashes[parent],"altered parent")
        if child:
            require(journal.fingerprint(folder/target.name)==hashes[child],"changed recorded state")
            graphs[child] = check.inspect(target,hashes[child],state)
            states[child] = state,carry
    return graphs


def audit(lab,name):
    folder,binary = lab/"10"/name,lab/"09/echo-stop"
    meta,rows = archive(folder,journal.fingerprint(binary))
    table = schedule(meta,rows)
    events = list(map(json.loads,(folder/"actions.jsonl").read_text().splitlines()))
    actions = device(events,rows,meta["clock"])
    timing = camera(folder,meta,rows)
    state,texts = ancestry(lab,name,meta)
    with TemporaryDirectory() as temp:
        work = Path(temp)
        rejected = repeat_audit.rejected_frames(folder,work,meta,rows,texts)
        extra = [dict(i=r["i"],before=r["stimulus"],after=r["demonstration"],answer=r["answer"])
                 for r in rows]
        images = restore(folder,rows+extra,work/"frames")
        require(set(images)==set(texts.values()) and len(images)==39,"ambiguous or missing frames")
        grid = cursor_audit.cursor_grid(texts,images)
        check = Numerical(table,binary,images,texts,width=GUEST[0],wiring=GUEST[1])
        graphs = replay(check,folder,work,meta,rows,state)
    return dict(seed=meta["seed"],layout=meta["layout"],binary=meta["binary"],checkpoints=graphs,
                journal=meta["hashes"]["journal.jsonl"],units=meta["units"],rejected_frames=rejected,
                device=actions,camera=timing,pixels=dict(displays=texts,grid=grid),motor=check.totals,
                tests={u["arm"]:{r["cue"]:r["sent"] for r in rows if r["arm"]==u["arm"]
                                 and r["phase"]=="blind"} for u in meta["units"] if u["phase"]=="blind"})


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab",type=Path)
    parser.add_argument("name",choices=mixed_score.NAMES)
    args = parser.parse_args()
    print(journal.compact(audit(args.lab.resolve(),args.name)))
