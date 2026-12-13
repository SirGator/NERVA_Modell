"""H217. Reconstruct the frozen visual pathway, sensor/actuator history and guest outcomes."""
import argparse
import os
from pathlib import Path

import numpy as np

from observatory import journal
from .audit import require
from . import anticipation_study as lab, anticipation_build as build, anticipation_setup as prep
from . import terminal_audit as k, route_audit, long_audit as history, effect_range
from . import anticipate, live_contacts
from .clause_audit import video
from .pool_audit import stats
from .regulate_audit import trace
from .scale_audit import recorded_budget
from .provisional_audit import state, check_field
from .sequence_origin import raster


def check_prediction(net, inputs, arm, layer, on, learned):
    local = net["local"]
    expected = lab.predict(layer,inputs,arm,local["fired"])
    expected.update(optical=effect_range.response(on,local["active"],"dual"), changes=[0]*4,
                    **{f:learned[f] for f in ("afferents","contacts","confirmed")})
    require(net["prediction"]==expected,"prediction, optical activity or frozen counters")
    for j,b in enumerate(net["bins"]):
        expected_relay = [int(1<=j<=8 and p in expected["relay"]) for p in range(len(k.PORTS))]
        require(b["relay"]==expected_relay,"changed relay timing or double delivery")


def verify_run(folder,run,start,end,rows,events,last,peak):
    info = run["info"]
    recorded_budget(run["budget"],k.N,peak,info["peak"])
    require(info["bytes"]==(folder.parent/run["save"]).stat().st_size and
            info["header"]==dict(n=k.N,tick=start["tick"],seed=71) and last<=info["start"]<=info["ready"]
            and rows[-1]["captured"]<=info["saving"]<=info["finished"],"model timing or checkpoint size")
    prev,core,ever,when = start["last_action"],start["core"],start["ever"],info["ready"]
    for local,r in enumerate(rows):
        i = run["first"]+local
        trial,slot = divmod(i,9)
        episode = trial%len(lab.TASKS)
        task = lab.TASKS[episode]
        role = "own" if slot else "preview"
        require((r["i"],r["trial"],r["episode"],r["task"],r["slot"],r["arm"],r["role"],r["demo_task"])
                ==(i,trial,episode,task,slot,run["arm"],role,-1),"trial order")
        require(when<=r["t"]<=r["decided"]<=r["released"]<=r["captured"],"frame order")
        if not slot:
            events.event("restore",[trial,0,task],when,r["t"])
            events.event("handover",[trial,0,role],events.last+550000,r["t"])
        else:
            require(r["image"]==rows[local-1]["after"],"unobserved transition")
        require(r["executed"]==prev and r["external"]==r["perturb"]==[] and
                r["sent"]==(r["net"]["keys"] if slot else []),"motor copy or gate")
        core,ever = route_audit.check_net(r,run["tick"]+32*local,core,ever,True,
                                         shape=(1_012_375,52_044_805),relay=True)
        if r["sent"]:
            events.tap(r["sent"],r["decided"],r["released"],"neuronal")
        require(r["captured"]-r["released"]>=(480000 if r["sent"]==["ret"] else 200000),"settling interval")
        prev,when = r["sent"],r["captured"]
    require((prev,core,ever)==(end["last_action"],end["core"],end["ever"]) and
            start["weights"]==end["weights"],"endpoint")
    return info["finished"],max(peak,info["peak"])


def pair(folder, left, right, word):
    require(len(left) == len(right) == 9 and left[0]["role"] == right[0]["role"] == "preview", "preview")
    first = history.first_difference(left[1:], right[1:], "sent")
    count = 9 if first is None else first+2
    outside, inside = [], []
    for a, b in zip(left[:count], right[:count], strict=True):
        require(a["executed"] == b["executed"], "changed earlier motor history")
        x, y = (np.frombuffer(k.pixels(folder, r["sensor"]), np.uint8) for r in (a, b))
        diff = (x != y).reshape(800, 1280, 3).any(axis=2)
        outside.append(int(np.count_nonzero(diff & ~word)))
        inside.append(int(np.count_nonzero(diff & word)))
    return dict(first_choice=first, tasks=[left[0]["task"], right[0]["task"]],
                common_input_slots=count-1, sensor_inside_word=inside, sensor_outside_word=outside)


def outcome(own,folder,refs):
    require(len(own)==8 and all(r["role"]=="own" for r in own),"unavailable proposal scored")
    s = history.submitted(own,k.score(own,folder,refs))
    command = ("ls","pwd")[s["task"]%2]
    s["candidate_lines"] = [q["i"] for q in s["submissions"] if q["typed_line"].strip()==command]
    # The reference crop is the first result line. Further submissions cannot claim its match.
    s["intermediate"] = any(q["typed_line"]==command and q["matches_line"] for q in s["submissions"][:1])
    s["first_free"] = s["slots"][0]==s["target"][0]
    return s


def report(folder,rows,refs,masks):
    groups = [rows[i:i+9] for i in range(0,len(rows),9)]
    trials = [outcome(g[1:],folder,refs) for g in groups]
    out = dict(trials=trials,all_windows=stats(rows),own=stats([r for g in groups for r in g[1:]]),
               **{key:sum(t[key] for t in trials) for key in
                  ("primary","first_free","first","pauses","enters","backspaces","exact",
                   "wrong_command","intermediate")})
    out["pairs"] = [pair(folder,groups[i],groups[i+1],masks[groups[i][0]["task"]]) for i in (0,2,4,6)]
    out["transfer"] = sum(t["primary"] for t in trials if t["task"]>=16)
    return out


def course_state(root,learned):
    require(journal.fingerprint(root/"course.jsonl")==learned["trace"],"changed course")
    records = k.h.lines(root/"course.jsonl")
    _,demos = lab.teaching(root)
    require([(r["i"],r["sensor"]) for r in records]==[(r["i"],r["sensor"]) for r in demos],
            "shifted teaching sequence")
    layer = lab.validate_course(root,[r["net"] for r in records])
    require((len(layer.seen),sum(map(len,layer.coactive)),
             sum(n==2 for row in layer.coactive for n in row.values())) ==
            (learned["afferents"],learned["contacts"],learned["confirmed"]),"contact totals")
    for key,name,tick in (("start","start.nvm",lab.START),("endpoint","course.nvm",lab.END)):
        require(state(root,name,learned[key]["sha256"],tick,[])==learned[key],"course checkpoint")
    return layer


def audit(root,quick):
    folder = root/"tests"
    study = build.verify(root)
    learned = lab.course(root)
    meta = k.read(folder/"meta.json")
    iso,bands,masks,setup = prep.setup(root)
    require(meta.get("completed") and (meta["protocol"],meta["role"],meta["iso"])==("H217","tests",iso)
            and sorted(meta["devices"])==k.DEVICES and meta["setup"]==journal.fingerprint(root/"setup/meta.json")
            and iso==study["iso"] and meta["study"]==journal.fingerprint(root/"study.json")
            and meta["sources"]==lab.sources() and meta["course"]==journal.fingerprint(root/"course.json")
            and learned["completed"]<=meta["created"] and k.read(root/"setup/meta.json")["completed"]<=meta["created"]
            and meta["hashes"]=={p:journal.fingerprint(folder/p) for p in
                    ("guest.mp4","journal.jsonl","clock.jsonl","actions.jsonl")},"recording provenance")
    rows = history.checked_lines(folder/"journal.jsonl",meta["hashes"]["journal.jsonl"])
    require(len(rows)==216 and len(meta["runs"])==24,"coverage")
    old = root.parent/"H211/train/audit.json"
    require(journal.fingerprint(old)==study["training"],"changed demonstration references")
    refs = [set(line) for line in k.read(old)["demo_line_hashes"]]
    layer = course_state(root,learned)
    model,_,_ = live_contacts.history(root/"course.nvm",lab.END)
    saved = lab.header(root/"course.nvm")["prediction"]
    start = learned["endpoint"]
    last,peak = meta["clock"],0
    events = k.Events(folder,meta["clock"])
    endpoints,currents = {},{}
    for spec,run in zip(lab.schedule(),meta["runs"],strict=True):
        arm,part,j,task = spec
        save = f"tests/states/{arm}-{part}.nvm"
        require((run["first"],run["arm"],run["part"],run["binary"],run["count"],run["old"],
                 run["before"],run["save"],run["tick"],run["previous"])==
                (j*9,arm,part,arm,9,"course.nvm",start["sha256"],save,lab.END,[]),"checkpoint history")
        end = state(root,save,run["after"],lab.END+32*9,run["pending"])
        batch = rows[j*9:(j+1)*9]
        last,peak = verify_run(folder,run,start,end,batch,events,last,peak)
        check_field(root,run,batch,True)
        require(lab.header(root/save)["prediction"]==saved,"prediction learned during test")
        previous,inputs = None,None
        for r in batch:
            if r["sensor"]!=previous:
                inputs = anticipate.features(raster(folder,r),"pooled")
                previous = r["sensor"]
            check_prediction(r["net"],inputs,arm,layer,model.on,learned)
        currents[save] = trace(root,run,start,end,batch,True)
        endpoints[save] = end
        print("checked",j,task,flush=True)
    events.finish()
    require(set(endpoints)=={str(p.relative_to(root)) for p in (folder/"states").iterdir()},"unexpected state")
    screens = k.images(folder,rows,bands)
    require(screens["matching_task_band"]==len(rows),"assignment missing")
    camera = k.camera(folder,meta["clock"],rows[0]["t"],rows[-1]["captured"],(r["decided"] for r in rows))
    video(folder,camera,bands,[(g["task"],g["t"],rows[g["i"]+8]["captured"]) for g in rows[::9]])
    groups = {arm:report(folder,[r for r in rows if r["arm"]==arm],refs,masks) for arm in lab.TEST}
    out = dict(protocol="H217",currents=currents,role="tests",manifest_sha256=journal.fingerprint(folder/"meta.json"),
               source=journal.fingerprint(Path(__file__)),endpoints=endpoints,peak_acquisition=peak,camera=camera,
               historical_setup=setup,screens=screens,arms=groups,demo_line_hashes=[sorted(v) for v in refs],
               windows=len(rows),trials=len(rows)//9,primary=sum(v["primary"] for v in groups.values()),replayed=False)
    if not quick:
        out["peak"] = k.replay(root,"tests",study,meta,rows)
        out["replayed"] = True
    journal.store(folder/("audit-quick.json" if quick else "audit.json"),out)
    print("verified",len(rows),out["primary"],"/",out["trials"],flush=True)


if __name__=="__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("--quick",action="store_true")
    args = cli.parse_args()
    audit(args.archive.resolve(),args.quick)
