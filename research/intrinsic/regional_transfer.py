"""EFR4. Replay the crossed H277 trials with the frozen EFR3 populations and matched cuts."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from multiprocessing import get_context
import json
import os
from pathlib import Path
import numpy as np
from observatory import journal
from .audit import require
from . import retinal_completion as eye, regional_choice as motor, tolerance_control as control
from .hundred_controls import memory_limit
from .sequence_origin import archive, raster
from .terminal_audit import PORTS, read

SHA=journal.fingerprint
REFERENCE="1024-71-B-joined"


def samples(root,rows,sites,layout):
    frames,cache,ids=[],{},[]
    for i,r in enumerate(rows):
        require((r["trial"],r["slot"])==divmod(i,17),"image order")
        if r["sensor"] not in cache:
            gray=raster(root/"tests",r)
            location=layout.offsets(gray)
            hits=[dict(unit=j,offsets=list(cols)) for j,cols in enumerate(zip(*location,strict=True))
                  if all(cols)]
            cache[r["sensor"]]=(len(cache),location,hits,(gray.ravel()[sites]<=71).astype(np.uint8))
        j,_,hits,vector=cache[r["sensor"]]
        actual=r["net"]["displacement"]["matches"]
        require(hits==[h for h in actual if all(h["offsets"])],"literal optical disagreement")
        frames.append(vector)
        ids.append(j)
    return np.stack(frames),dict(frames=list(cache),ids=ids,locations=[v[1] for v in cache.values()],
        exact=[[h["unit"] for h in cache[r["sensor"]][2]] for r in rows])


def response(data,bank,bits):
    record=data["test"]
    observations={}
    for i,index in enumerate(record["ids"]):
        if index not in observations:
            observations[index]=eye.read(data["patterns"],bank,bits[i],record["locations"][index],
                                          data["outputs"],record["exact"][i])
    return [observations[i] for i in range(len(observations))]


def experiment(row,reg,out,program,data,training,test):
    stem='{}-{}-{}'.format(row["n"],row["seed"],row["arm"])
    old,second,prior=reg/"EFR1b",reg/"EFR2",reg/"EFR3"
    files=[old/(stem+".npz"),second/(stem+".npz"),prior/(stem+".npz"),prior/(stem+".json")]
    require([SHA(p) for p in files]==[row[k] for k in ("baseline","control","spikes","evidence")],
            "prior masks or contacts changed")
    with np.load(files[0]) as a,np.load(files[1]) as b,np.load(old/"retina.npz") as retina:
        masks=eye.conditions(a,b)
        pre,tests=eye.trained(program,row["n"],row["seed"],row["arm"],retina,a,training,test,masks)
    with np.load(files[2]) as earlier:
        require(np.array_equal(earlier["training"],pre),"changed development")
        for label,mask in masks.items():
            require(np.array_equal(np.packbits(mask,axis=1,bitorder="little").ravel(),earlier["cut_"+label]),
                    "different interruption")
    bank=eye.links(data["patterns"],pre,data["train"]["exact"])
    require(bank==read(files[3])["links"],"contact drift")
    modes={key:response(data,bank,bits) for key,bits in tests.items()}
    path=out/(stem+".json")
    journal.store(path,modes)
    target=out/(stem+".npz")
    with target.open("xb") as stream:
        np.savez_compressed(stream,**tests)
    print(stem,flush=True)
    return {path.name:SHA(path),target.name:SHA(target)}


def checkpoint(reg,program,root):
    prior=reg/"EFR3"
    info=read(prior/"summary.json")
    require(info["program"]==SHA(program) and info["code"]==SHA(Path(eye.__file__)) and
            info["course"]==SHA(root/"course.nvm") and
            all(SHA(prior/name)==digest for name,digest in info["files"].items()) and
            SHA(reg/"EFR1b/retina.npz")==read(reg/"EFR1b/provenance.json")["retina"] and
            info["dependencies"]=={m.__name__:SHA(Path(m.__file__)) for m in
                                    (eye.r,eye.bridge,eye.bridge_check,eye.wording,eye.edge_control)},
            "prior optical bank")
    data=read(prior/"frames.json")
    jobs=list(map(json.loads,(prior/"runs.jsonl").read_text().splitlines()))
    require(len(jobs)==36 and {(j["n"],j["seed"],j["arm"]) for j in jobs}==
            {(n,s,a) for n in eye.wording.SIZES for s in eye.wording.SEEDS for a in "ABCD"},"coverage")
    return data,jobs


def alternatives(out,data,jobs):
    index=data["test"]["ids"]
    def expand(v):
        return [v[i]["keys"] for i in index]
    paths={k:expand(v) for k,v in read(out/"direct.json").items()}
    for j in jobs:
        stem='{}-{}-{}'.format(j["n"],j["seed"],j["arm"])
        v=read(out/(stem+".json"))
        require(set(v)==set(eye.MODES),"interruption coverage")
        paths.update({stem+"-"+key:expand(v[key]) for key in eye.MODES})
    require(len(paths)==254,"missing pathway")
    return paths


def result(trace,reference,target,success):
    end=len(trace)-1
    require(0<=end<17 and len(reference)==17,"trace length")
    def differs(i):
        return any(trace[i][k]!=reference[i][k] for k in ("sent","inhibition"))
    require(all(not differs(i) for i in range(end)) and (end==16 or differs(end)),"invalid prefix")
    same=not differs(end)
    return dict(stop=None if same else end,early=end<9,first=end>=9 and trace[9]["sent"]==[target],
                retained=bool(same and success),identical=trace==reference)


def selective(outcomes):
    """Count only opposite unanimous outcomes, keeping all other cases separate."""
    require(set(outcomes)==set(eye.MODES),"missing matched cut")
    if not outcomes["joined"]:
        return "absent"
    controls=[outcomes[k] for k in eye.MODES[2:]]
    if not outcomes["cut"] and all(controls):
        return "specific"
    if outcomes["cut"] and not any(controls):
        return "reverse"
    return "other"


def motors(root,out,data,jobs,rows,trials):
    motor_dir=root.parent/"H274"
    exe=motor_dir/"retinal_motor"
    check=read(motor_dir/"choices.json")
    require(check["program"]==SHA(exe) and check["native"]==SHA(motor.SRC)
            and check["source"]==SHA(Path(motor.__file__)),"isolated motors")
    saved=eye.header(root/"course.nvm")
    start={k:saved[k] for k in ("tick","motor")}
    limits=read(root/"limits.json")["limits"]
    paths=alternatives(out,data,jobs)
    for r,keys in zip(rows,paths[REFERENCE],strict=True):
        b=r["net"]["binding"]
        require(keys==sorted([PORTS[i] for i in b["fired"]]+(["quiet"] if b["quiet"] else [])),
                "actual proposals")
    cases=[]
    with motor.engine(exe) as proc,(out/"motor.jsonl").open("x") as stream:
        for i,t in enumerate(trials):
            batch=rows[i*17:i*17+17]
            trial=motor.Trial(proc,start,batch)
            trace={k:trial.replay(keys[i*17:i*17+17]) for k,keys in paths.items()}
            ref=trace[REFERENCE]
            motor.validate(ref,control.record([r["net"] for r in batch],batch,0,limits))
            summary={k:result(v,ref,t["expected"],t["primary"]) for k,v in trace.items()}
            select={}
            for j in jobs:
                stem='{}-{}-{}'.format(j["n"],j["seed"],j["arm"])
                select[stem]=selective({m:summary[stem+"-"+m]["retained"] for m in eye.MODES})
            cases.append(dict(trial=i,conflict=t["conflict"],target=t["expected"],success=t["primary"],
                proposals_equal={k:v[i*17:i*17+17]==paths[REFERENCE][i*17:i*17+17] for k,v in paths.items()},
                outcomes=summary,selectivity=select))
            print(journal.compact(dict(trial=i,paths=trace)),file=stream)
    journal.store(out/"results.json",cases)
    return SHA(exe)


def measure(archive_root,reg,program,out,workers):
    out.mkdir(mode=0o700,parents=True,exist_ok=False)
    root=archive_root/"H277"
    _,audit,rows=archive(root,"tests")
    require(len(rows)==audit["windows"]==272 and audit["trials"]==16 and audit["replayed"],"incomplete test")
    data,jobs=checkpoint(reg,program,root)
    layout=eye.bridge.Layout(root/"course.nvm")
    with np.load(reg/"EFR3/inputs.npz") as inputs:
        train,sites=inputs["training"],inputs["sites"]
    test,record=samples(root,rows,sites,layout)
    data={k:data[k] for k in ("patterns","train","outputs")}
    data["test"]=record
    journal.store(out/"frames.json",data)
    np.savez_compressed(out/"inputs.npz",sites=sites,test=test)
    direct=eye.links(data["patterns"],train,data["train"]["exact"])
    require(direct==read(reg/"EFR3/direct.json")["links"],"direct calibration")
    empty=[[[] for _ in range(max(p)+1)] for p in data["patterns"]]
    journal.store(out/"direct.json",dict(sensors=response(data,direct,test),literal=response(data,empty,test)))
    job=partial(experiment,reg=reg,out=out,program=program,data=data,training=train,test=test)
    files={}
    with ProcessPoolExecutor(max_workers=workers,mp_context=get_context("spawn")) as pool:
        for hashes in pool.map(job,sorted(jobs,key=lambda r:-r["n"])):
            files.update(hashes)
    exe=motors(root,out,data,jobs,rows,audit["arms"]["joined"]["trials"])
    files.update({p:SHA(out/p) for p in ("frames.json","inputs.npz","direct.json","motor.jsonl","results.json")})
    src=Path(__file__).resolve()
    journal.store(out/"summary.json",dict(protocol="EFR4",program=SHA(program),motor=exe,files=files,
        plan=SHA(src.parents[1]/"regionalization/EFR4.md"),code=SHA(src),control=SHA(Path(control.__file__)),
        previous=SHA(reg/"EFR3/summary.json"),guest=SHA(root/"tests/audit.json")))
    print(SHA(out/"summary.json"),flush=True)


if __name__=="__main__":
    os.umask(0o077)
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ("archive","regional","program","output"):
        cli.add_argument(name,type=Path)
    cli.add_argument("--workers",type=int,choices=(1,2,3),default=3)
    args=cli.parse_args()
    memory_limit(100_000_000)
    measure(args.archive,args.regional,args.program,args.output,args.workers)
