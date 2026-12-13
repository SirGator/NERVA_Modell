"""H274. Reuse measured core arrivals through the first different action or inhibition."""
import argparse
from contextlib import contextmanager
import json
import os
from pathlib import Path
import subprocess

from observatory import journal
from .audit import require
from .anticipation_study import header
from . import retinal_completion as optical, shift_control as shift, quiet_build
from .hundred_controls import memory_limit
from .sequence_origin import archive
from .terminal_audit import PORTS, read

SHA=journal.fingerprint
SRC=Path(__file__).parents[1]/"examples/retinal_motor.rs"


def motor_rule(text):
    body=text.split("fn motor_input(",1)[1].split("\n}",1)[0].split("{",1)[1]
    return "".join(body.split())


def drive(net,keys,block):
    """Replace only the visual input. Remove a contributor before taking the union."""
    require(set(keys)<=set(PORTS)|{"quiet"},"invalid contact")
    p,s,l,q=net["prediction"],net["source"],net["local"],net["successor"]
    channels=set(s["prediction"]["fired"])|set(l["fired"])|set(q["fired"])
    if not block:
        channels.update(p["fired"])
    channels.update(PORTS.index(k) for k in keys if k!="quiet")
    inhibited=("quiet" in keys or net["quiet"]["fired"][0] or
               s["quiet"]["connected"] or q["held"] or q["quiet"])
    return tuple(sorted(channels)),bool(inhibited)


def decode(spikes,arrivals):
    require(len(spikes)==len(arrivals)==32 and all(len(b)==len(PORTS) and set(b)<={0,1}
            for b in spikes),"wrong motor shape")
    times={key:[i for i,b in enumerate(spikes) if b[j]] for j,key in enumerate(PORTS)}
    ranks={k:(len(x),-x[0],sum(a[j] for a in arrivals))
           for j,(k,x) in enumerate(times.items()) if x}
    best=max(ranks.values(),default=None)
    winners=[k for k,v in ranks.items() if v==best]
    return {k:x for k,x in times.items() if x},winners if len(winners)==1 else []


@contextmanager
def engine(binary):
    with subprocess.Popen([binary],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True) as p:
        try:
            yield p
        finally:
            p.stdin.close()
            require(p.wait()==0,"isolated motors failed")


class Trial:
    def __init__(self,proc,start,rows):
        self.rows=rows
        self.proc=proc
        self.start=journal.compact(start)
        self.memo={}
        self.arrivals=[[b["motor_arrivals"] for b in r["net"]["bins"]] for r in rows]
        self.actual=[]
        for row in rows:
            net=row["net"]
            shift.routed(net,row["executed"])
            self.actual.append((tuple(net["prediction"]["relay"]),net["quiet"]["connected"]))

    def compute(self,commands):
        # Cache only identical drive histories within this one trial and starting state.
        if commands in self.memo:
            return self.memo[commands]
        trace=[]
        print(self.start,file=self.proc.stdin)
        for i,(enabled,inhibited) in enumerate(commands):
            frame=dict(arrivals=self.arrivals[i],enabled=[j in enabled for j in range(len(PORTS))],
                       inhibited=inhibited)
            print(journal.compact(frame),file=self.proc.stdin,flush=True)
            spikes=json.loads(self.proc.stdout.readline())
            times,choice=decode(spikes,self.arrivals[i])
            sent=choice if i else []
            trace.append(dict(ticks=times,decoder=choice,sent=sent,inhibition=inhibited,
                              relay=[PORTS[j] for j in enabled]))
            if sent!=self.rows[i]["sent"] or inhibited!=self.actual[i][1]:
                break
        print(file=self.proc.stdin,flush=True)
        self.memo[commands]=trace
        return trace

    def replay(self,proposals,cut=()):
        require(0<len(proposals)<=len(self.rows),"invalid replay length")
        commands=tuple(drive(r["net"],p,i in cut)
                       for i,(r,p) in enumerate(zip(self.rows[:len(proposals)],proposals,strict=True)))
        return self.compute(commands)


def validate(trace,expected):
    require(len(trace)==len(expected),"native comparison length")
    for step,record in zip(trace,expected,strict=True):
        require(all(v==record[k] for k,v in step.items()),"different motor spikes or decision")


def inputs(folder,root,rows):
    data=read(folder/"summary.json")
    require(data["protocol"]=="EFR3" and all(SHA(folder/p)==h for p,h in data["files"].items())
            and data["code"]==SHA(Path(optical.__file__)) and data["course"]==SHA(root/"H271/course.nvm")
            and data["recordings"][1]==SHA(root/"H271/tests/audit.json"),"EFR3 archive")
    frame=read(folder/"frames.json")
    seq=frame["test"]
    require(len(rows)==272 and [seq["frames"][i] for i in seq["ids"]]==[r["sensor"] for r in rows],
            "different input images")
    def expand(v):
        return [v["observations"][i]["keys"] for i in seq["ids"]]
    result={}
    direct=read(folder/"direct.json")
    for k in ("literal","sensors"):
        result[k]=expand(direct[k])
    for r,keys in zip(rows,result["literal"],strict=True):
        b=r["net"]["binding"]
        require(keys==sorted([PORTS[i] for i in b["fired"]]+(["quiet"] if b["quiet"] else [])),
                "changed complete template")
    for line in (folder/"runs.jsonl").read_text().splitlines():
        v=json.loads(line)
        stem=f'{v["n"]}-{v["seed"]}-{v["arm"]}'
        p=folder/(stem+".json")
        require(SHA(p)==v["evidence"],"changed proposal bank")
        programs=read(p)["modes"]
        require(set(programs)==set(optical.MODES),"missing interventions")
        for mode,observation in programs.items():
            result[stem+"-"+mode]=expand(observation)
    require(len(result)==254,"missing or duplicate networks")
    return result


def outcome(trace,expected):
    if len(trace)<10:
        return "early"
    sent=trace[9]["sent"]
    return "correct" if sent==[expected] else "other" if sent else "quiet"


def measure(root,folder):
    out=root/"H274"
    controls=read(root/"H273/control.json")
    _,audit,rows=archive(root/"H271","tests")
    course=root/"H271/course.nvm"
    require(controls["history"]==SHA(root/"H271/tests/audit.json") and
            controls["course"]==SHA(course) and controls["study"]=="H273" and
            len(controls["trials"])==16 and audit["windows"]==272,"H273 controls")
    require(motor_rule(SRC.read_text())==motor_rule(quiet_build.MOTOR),"motor rule changed")
    saved=header(course)
    start={k:saved[k] for k in ("tick","motor")}
    require(start["tick"]==33840 and len(start["motor"])==len(PORTS),"motor checkpoint")
    banks=inputs(folder,root,rows)
    trials=[]
    checked={key:0 for key in ("baseline","joined","cut","matched")}
    with engine(out/"retinal_motor") as proc:
        for i,control in enumerate(controls["trials"]):
            batch=rows[17*i:17*i+17]
            require(control["trial"]==i and all(r["trial"]==i for r in batch),"trial order")
            t=Trial(proc,start,batch)
            plans={k:values[17*i:17*i+17] for k,values in banks.items()}
            for mode in checked:
                key="literal" if mode=="baseline" else "1024-71-B-"+mode
                trace=t.replay(plans[key])
                validate(trace,control["paths"][mode])
                checked[mode]+=len(trace)
            traces={}
            ids={}
            for key,plan in plans.items():
                trace=t.replay(plan[:10])
                code=journal.compact(trace)
                ids[key]=traces.setdefault(code,len(traces))
            unique=[json.loads(s) for s in traces]
            # The outcome table is constructed only after simulation.
            expected=audit["arms"]["joined"]["trials"][i]["expected"]
            scores={k:outcome(unique[index],expected) for k,index in ids.items()}
            probe=plans["1024-71-B-joined"][:10]
            blocked=t.replay(probe,range(10))
            isolated=[]
            for j in range(10):
                paired=t.replay(probe[:j+1],[j])
                isolated.append(paired[-1] if len(paired)==j+1 else None)
            trials.append(dict(trial=i,expected=expected,group=control["group"],events=unique,
                               index=ids,outcomes=scores,without_prediction=blocked,isolated=isolated))
            print(i,checked,len(unique),flush=True)
    require(checked==controls["windows"],"control coverage")
    return dict(study="H274",course=SHA(course),baseline=controls["history"],controls=SHA(root/"H273/control.json"),
                vision=SHA(folder/"summary.json"),program=SHA(out/"retinal_motor"),native=SHA(SRC),
                source=SHA(Path(__file__)),plan=SHA(Path(__file__).with_name("H274.md")),checked=checked,
                trials=trials)


if __name__=="__main__":
    os.umask(0o077)
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    args=cli.parse_args()
    memory_limit(100_000_000)
    root=args.archive.resolve()
    out=root/"H274/choices.json"
    require(not out.exists() and not out.is_symlink(),"preserve prior run")
    data=measure(root,root.parent/"Regionalization/EFR3")
    with out.open("x") as stream:
        stream.write(journal.compact(data))
    print(SHA(out))
