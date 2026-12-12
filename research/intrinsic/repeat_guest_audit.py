"""H170. Compare the archived forecast, actual taps and all four free decisions."""
import argparse
from collections import Counter
import gzip
import json
import os
from pathlib import Path

from observatory import journal
from .audit import require
from . import clause_audit as previous, duration_audit, duration_replay, order_audit, order_probe
from . import repeat_guest as lab, repeat_lesson as course, route_audit, terminal_audit as k
from .hundred import GIB
from .hundred_audit import exact
from .long_audit import checked_lines
from .local_check import history
from .local_pattern import patterns
from .order_replay import memory
from . import tail_motor, dendrite


def forecast(folder,reference,case,rows):
    t, = (r for r in reference["results"] if (r["arm"],r["cue"],r["task"])==
          ("lag-matched",case.cue,case.task))
    j = t["trial"]
    path = folder/f"{j}.json.gz"
    require(journal.fingerprint(path)==reference["traces"][j],"H169 trace")
    prediction = json.loads(gzip.decompress(path.read_bytes()))
    nets = prediction["nets"][case.arm]
    first = t["keys"][1+lab.ARMS.index(case.arm)]
    require(prediction["trial"]==j and len(nets)==3 and nets[2]["keys"]==([first] if first else []),
            "archived first choice")
    return dict(reference=j,trial=rows[0]["trial"],expected=first,
                sensors=prediction["sensors"]==[r["sensor"] for r in rows[:3]],
                measurements=all(exact(a,b["net"]) for a,b in zip(nets,rows[:3],strict=True)),
                first=rows[2]["sent"]==nets[2]["keys"])


def local(root,run,rows,exe):
    start,save = root/run["old"],root/run["save"]
    model,last,_ = history(start,lab.TICK)
    state = tail_motor.header(start,run["before"])
    d = memory(start)
    require(d.n==(96 if run["arm"]=="frozen" else 192),"course length")
    x = course.image(last)
    for r in rows:
        sensor = dendrite.sensor(root/"tests",r)
        now = sensor.sum(2,dtype="int16")
        z = (model.w[:,patterns(last,now)]>0).sum(axis=1)
        obs = d.advance(x,z,False)
        require(r["net"]["dendritic"]==obs,"dendritic input")
        state,_,_ = course.passive_motor.step(state,exe,r,obs["current"],True)
        x,last = order_probe.view(root/"tests",r)["ordered"],now
    require(course.same(d,memory(save)) and tail_motor.m.same_state(state,tail_motor.header(save,run["after"])),
            "changed contacts or motor endpoint")


def audit(root):
    study = lab.verify(root)
    folder = root/"tests"
    meta = k.read(folder/"meta.json")
    require((meta["protocol"],meta["role"],meta["iso"])==("H170","tests",study["iso"]) and meta["completed"]
            and meta["study"]==journal.fingerprint(root/"study.json") and meta["lessons"]==study["training"]
            and meta["setup"]==study["setup"] and sorted(meta["devices"])==k.DEVICES,"recording")
    require(meta["hashes"]=={f:journal.fingerprint(folder/f) for f in
            ("guest.mp4","journal.jsonl","actions.jsonl","clock.jsonl")} and
            meta["sources"]=={p:journal.fingerprint(Path(lab.__file__).parent/p) for p in lab.SOURCES},"files")
    rows = checked_lines(folder/"journal.jsonl",meta["hashes"]["journal.jsonl"])
    events = k.Events(folder,meta["clock"])
    src = root.parent/"setup-H169/probe"
    ref = k.read(src/"summary.json")
    exe = tail_motor.verified(root.parent/"setup-H144")
    _,bands = lab.prior.setup(root.parent/"H166")
    origins = {}
    for arm in lab.ARMS:
        old,before,tick,prev,_ = lab.origin(root,study,"tests",arm)
        origins[arm] = order_audit.endpoint(root,dict(save=old,after=before,tick=tick,count=0,pending=prev))
    last,peak = meta["clock"],0
    endpoints,batches,predictions,spans = {},[],[],[]
    for i,(run,c) in enumerate(zip(meta["runs"],lab.schedule(),strict=True)):
        old,before,tick,prev,program = lab.origin(root,study,"tests",c.arm)
        seq = rows[6*i:6*i+6]
        duration_replay.validate(c,i,6*i,run,seq)
        require((run["old"],run["before"],run["tick"],run["previous"],run["binary"])==
                (old,before,tick,prev,program) and run["save"]==f"tests/states/{c.arm}-{c.part}.nvm",
                "trial origin")
        proc,guard = run["info"],run["budget"]
        require(guard["previous_peak"]==peak and guard["raw_bytes"]==46*k.N
                and guard["reserve"]==max(46*k.N+GIB,peak+256*2**20) and guard["disk"]>=88*k.N+4*GIB
                and guard["available"]>=guard["reserve"]+6*GIB and 0<proc["peak"]<guard["reserve"]
                and proc["bytes"]==(root/run["save"]).stat().st_size,"memory guard")
        require(proc["header"]==dict(n=k.N,tick=tick,seed=71) and last<=proc["start"]<=proc["ready"]
                and seq[-1]["captured"]<=proc["saving"]<=proc["finished"],"execution clock")
        initial = origins[c.arm]
        core,ever,when = initial["core"],initial["ever"],proc["ready"]
        events.event("restore",[i,0,c.task],when,seq[0]["t"])
        events.event("handover",[i,0,"observe"],events.last+550000,seq[0]["t"])
        for r in seq:
            require(when<=r["t"]<=r["decided"]<=r["released"]<=
                    r["captured"]-(480000 if r["sent"]==["ret"] else 200000),"window clock")
            if r["external"] or r["sent"]:
                events.tap(r["external"] or r["sent"],r["decided"],r["released"],
                           "demo" if r["external"] else "neuronal")
            require(r["net"]["local"]["coupled"] and all(r["net"]["local"][k]==0
                    for k in ("up","down","formed","removed")),"plasticity")
            core,ever = route_audit.check_net(r,tick,core,ever,True,shape=lab.lab.build.SHAPE,relay=True)
            when,tick = r["captured"],tick+32
        end = order_audit.endpoint(root,run)
        require((end["weights"],end["core"],end["ever"])==(initial["weights"],core,ever),"checkpoint")
        endpoints[run["save"]] = end
        last,peak = proc["finished"],max(peak,proc["peak"])
        predictions.append(forecast(src,ref,c,seq))
        require(seq[0]["image"]==seq[2]["image"],"changed prompt")
        local(root,run,seq,exe)
        batches.append((duration_audit.score(c,seq),seq))
        spans.append((c.task,seq[0]["t"],seq[-1]["captured"]))
    events.finish()
    require(len(rows)==96 and len(endpoints)==16 and
            set(endpoints)=={str(p.relative_to(root)) for p in (folder/"states").iterdir()},"extent")
    screens = k.images(folder,rows,bands)
    require(screens["matching_task_band"]==96,"task visibility")
    camera = k.camera(folder,meta["clock"],rows[0]["t"],rows[-1]["captured"],(r["decided"] for r in rows))
    previous.video(folder,camera,bands,spans)
    pairs = [duration_audit.paired(folder,a,b) for a,b in zip(batches[::2],batches[1::2],strict=True)]
    groups = previous.quartets(folder,batches,lab.ARMS)
    background = previous.surface(folder,batches)
    arms = {a:k.totals([r for r in rows if r["arm"]==a]) for a in lab.ARMS}
    counts = Counter(g["pattern"] for g in groups)
    totals = {p:counts[p] for p in (*previous.PATTERNS.values(),"other")}
    measured = k.replay(root,"tests",study,meta,rows)
    out = dict(protocol="H170",role="tests",manifest_sha256=journal.fingerprint(folder/"meta.json"),
               source=journal.fingerprint(Path(__file__)),arms=arms,peak_acquisition=peak,camera=camera,
               screens=screens,windows=len(rows),endpoints=endpoints,trials=len(batches),pairs=pairs,
               replayed=True,peak=measured,quartets=groups,patterns=totals,surface=background,predictions=predictions)
    journal.store(folder/"audit.json",out)
    print("H169",{k:sum(r[k] for r in predictions) for k in ("sensors","measurements","first")})
    print("surface",background)
    for g in groups:
        print(g["arm"],g["cue"],g["responses"],g["hits"])
    print("passed",flush=True)


if __name__=="__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    audit(cli.parse_args().archive.resolve())
