"""H197. Independent checks of actual motor copies, feedback frames, guest actions and states."""
import argparse
import os
from pathlib import Path

from observatory import journal
from .audit import require
from . import feedback_prepare as prep, feedback_study as lab, terminal_audit as k
from . import long_audit as history, route_audit, local_audit
from .binding_audit import pair
from .clause_audit import video
from .hundred_audit import exact
from .pool_audit import stats
from .regulate_audit import trace
from .scale_audit import recorded_budget


def check_net(row,tick,core,ever,test):
    local = row["net"]["local"]
    require(local["coupled"] and (not test or all(local[x]==0 for x in
            ("up","down","formed","removed"))),"coupling or local learning")
    for j,b in enumerate(row["net"]["bins"]):
        expected = [int(1<=j<=8 and p in local["fired"]) for p in range(29)]
        require(b["relay"]==expected,"coupled relay")
    return route_audit.check_net(row,tick,core,ever,test,shape=prep.build.SHAPE,relay=True)


def feedback(rows):
    end = rows[-1]
    require(len(rows)==17 and end["arm"] in ("view","reset") and end["role"]=="feedback" and
            not end["sent"] and not end["external"] and end["executed"]==rows[15]["sent"],
            "last key or observation gate")
    visible = rows[15]["after"]
    blank = rows[6]["image"]
    require(rows[0]["image"]==blank and end["image"]==end["after"]==
            (visible if end["arm"]=="view" else blank),"feedback treatment")
    return dict(trial=end["trial"],arm=end["arm"],task=end["task"],copy=end["executed"],
                actual=end["image"]==visible,blank=end["image"]==blank,proposal=end["net"]["keys"])


def verify_run(folder,run,start,end,rows,events,last,peak):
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
        restore = not slot or (not test and (slot==6 or (slot==16 and r["arm"]=="reset")))
        if restore:
            events.event("restore",[trial,slot,task],when,r["t"])
            events.event("handover",[trial,slot,role],events.last+550000,r["t"])
        else:
            if role=="feedback":
                events.event("handover",[trial,slot,role],when,r["t"])
            require(r["image"]==rows[local-1]["after"],"unobserved transition")
        require(r["executed"]==prev and r["external"]==ext and
                r["sent"]==(r["net"]["keys"] if role=="own" else []),"motor copy or gate")
        core,ever = check_net(r,run["tick"]+32*local,core,ever,test)
        keys = ext or r["sent"]
        if keys:
            events.tap(keys,r["decided"],r["released"],"demo" if ext else "neuronal")
        require(r["captured"]-r["released"]>=(480000 if keys==["ret"] else 200000),"settling interval")
        prev,when = r["sent"],r["captured"]
    require((prev,core,ever)==(end["last_action"],end["core"],end["ever"]) and
            (test or not prev) and (start["weights"]==end["weights"])==test,"endpoint")
    return info["finished"],max(peak,info["peak"])


def report(folder,rows,refs,masks):
    test = folder.name=="tests"
    groups = [rows[i:i+17] for i in range(0,len(rows),17)]
    free = [g[1:] if test else g[6:16] for g in groups]
    trials = []
    for group,own in zip(groups,free,strict=True):
        require(all(r["role"]=="own" for r in own),"unavailable proposal scored")
        s = history.submitted(own,k.score(own,folder,refs))
        s["demo_task"] = group[0]["demo_task"]
        s["candidate_lines"] = [q["i"] for q in s["submissions"]
                                if q["typed_line"].strip()==("ls","pwd")[s["task"]%2]]
        trials.append(s)
    out = dict(trials=trials,all_windows=stats(rows),own=stats([r for g in free for r in g]),
               **{key:sum(t[key] for t in trials) for key in
                  ("primary","exact","wrong_command","first","pauses","backspaces","enters")})
    if test:
        out["pairs"] = [pair(folder,groups[i],groups[i+1],masks[groups[i][0]["task"]]) for i in (0,2,4)]
        out["transfer"] = sum(t["primary"] for t in trials if t["task"] in (14,15))
    else:
        out["feedback"] = [feedback(group) for group in groups]
        out["halves"] = [stats([r for g in free[i:i+4] for r in g]) for i in (0,4)]
    return out


def common_start(rows):
    for a,b in zip(rows[:16],rows[136:152],strict=True):
        require(exact(a["net"],b["net"]) and all(a[key]==b[key] for key in
                ("image","sensor","after","executed","external","sent")),"different histories before treatment")


def audit(root,phase,quick):
    folder = root/phase
    test = phase=="tests"
    study = prep.verify(root)
    meta = k.read(folder/"meta.json")
    iso,bands,masks,setup = prep.setup(root)
    require(meta.get("completed") and (meta["protocol"],meta["role"],meta["iso"])==("H197",phase,iso)
            and sorted(meta["devices"])==k.DEVICES and meta["setup"]==study["setup"]
            and meta["study"]==journal.fingerprint(root/"study.json") and meta["sources"]==study["sources"]
            and meta["hashes"]=={p:journal.fingerprint(folder/p) for p in
                    ("guest.mp4","journal.jsonl","clock.jsonl","actions.jsonl")},"recording provenance")
    rows = history.checked_lines(folder/"journal.jsonl",meta["hashes"]["journal.jsonl"])
    require(len(rows)==(408 if test else 272),"coverage")
    start = study["parent"]
    require(local_audit.state(root,"start.nvm",start["sha256"],"poisson",prep.build.START,
                              start["last_action"])==start,"start state")
    states = {"start.nvm":start}
    if test:
        prior = k.read(root/"train/audit-quick.json")
        require(prior["manifest_sha256"]==journal.fingerprint(root/"train/meta.json") and
                k.read(root/"train/meta.json")["completed"]<=meta["created"],"training chronology")
        states.update(prior["endpoints"])
        refs = [set(line) for line in prior["demo_line_hashes"]]
    else:
        common_start(rows)
        refs = k.demos(folder,[dict(r,task=r["demo_task"]) for r in rows if r["role"]=="observe"])
    arms = lab.TEST if test else lab.TRAIN
    last,peak = meta["clock"],0
    events = k.Events(folder,meta["clock"])
    endpoints,currents = {},{}
    parts,count = (6,17) if test else (2,68)
    require(len(meta["runs"])==len(arms)*parts,"record count")
    for j,run in enumerate(meta["runs"]):
        arm,part = arms[j//parts],j%parts
        binary = "coupled/hold" if test else "coupled/balanced"
        old = f"train/states/{arm[:-1]}-{int(arm[-1])//4-1}.nvm" if test else (
              "start.nvm" if part==0 else f"train/states/{arm}-0.nvm")
        save = f"{phase}/states/{arm}-{part}.nvm"
        start = states[old]
        require((run["first"],run["arm"],run["part"],run["binary"],run["count"],run["old"],
                 run["before"],run["save"],run["tick"],run["previous"])==
                (j*count,arm,part,binary,count,old,start["sha256"],save,start["tick"],start["last_action"]),
                "checkpoint history")
        end = local_audit.state(root,save,run["after"],"coupled",run["tick"]+32*count,run["pending"])
        batch = rows[j*count:(j+1)*count]
        last,peak = verify_run(folder,run,start,end,batch,events,last,peak)
        currents[save] = trace(root,run,start,end,batch,test)
        states[save] = endpoints[save] = end
    events.finish()
    require(set(endpoints)=={str(p.relative_to(root)) for p in (folder/"states").iterdir()},"unexpected state")
    screens = k.images(folder,rows,bands)
    require(screens["matching_task_band"]==len(rows),"assignment missing")
    camera = k.camera(folder,meta["clock"],rows[0]["t"],rows[-1]["captured"],(r["decided"] for r in rows))
    video(folder,camera,bands,[(g["task"],g["t"],rows[g["i"]+16]["captured"]) for g in rows[::17]])
    groups = {arm:report(folder,[r for r in rows if r["arm"]==arm],refs,masks) for arm in arms}
    out = dict(protocol="H197",currents=currents,role=phase,manifest_sha256=journal.fingerprint(folder/"meta.json"),
               source=journal.fingerprint(Path(__file__)),endpoints=endpoints,peak_acquisition=peak,camera=camera,
               historical_setup=setup,screens=screens,arms=groups,demo_line_hashes=[sorted(v) for v in refs],
               windows=len(rows),trials=len(rows)//17,primary=sum(v["primary"] for v in groups.values()),replayed=False)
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
