"""H209. Verify both histories without giving the model any intervention labels."""
import argparse
import os
from pathlib import Path

from observatory import journal
from .audit import require
from . import interference_study as lab, feedback_audit as ref, feedback_prepare as prep
from . import live_contacts as optical, long_audit as history, terminal_audit as k
from .feedback_audit import check_net
from .long_audit import checked_lines
from .pool_audit import stats
from .provisional_audit import state, check_field
from .scale_audit import recorded_budget


def check_interruption(row,nxt,events,records,test):
    timed = not test and row["slot"] in (6,9,12,15)
    erase = timed and row["arm"]=="erase"
    require(row["perturb"]==(["backspace"] if erase else []),"intervention schedule")
    when = row["captured"]
    if not timed:
        return when
    require(nxt is not None and nxt["trial"]==row["trial"] and nxt["slot"]==row["slot"]+1
            and nxt["executed"]==row["sent"] and nxt["t"]>=when+335000,
            "timing or own key copy after interruption")
    if not erase:
        return when+335000
    events.event("keys",["backspace"],when,nxt["t"],"interference")
    down = events.last
    events.event("keys",[],down+55000,nxt["t"]-280000,"interference")
    records.append(dict(i=row["i"],trial=row["trial"],slot=row["slot"],episode=row["episode"],
                        own=row["sent"],before=row["after"],after=nxt["image"],
                        changed=row["after"]!=nxt["image"],down=down,up=events.last))
    return events.last+280000


def common(rows):
    a,b = rows[:136],rows[136:]
    require(len(a)==len(b)==136,"paired learning")
    for x,y in zip(a[:7],b[:7],strict=True):
        require(ref.exact(x["net"],y["net"]) and all(x[key]==y[key] for key in
                ("image","sensor","after","executed","external","sent")),"inputs before first interruption")
    first = {key:next((i for i,(l,r) in enumerate(zip(a,b,strict=True)) if l[key]!=r[key]),None)
             for key in ("image","sensor","sent","executed")}
    first["local"] = next((i for i,(l,r) in enumerate(zip(a,b,strict=True))
                           if l["net"]["local"]!=r["net"]["local"]),None)
    return first


def last_frame(group):
    end = group[-1]
    require(end["role"]=="feedback" and end["executed"]==group[-2]["sent"] and
            not end["sent"] and end["image"]==end["after"] and
            group[0]["image"]==group[6]["image"],"last effect")
    return dict(trial=end["trial"],arm=end["arm"],task=end["task"],copy=end["executed"],
                actual=end["image"]==group[-2]["after"],blank=end["image"]==group[6]["image"],
                proposal=end["net"]["keys"])


def verify_run(folder,run,start,end,rows,events,last,peak,interruptions):
    test = folder.name=="tests"
    info = run["info"]
    recorded_budget(run["budget"],k.N,peak,info["peak"])
    require(info["bytes"]==(folder.parent/run["save"]).stat().st_size and
            info["header"]==dict(n=k.N,tick=start["tick"],seed=71) and last<=info["start"]<=info["ready"]
            and rows[-1]["captured"]<=info["saving"]<=info["finished"],"model timing or checkpoint size")
    prev,core,ever,when = start["last_action"],start["core"],start["ever"],info["ready"]
    for local,r in enumerate(rows):
        i = run["first"]+local
        trial,slot = divmod(i,17)
        episode = trial%(6 if test else 8)
        task = (8,9,12,13,14,15)[episode] if test else (8,9,9,8)[episode%4]
        if test:
            role = "preview" if not slot else "own"
        else:
            role = "observe" if slot<6 else "feedback" if slot==16 else "own"
        demo = task%2 if role=="observe" else -1
        ext = k.COMMANDS[demo][slot:slot+1] if demo>=0 else []
        require((r["i"],r["trial"],r["episode"],r["task"],r["slot"],r["arm"],r["role"],r["demo_task"])
                ==(i,trial,episode,task,slot,run["arm"],role,demo),"trial order")
        require(when<=r["t"]<=r["decided"]<=r["released"]<=r["captured"],"frame order")
        restore = not slot or (not test and (slot==6))
        if restore:
            events.event("restore",[trial,slot,task],when,r["t"])
            events.event("handover",[trial,slot,role],events.last+550000,r["t"])
        else:
            if role=="feedback":
                events.event("handover",[trial,slot,role],when,r["t"])
            if not rows[local-1]["perturb"]:
                require(r["image"]==rows[local-1]["after"],"unobserved transition")
        require(r["executed"]==prev and r["external"]==ext and
                r["sent"]==(r["net"]["keys"] if role=="own" else []),"motor copy or gate")
        core,ever = check_net(r,run["tick"]+32*local,core,ever,test)
        keys = ext or r["sent"]
        if keys:
            events.tap(keys,r["decided"],r["released"],"demo" if ext else "neuronal")
        require(r["captured"]-r["released"]>=(480000 if keys==["ret"] else 200000),"settling interval")
        when = check_interruption(r,rows[local+1] if local+1<len(rows) else None,events,interruptions,test)
        prev = r["sent"]
    require((prev,core,ever)==(end["last_action"],end["core"],end["ever"]) and
            (test or not prev) and (start["weights"]==end["weights"])==test,"endpoint")
    return info["finished"],max(peak,info["peak"])


def report(folder,rows,refs,masks):
    if folder.name=="tests":
        return ref.report(folder,rows,refs,masks)
    groups = [rows[i:i+17] for i in range(0,len(rows),17)]
    free = [g[6:16] for g in groups]
    trials = []
    for group,own in zip(groups,free,strict=True):
        require(all(r["role"]=="own" for r in own),"unavailable proposal scored")
        physical = [dict(r,sent=r["sent"]+r["perturb"]) for r in own]
        s = history.submitted(physical,k.score(own,folder,refs))
        s["demo_task"] = group[0]["demo_task"]
        s["candidate_lines"] = [q["i"] for q in s["submissions"]
                                if q["typed_line"].strip()==("ls","pwd")[s["task"]%2]]
        trials.append(s)
    out = dict(trials=trials,all_windows=stats(rows),own=stats([r for g in free for r in g]),
               **{key:sum(t[key] for t in trials) for key in
                  ("primary","exact","wrong_command","first","pauses","backspaces","enters")})
    out["feedback"] = [last_frame(group) for group in groups]
    out["halves"] = [stats([r for g in free[i:i+4] for r in g]) for i in (0,4)]
    return out


def audit(root,phase,quick):
    folder,prior = root/phase,root.parent/"H203"
    test = phase=="tests"
    study = lab.verify(root)
    meta = k.read(folder/"meta.json")
    iso,bands,masks,setup = prep.setup(root.parent/"H197")
    require(meta.get("completed") and (meta["protocol"],meta["role"],meta["iso"])==("H209",phase,iso)
            and sorted(meta["devices"])==k.DEVICES and meta["setup"]==study["setup"]
            and meta["study"]==journal.fingerprint(root/"study.json") and meta["sources"]==study["sources"]
            and meta["hashes"]=={p:journal.fingerprint(folder/p) for p in
                    ("guest.mp4","journal.jsonl","clock.jsonl","actions.jsonl")},"recording provenance")
    rows = checked_lines(folder/"journal.jsonl",meta["hashes"]["journal.jsonl"])
    require(len(rows)==(408 if test else 272),"coverage")
    start = study["parent"]
    require(state(root,"start.nvm",start["sha256"],start["tick"],
                                  start["last_action"])==start,"start state")
    states = {"start.nvm":start}
    interruptions = []
    first = {}
    if test:
        source = k.read(root/"train/audit-quick.json")
        require(source["manifest_sha256"]==journal.fingerprint(root/"train/meta.json") and
                k.read(root/"train/meta.json")["completed"]<=meta["created"],"training chronology")
        states.update(source["endpoints"])
        refs = [set(line) for line in source["demo_line_hashes"]]
    else:
        first = common(rows)
        orig = k.read(prior/"train/meta.json")
        sealed = k.read(prior/"train/audit.json")
        require(sealed["replayed"] and orig["study"]==study["reference"] and
                sealed["manifest_sha256"]==journal.fingerprint(prior/"train/meta.json"),"H203 rehearsal")
        refs = k.demos(folder,[dict(r,task=r["demo_task"]) for r in rows if r["role"]=="observe"])
        require([sorted(line) for line in refs]==sealed["demo_line_hashes"],"different terminal reference")
    arms = lab.TEST if test else lab.TRAIN
    last,peak = meta["clock"],0
    events = k.Events(folder,meta["clock"])
    endpoints,currents = {},{}
    groups = list(lab.schedule(test))
    for run,(arm,part,episodes) in zip(meta["runs"],groups,strict=True):
        count = len(episodes)*17
        at = episodes[0][0]*17
        binary = "coupled/hold" if test else "coupled/balanced"
        old = f"train/states/{arm[:-1]}-{int(arm[-1])//4-1}.nvm" if test else (
              "start.nvm" if part==0 else f"train/states/{arm}-0.nvm")
        save = f"{phase}/states/{arm}-{part}.nvm"
        start = states[old]
        require((run["first"],run["arm"],run["part"],run["binary"],run["count"],run["old"],
                 run["before"],run["save"],run["tick"],run["previous"])==
                (at,arm,part,binary,count,old,start["sha256"],save,start["tick"],start["last_action"]),
                "checkpoint history")
        end = state(root,save,run["after"],run["tick"]+32*count,run["pending"])
        batch = rows[at:at+count]
        last,peak = verify_run(folder,run,start,end,batch,events,last,peak,interruptions)
        check_field(root,run,batch,test)
        currents[save] = ref.trace(root,run,start,end,batch,test)
        states[save] = endpoints[save] = end
    events.finish()
    require(len(interruptions)==(0 if test else 32),"treatment count")
    require(set(endpoints)=={str(p.relative_to(root)) for p in (folder/"states").iterdir()},"unexpected state")
    screens = k.images(folder,rows,bands)
    require(screens["matching_task_band"]==len(rows),"assignment missing")
    camera = k.camera(folder,meta["clock"],rows[0]["t"],rows[-1]["captured"],(r["decided"] for r in rows))
    ref.video(folder,camera,bands,[(g["task"],g["t"],rows[g["i"]+16]["captured"]) for g in rows[::17]])
    scores = {a:report(folder,[r for r in rows if r["arm"]==a],refs,masks) for a in arms}
    out = dict(protocol="H209",currents=currents,role=phase,manifest_sha256=journal.fingerprint(folder/"meta.json"),
               source=journal.fingerprint(Path(__file__)),optics=journal.fingerprint(Path(optical.__file__)),
               baseline=journal.fingerprint(Path(ref.__file__)),
               endpoints=endpoints,peak_acquisition=peak,camera=camera,first_change=first,interference=interruptions,
               historical_setup=setup,screens=screens,arms=scores,demo_line_hashes=[sorted(v) for v in refs],
               windows=len(rows),trials=len(rows)//17,primary=sum(v["primary"] for v in scores.values()),replayed=False)
    if not quick:
        out["peak"] = k.replay(root,phase,study,meta,rows)
        out["replayed"] = True
    journal.store(folder/("audit-quick.json" if quick else "audit.json"),out)
    print("verified",phase,len(rows),out["primary"],"/",out["trials"],flush=True)


if __name__=="__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("phase",choices=("train","tests"))
    cli.add_argument("--quick",action="store_true")
    args = cli.parse_args()
    audit(args.archive.resolve(),args.phase,args.quick)
