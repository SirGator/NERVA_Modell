"""EFR3. Frozen optical completion on recorded sensors, without a motor path."""
import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import json
from multiprocessing import get_context
import os
from pathlib import Path

import numpy as np
from observatory import journal
from .audit import require
from . import bridge_check, retinal_bridge as bridge, retinal_regions as r
from . import retinal_wording as wording, edge_control
from .anticipation_study import header
from .hundred_controls import memory_limit
from .sequence_origin import archive, raster

SHA=journal.fingerprint
MODES=("joined","cut","matched","degree0","degree1","degree2","degree3")
ORDER=wording.ORDER


def image_bank(root,layout,sites):
    _,audit,rows=archive(root,"tests")
    require(len(rows)==audit["windows"]==272 and audit["trials"]==16,"record length")
    cache,inputs,ids,exact={},[],[],[]
    for i,row in enumerate(rows):
        require((row["trial"],row["slot"])==divmod(i,17),"image order")
        key=row["sensor"]
        if key not in cache:
            gray=raster(root/"tests",row)
            positions=layout.offsets(gray)
            hits=[dict(unit=j,offsets=list(cols)) for j,cols in enumerate(zip(*positions,strict=True))
                  if all(cols)]
            cache[key]=(len(cache),positions,hits,(gray.ravel()[sites]<=71).astype(np.uint8))
        index,_,hits,pixels=cache[key]
        require(hits==row["net"]["displacement"]["matches"],"literal optical mismatch")
        inputs.append(pixels)
        ids.append(index)
        exact.append([m["unit"] for m in hits])
    return np.stack(inputs),dict(frames=list(cache),ids=ids,locations=[v[1] for v in cache.values()],
                                  exact=exact,audit=SHA(root/"tests/audit.json")),audit


def labels(audit):
    answers=[]
    for i,t in enumerate(audit["arms"]["joined"]["trials"]):
        q=wording.TASKS[i]
        pair=wording.PAIRS[i%4//2]
        answer=pair[1][0].lower() if q%2 else pair[0][-1]
        require((t["trial"],t["task"],tuple(t["pair"]),t["expected"],t["verified_start"])==
                (i,q,pair,answer,True),"assignment")
        answers.append(answer)
    return answers


def links(patterns,bits,exact):
    require(len(bits)==len(exact) and np.all(bits<=1),"unaligned input")
    return [bridge.contacts(np.asarray(p),bits,exact) for p in patterns]


def assess(keys,answer):
    if not keys:
        return "absent"
    if keys==["quiet"]:
        return "quiet"
    if len(keys)>1:
        return "multiple"
    return "correct" if keys==[answer] else "wrong"


def read(patterns,bank,spikes,locations,outputs,exact):
    fields,accepted=bridge_check.activate(patterns,bank,spikes,locations,True)
    literal=[m["unit"] for m in accepted if all(m["offsets"])]
    require(literal==exact,"lost literal hit")
    added=[m["unit"] for m in accepted if not all(m["offsets"])]
    keys=sorted({key for i in literal+added for key in outputs[i]})
    extra=sorted({key for i in added for key in outputs[i]})
    return dict(active=[f["active"] for f in fields],winners=[f["winner"] for f in fields],
                exact=literal,added=added,keys=keys,extra=extra)


def summarize(events,targets):
    early=[]
    totals=[]
    for trial,answer in enumerate(targets):
        batch=events[17*trial:17*(trial+1)]
        require(len(batch)==17,"incomplete trial")
        early_rows=batch[:9]
        premature=[j for j,e in enumerate(early_rows) if set(e["keys"])-{"quiet"}]
        early.extend(premature)
        event=batch[9]
        category=assess(event["keys"],answer)
        totals.append(dict(trial=trial,expected=answer,early=premature,first=premature[0] if premature else None,
            early_fields=[j for j,e in enumerate(early_rows) if any(v is not None for v in e["winners"])],
            early_added=[j for j,e in enumerate(early_rows) if e["added"]],
            early_quiet=[j for j,e in enumerate(early_rows) if "quiet" in e["keys"]],
            keys=event["keys"],added=event["added"],category=category,
            clean=not premature and category=="correct",
            later_keys=sum(bool(set(e["keys"])-{"quiet"}) for e in batch[10:]),
            later_quiet=sum("quiet" in e["keys"] for e in batch[10:])))
    by_block=[]
    for b,name in enumerate(ORDER):
        group=totals[4*b:4*b+4]
        counts={key:sum(t["category"]==key for t in group)
                for key in ("correct","wrong","multiple","quiet","absent")}
        by_block.append(dict(name=name,clean=sum(t["clean"] for t in group),
                             additions=sum(bool(t["added"]) for t in group),**counts))
    return dict(trials=totals,early_total=len(early),early_trials=sum(bool(t["early"]) for t in totals),
                early_by_slot=np.bincount(early,minlength=9).tolist(),blocks=by_block)


def evaluate(data,bank,bits):
    record=data["test"]
    require(len(bits)==len(record["ids"]),"missing image")
    cache={}
    for i,index in enumerate(record["ids"]):
        if index not in cache:
            cache[index]=(bits[i],read(data["patterns"],bank,bits[i],record["locations"][index],
                                       data["outputs"],record["exact"][i]))
        else:
            require(np.array_equal(cache[index][0],bits[i]),"frozen response changed")
    observations=[cache[i][1] for i in range(len(cache))]
    events=[observations[i] for i in record["ids"]]
    return dict(observations=observations,**summarize(events,data["targets"]))


def conditions(a,other):
    picked,retina,src=a["chosen"],a["retina"],a["late_sources"]
    degree=np.bincount(src.ravel(),minlength=len(retina))
    require(np.array_equal(other["degree"],degree) and np.array_equal(other["chosen"],picked)
            and np.array_equal(other["late_sources"],src) and np.array_equal(other["retina"],retina),
            "changed EFR2 control")
    masks=bridge.masks(a)
    for i,cells in enumerate(other["cuts"][9:13]):
        code=retina*(int(degree.max())+1)+degree
        require(np.array_equal(np.sort(code[picked]),np.sort(code[cells])), "input or output degree")
        masks[f"degree{i}"]=cells[src]
    require(tuple(masks)==MODES, "ablation order")
    return masks


def trained(program,n,seed,arm,eye,a,train,test,cuts):
    """The late bank forms with all connections. Only test reads use a cut."""
    with r.tissue(program,n,seed,arm) as (state,send):
        require(np.array_equal(state["retina"],a["retina"]) and
                np.array_equal(state["source"],a["initial_sources"]), "initial graph")
        for t in range(12):
            result=send(eye["frames"][:16],learn=True)
            steps=result["steps"]
            events=[[s["frame"],*s["spikes"],s["increments"],s["exchanges"]] for s in steps]
            segment=slice(t*16,t*16+16)
            require(np.array_equal([s["response"] for s in steps],a["steps"][segment])
                    and np.array_equal(events,a["events"][segment]),"different learning history")
        wording.checkpoints(result["state"],a,"late")
        pre=np.asarray(send(train),np.uint8)
        # Each independent query clones the same frozen state. Reuse an identical vector.
        unique,inverse=np.unique(test,axis=0,return_inverse=True)
        probes={key:np.asarray(send(unique,cut=cut),np.uint8)[inverse] for key,cut in cuts.items()}
        require(np.array_equal(probes["joined"],np.asarray(send(test),np.uint8)),
                "cached response mismatch")
    require(pre.shape==test.shape[:1]+(n,) and all(bits.shape==pre.shape and np.all(bits<=1)
            for bits in probes.values()), "retinal response dimensions")
    return pre,probes


def run(old,stage,out,program,row,control,data,train,test):
    n,seed,arm=(row[k] for k in ("n","seed","arm"))
    stem=f"{n}-{seed}-{arm}"
    path=old/(stem+".npz")
    prior=stage/path.name
    require(SHA(path)==row["observations"] and SHA(prior)==control["observations"], "archive checksum")
    with np.load(path) as a,np.load(prior) as checked,np.load(old/"retina.npz") as eye:
        cuts=conditions(a,checked)
        pre,tests=trained(program,n,seed,arm,eye,a,train,test,cuts)
        bank=links(data["patterns"],pre,data["train"]["exact"])
        if (n,seed,arm)==(1024,71,"B"):
            require(bank==data["reference"],"H273 link disagreement")
        modes={key:evaluate(data,bank,bits) for key,bits in tests.items()}
        selected=int(a["chosen"].sum())
        counts={key:int(m.sum()) for key,m in cuts.items()}
        packed={key:np.packbits(v,axis=1,bitorder="little").ravel() for key,v in cuts.items()}
        with (out/path.name).open("xb") as stream:
            np.savez_compressed(stream,training=pre,**tests,**{"cut_"+k:v for k,v in packed.items()})
    name=out/(stem+".json")
    journal.store(name,dict(links=bank,modes=modes))
    return dict(n=n,seed=seed,arm=arm,selected=selected,interrupted=counts,
                baseline=row["observations"],control=control["observations"],
                spikes=SHA(out/path.name),evidence=SHA(name),counts=[[len(k) for k in g] for g in bank],
                modes={k:{field:v[field] for field in ("early_total","early_trials","early_by_slot","blocks")}
                       for k,v in modes.items()})


def measure(root,old,stage,program,out,workers):
    out.mkdir(mode=0o700,parents=True,exist_ok=False)
    first=json.loads((old/"provenance.json").read_text())
    second=json.loads((stage/"summary.json").read_text())
    require(SHA(program)==first["program"]==second["program"] and
            SHA(old/"retina.npz")==first["retina"] and SHA(old/"runs.jsonl")==second["original"]
            and SHA(stage/"runs.jsonl")==second["runs"] and SHA(stage/"retina.npz")==second["retina"],
            "different program or developmental archive")
    checkpoint=root/"H267/course.nvm"
    require(all(SHA(root/tag/"course.nvm")==SHA(checkpoint) for tag in ("H268","H271")),"visual model")
    layout=bridge.Layout(checkpoint)
    outputs=edge_control.contacts(header(checkpoint)["binding"])
    require(len(outputs)==16 and all(len(o)==1 for o in outputs),"unknown output contacts")
    with np.load(old/"retina.npz") as eye,np.load(stage/"retina.npz") as prior:
        sites=eye["sites"]
        train,history,_=image_bank(root/"H268",layout,sites)
        test,record,audit=image_bank(root/"H271",layout,sites)
        require(history["audit"]==first["audits"][0] and record["audit"]==second["audit"]
                and np.array_equal(train[9::17],eye["frames"][:16])
                and np.array_equal(test[9::17],prior["frames"]) and np.array_equal(sites,prior["sites"]),
                "missing input or changed sample")
    # Only the H268 history is read by this calibration function.
    known,_=bridge.learn(root/"H268",program)
    patterns=[p.tolist() for p in layout.patterns]
    require(known["patterns"]==patterns and known["sites"]==sites.tolist(),"H273 optical field layout")
    data=dict(train=history,test=record,targets=labels(audit),outputs=outputs,
              patterns=patterns,reference=known["links"])
    journal.store(out/"frames.json",data)
    direct=links(patterns,train,history["exact"])
    sensors=evaluate(data,direct,test)
    literal=evaluate(data,[[[] for _ in range(max(p)+1)] for p in patterns],test)
    journal.store(out/"direct.json",dict(links=direct,sensors=sensors,literal=literal))
    np.savez_compressed(out/"inputs.npz",sites=sites,training=train,test=test)
    key=lambda row: (row["n"],row["seed"],row["arm"])
    rows=list(map(json.loads,(old/"runs.jsonl").read_text().splitlines()))
    earlier={key(row):row for row in map(json.loads,(stage/"runs.jsonl").read_text().splitlines())}
    require(len(rows)==36 and {key(row) for row in rows}==
            {(n,s,a) for n in wording.SIZES for s in wording.SEEDS for a in "ABCD"},"run coverage")
    print("verified images",len(history["ids"]),len(record["ids"]),flush=True)
    print("direct",sensors["early_total"],sensors["blocks"],flush=True)
    jobs=sorted(rows,key=lambda row:-row["n"])
    with (out/"runs.jsonl").open("x") as stream,ProcessPoolExecutor(
            max_workers=workers,mp_context=get_context("spawn")) as pool:
        futures=[pool.submit(run,old,stage,out,program,row,earlier[key(row)],data,train,test) for row in jobs]
        for future in as_completed(futures):
            row=future.result()
            print(journal.compact(row),file=stream,flush=True)
            intact=row["modes"]["joined"]
            print(key(row),intact["early_total"],[k["correct"] for k in intact["blocks"]],flush=True)
    source=Path(__file__).resolve()
    summary=dict(protocol="EFR3",program=SHA(program),plan=SHA(source.parents[1]/"regionalization/EFR3.md"),
                 code=SHA(source),development=SHA(old/"runs.jsonl"),controls=SHA(stage/"summary.json"),
                 dependencies={m.__name__:SHA(Path(m.__file__)) for m in (r,bridge,bridge_check,wording,edge_control)},
                 files={p:SHA(out/p) for p in ("inputs.npz","direct.json","frames.json","runs.jsonl")},
                 recordings=[history["audit"],record["audit"]],course=SHA(checkpoint),order=ORDER,modes=MODES)
    journal.store(out/"summary.json",summary)


if __name__=="__main__":
    os.umask(0o077)
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ("archive","previous","controls","program","output"):
        cli.add_argument(name,type=Path)
    cli.add_argument("--workers",type=int,choices=(1,2,3),default=3)
    args=cli.parse_args()
    memory_limit(100_000_000)
    measure(args.archive,args.previous,args.controls,args.program,args.output,args.workers)
