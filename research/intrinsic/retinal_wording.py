"""EFR2. Paired H271 probes on the archived EFR1b networks and one control per B run."""
import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
from contextlib import contextmanager
import hashlib
import json
from multiprocessing import get_context
import os
from pathlib import Path
import subprocess

import numpy as np
from .audit import require
from .hundred_controls import memory_limit
from . import retinal_regions as r, retinal_balance, retinal_overlap, retinal_trace

ORDER = ("give", "show", "symbol", "reordered")
PAIRS = (("Brayx","Ymint"), ("Branaxy","Xmint"))
TASKS = (43,44,44,43,47,48,48,47,49,50,50,49,51,52,52,51)
OLD = (3,2,4,5)
CONTROLS = ("input", "minimum", "degree")
SEEDS = (71,83,97)
SIZES = (1024,4096,16384)


def pack(value):
    return json.dumps(value,ensure_ascii=False,allow_nan=False,separators=(",",":"))


def observations(root,old,program):
    """Reuse the actual 256 positions. Trial labels here only check image pairing."""
    p = json.loads((old/"provenance.json").read_text())
    require(p["program"]==r.sha(program) and p["retina"]==r.sha(old/"retina.npz")
            and p["neural"]==r.sha(Path(__file__).parents[1]/"examples/retinal_regions.rs")
            and p["study"]==r.sha(Path(r.__file__)) and p["balance"]==r.sha(Path(retinal_balance.__file__))
            and p["audits"]==[r.sha(root/t/"tests/audit.json") for t in ("H268","H269")],
            "changed EFR1b material")
    eye = np.load(old/"retina.npz")
    original,sites = retinal_balance.stratified(root)
    require(np.array_equal(eye["frames"],original) and np.array_equal(eye["sites"],sites), "site identity")
    text = (sites//1280>=80)&(sites//1280<135)
    require(text.sum()==128 and np.all((sites[~text]//1280>=265)&(sites[~text]//1280<350)), "optical bands")
    folder = root/"H271"
    _,audit,rows = r.archive(folder,"tests")
    require(audit["windows"]==len(rows)==272 and audit["trials"]==16,"recording length")
    screens = []
    records = []
    for i,(trial,row) in enumerate(zip(audit["arms"]["joined"]["trials"],rows[9::17],strict=True)):
        pair = PAIRS[(i%4)//2]
        q = TASKS[i]
        require((row["trial"],row["slot"],row["task"],trial["trial"],trial["task"],tuple(trial["pair"]))==
                (i,9,q,i,q,pair) and trial["verified_start"],"mismatched assignment")
        frame = r.raster(folder/"tests",row)<=71
        screens.append(frame)
        delta = screens[i%4]!=frame
        changed = delta.ravel()[sites]
        records.append(dict(trial=i,task=q,question="A" if q%2 else "B",pair=pair,block=i//4,
                            sensor=row["sensor"],changed_all=int(delta.sum()),changed_text=int(delta[80:135].sum()),
                            changed_list=int(delta[265:350].sum()),changed_sample=int(changed.sum()),
                            sampled_text=int(changed[text].sum()),sampled_list=int(changed[~text].sum())))
    frames = np.asarray(screens,dtype=np.uint8).reshape(16,-1)[:,sites]
    changed = frames!=np.tile(frames[:4],(4,1))
    require(np.array_equal(frames[:4],original[16+np.array(OLD)]),"unexpected difference from H269 control")
    return records,dict(sites=sites,frames=frames,question=np.array(TASKS)%2==1,text=text,
                        training=original[:16],changed=changed,original=original,
                        original_question=eye["question"])


def minimal(pick, strata, rng):
    """Preserve selected counts and attain the overlap lower bound in every stratum."""
    labels = np.unique(strata,return_inverse=True)[1]
    total = np.bincount(labels)
    wanted = np.bincount(labels[pick],minlength=len(total))
    order = np.lexsort((pick+rng.random(len(pick)),labels))
    rank = np.arange(len(order))-np.repeat(np.cumsum(total)-total,total)
    result = np.zeros_like(pick)
    result[order] = rank<wanted[labels[order]]
    count = lambda z:np.bincount(labels[z],minlength=len(total))
    require(np.array_equal(count(result),wanted) and
            np.array_equal(count(result & pick),np.maximum(0,2*wanted-total)), "unmatched control")
    return result


def masks(retina, chosen, degree, seed):
    draws = [chosen]
    for j,key in enumerate(CONTROLS):
        rng = np.random.default_rng(seed+(271,273,274)[j])
        for _ in range(4):
            if key=="input":
                other = retinal_trace.exchange(chosen,retina,rng)
            elif key=="minimum":
                other = retinal_overlap.farthest(chosen,retina,rng)
            else:
                strata = retina*(int(degree.max())+1)+degree
                other = minimal(chosen,strata,rng)
                require(np.array_equal(np.sort(degree[chosen]),np.sort(degree[other])), "degree")
            require(np.array_equal(np.bincount(retina[chosen],minlength=256),
                                   np.bincount(retina[other],minlength=256)), "control receptors")
            draws.append(other)
    return np.stack(draws)


def active(send, frames, retina):
    """Retain the complete bank of mask probes as well as the hidden-position readout."""
    hidden = np.arange(256)%4
    masked = frames[:,None,:]*(hidden!=np.arange(4)[:,None])
    all_probes = np.asarray(send(masked.reshape(-1,256)),np.uint8).reshape(len(frames),4,len(retina))
    return all_probes,all_probes[:,hidden[retina],np.arange(len(retina))]


def accuracy(actual, pred):
    if actual.size==0 or actual.min()==actual.max():
        return None
    return r.balanced(actual,pred)


def fractions(truth, predicted):
    return None if not truth.size else float(np.mean(truth==predicted))


def block_scores(eye,arrays,contrast):
    retina,selected = arrays["retina"],arrays["chosen"]
    cuts,results = arrays["cuts"],arrays["cut_response"]
    response = arrays["late_response"]
    text = eye["text"][retina]
    target = eye["frames"][:,retina]
    pref = eye["question"]==(contrast>=0)
    degree = arrays["degree"]
    rate = arrays["chosen_rate"]
    output = []
    for j,name in enumerate(ORDER):
        sl = slice(4*j,4*j+4)
        actual,pred = target[sl],response[sl]
        changed = eye["changed"][sl][:,retina]
        q = eye["question"][sl]
        diff = float(rate[sl][q].mean()-rate[sl][~q].mean())
        def loss(after):
            return [r.balanced(actual[z],pred[z])-r.balanced(actual[z],after[z])
                    for z in (pref[sl],~pref[sl])]
        losses = np.array([loss(probe[sl]) for probe in results])
        controls = {}
        for i,key in enumerate(CONTROLS):
            group = slice(1+4*i,5+4*i)
            other = losses[group].mean(0)
            controls[key] = dict(loss=other.tolist(),overlap=float(cuts[group][:,selected].mean()),
                                 outgoing=float((cuts[group]@degree).mean()),
                                 adjusted=float(losses[0,0]-losses[0,1]-other[0]+other[1]))
        frozen = response[:4]
        output.append(dict(name=name,overall=accuracy(actual,pred),text=accuracy(actual[:,text],pred[:,text]),
                      list=accuracy(actual[:,~text],pred[:,~text]),changed=accuracy(actual[changed],pred[changed]),
                      unchanged=accuracy(actual[~changed],pred[~changed]),
                      frozen=accuracy(actual[changed],frozen[changed]),raw_changed=fractions(actual[changed],pred[changed]),
                      raw_frozen=fractions(actual[changed],frozen[changed]),change_count=int(eye["changed"][sl].sum()),
                      response_change=float((pred!=frozen).mean()),contrast=diff,same_sign=bool(contrast*diff>0),
                      specificity=controls["minimum"]["adjusted"],loss=losses[0].tolist(),controls=controls))
    return output


@contextmanager
def geometry(program,source,retina,plan,observed=None,seed=None):
    """With a seed, no original replacement source is supplied to the Rust process."""
    require((observed is None)!=(seed is None), "supply either a replay or a control")
    with subprocess.Popen([program],text=True,stdin=subprocess.PIPE,stdout=subprocess.PIPE) as runner:
        def transact(item):
            runner.stdin.write(pack(item)+"\n")
            runner.stdin.flush()
            return json.loads(runner.stdout.readline())
        def send(frames,learn=False,cut=None):
            item=dict(learn=learn,frames=frames.tolist())
            if cut is not None:
                item["cut"]=np.packbits(cut,axis=1,bitorder="little").ravel().tolist()
            return transact(item)
        try:
            init=transact(dict(retina=retina.tolist(),source=source.tolist(),plan=plan,
                               observed=observed,seed=seed))
            yield init,send
        finally:
            runner.stdin.close()
    require(runner.returncode==0,"geometry process failed")


def checkpoints(state, before, key):
    for name in ("source","levels","threshold"):
        expected = before[key+"_"+("sources" if name=="source" else name)]
        require(np.array_equal(np.asarray(state[name],dtype=expected.dtype),expected), "changed "+key+" "+name)


def changes(src,new):
    target,slot = np.nonzero(src!=new)
    require(np.all(slot>0) and np.all(np.diff(target)>0), "repeated target or protected contact")
    return np.column_stack((target,slot)).tolist(),new[target,slot].tolist()


def train(state,send,eye,a,verify,plan=None,local=False):
    """The real B exchange schedule is recovered at every growth boundary."""
    retina,group,chosen = a["retina"],a["group"],a["chosen"]
    base = a["initial_sources"]
    n=len(retina)
    require(state["seen"]==0 and np.array_equal(state["retina"],retina),"input map")
    checkpoints(state,a,"initial")
    seq = np.tile(eye["training"],(12,1))
    flows,events,responses,steps,sources,swaps = [],[],[],[],[],[]
    src = base.copy()
    for start in range(0,192,4):
        batch = seq[start:start+4]
        cross = group[src]!=group[:,None]
        reply = send(batch,learn=True)
        state = reply["state"]
        new = np.array(state["source"])
        pairs,values = changes(src,new)
        if plan is not None:
            require(pairs==plan[start//4], "schedule drift")
        if local:
            for (i,_),s in zip(pairs,values,strict=True):
                require(0<min((s-i)%n,(i-s)%n)<=16 and s not in src[i],"nonlocal control")
        for (i,k),s in zip(pairs,values,strict=True):
            swaps.append([start+4,i,k,s])
        steps.append(pairs)
        sources.append(values)
        require(len(reply["steps"])==4 and state["seen"]==start+4, "training length")
        for i,(frame,step) in enumerate(zip(batch,reply["steps"],strict=True),start):
            first = frame[retina]
            require(step["frame"]==i+1 and step["spikes"][0]==int(first.sum())
                    and step["exchanges"]==(len(pairs) if i%4==3 else 0), "training timeline")
            incoming = first[src]
            last = np.asarray(step["response"],dtype=np.uint8)
            responses.append(last)
            flows.append([incoming.sum(),incoming[cross].sum(),last[chosen].sum(),chosen.sum()])
            events.append([step["frame"],*step["spikes"],step["increments"],step["exchanges"]])
        src = new
        if start+4 in (16,192):
            r.validated(state,n,base)
            if verify:
                checkpoints(state,a,"early" if start+4==16 else "late")
    rows = dict(retina=retina,initial_sources=base,late_sources=src,late_levels=np.array(state["levels"],np.uint8),
                late_threshold=np.array(state["threshold"],np.float32),group=group,chosen=chosen,
                flow=np.array(flows,np.int64),events=np.array(events,np.int64),steps=np.stack(responses),
                exchanges=np.array(swaps,np.int32).reshape(-1,4))
    if verify:
        for key in ("events","steps"):
            require(np.array_equal(rows[key],a[key][:192]),"training mismatch "+key)
        require(np.array_equal(r.probe(send,eye["original"],retina),a["late_response"]),
                "previous probe mismatch")
    return rows,steps,sources


def evaluate(send,eye,arrays,seed):
    retina,src,chosen = arrays["retina"],arrays["late_sources"],arrays["chosen"]
    frames = eye["frames"]
    probes,response = active(send,frames,retina)
    degree = np.bincount(src.ravel(),minlength=len(retina))
    cuts = masks(retina,chosen,degree,seed)
    results = np.stack([r.probe(send,frames,retina,cut[src]) for cut in cuts])
    require(np.array_equal(response,r.probe(send,frames,retina)),"probes changed state")
    for j in range(len(frames)):
        if np.array_equal(frames[j],frames[j%4]):
            require(np.array_equal(probes[j],probes[j%4]) and
                    np.array_equal(results[:,j],results[:,j%4]), "identical observations diverged")
    bands = (np.ones(len(retina),bool),eye["text"][retina],~eye["text"][retina])
    truth = frames[:,retina]
    rates = np.stack([response[:,m].mean(1) for m in bands],axis=1)
    scores = np.array([[accuracy(x[m],y[m]) for m in bands] for x,y in zip(truth,response,strict=True)],float)
    arrays.update(late_response=response,probes=probes,degree=degree,indegree=np.full(len(retina),8),
                  rates=rates,accuracy=scores,cuts=cuts,cut_response=results,chosen_rate=response[:,chosen].mean(1))


def save(out,arm,row,eye,arrays):
    seed,n = row["seed"],row["n"]
    chosen = arrays["chosen"]
    blocks = block_scores(eye,arrays,row["contrast"])
    output = out/f"{n}-{seed}-{arm}.npz"
    with output.open("xb") as file:
        np.savez_compressed(file,**arrays)
    return dict(n=n,seed=seed,arm=arm,observations=r.sha(output),chosen=int(chosen.sum()),
                outgoing=int(arrays["degree"][chosen].sum()),groups=row["groups"],contrast=row["contrast"],
                preferred="A" if row["contrast"]>=0 else "B",replacements=len(arrays["exchanges"]),
                blocks=blocks,geometry_seed=seed+275 if arm=="G" else None)


def run(old,program,geometric,out,eye,row):
    n,seed,arm = row["n"],row["seed"],row["arm"]
    file = old/f"{n}-{seed}-{arm}.npz"
    require(r.sha(file)==row["observations"], "changed EFR1b run")
    with np.load(file) as raw:
        a={key:raw[key] for key in raw.files if not key.startswith("disturbed")}
    pick,contrast = r.select(a["group"],a["late_response"][:16],eye["original_question"][:16])
    require(np.array_equal(pick,a["chosen"]) and contrast==row["contrast"]
            and row["chosen"]==int(pick.sum()), "group or preference changed")
    with r.tissue(program,n,seed,arm) as (state,send):
        require(hashlib.sha256(json.dumps(state,sort_keys=True).encode()).hexdigest()==row["initial"],
                "initial state")
        primary,steps,observed = train(state,send,eye,a,True,local=arm=="B")
        oldtrace=old.parent/"EFR1b-trace"/file.name
        if oldtrace.exists():
            require(np.array_equal(primary["flow"],np.load(oldtrace)["flow"][:192]),"old arrival series")
        evaluate(send,eye,primary,seed)
        require(np.array_equal(primary["late_response"][:4],a["late_response"][16+np.array(OLD)]),
                "H269 control responses differ")
    outputs = []
    if arm=="B":
        args = geometric,a["initial_sources"],a["retina"],steps
        with geometry(*args,observed=observed) as (state,send):
            replay,_,_ = train(state,send,eye,a,True,plan=steps,local=True)
            require(all(np.array_equal(value,primary[k]) for k,value in replay.items()),"replay changed B")
            probes,_ = active(send,eye["frames"],a["retina"])
            require(np.array_equal(probes,primary["probes"]), "B probes")
            for mask,original in zip(primary["cuts"],primary["cut_response"],strict=True):
                outcome = r.probe(send,eye["frames"],a["retina"],mask[primary["late_sources"]])
                require(np.array_equal(original,outcome), "control replay changed a lesion")
        with geometry(*args,seed=seed+275) as (state,send):
            comparison,_,_ = train(state,send,eye,a,False,plan=steps,local=True)
            require(np.array_equal(primary["exchanges"][:,:3],comparison["exchanges"][:,:3]),
                    "geometry control altered event schedule")
            evaluate(send,eye,comparison,seed)
        outputs.append(save(out,"G",row,eye,comparison))
    outputs.insert(0,save(out,arm,row,eye,primary))
    return outputs


def measure(root,old,program,geometric,out,workers):
    out.mkdir(mode=0o700,parents=True,exist_ok=True)
    require(not any((out/p).exists() for p in ("retina.npz","summary.json","runs.jsonl")),
            "preserve existing results")
    records,eye = observations(root,old,program)
    rows = list(map(json.loads,(old/"runs.jsonl").read_text().splitlines()))
    expected = {(n,s,a) for n in SIZES for s in SEEDS for a in "ABCD"}
    require(len(rows)==36 and {(x["n"],x["seed"],x["arm"]) for x in rows}==expected,"run identity")
    np.savez_compressed(out/"retina.npz",**eye)
    # Distribute the longest paired controls first. All seeds are per case.
    jobs = sorted(rows,key=lambda x:(x["n"]*(3 if x["arm"]=="B" else 1)),reverse=True)
    with (out/"runs.jsonl").open("x") as sink,ProcessPoolExecutor(
            max_workers=workers,mp_context=get_context("spawn")) as pool:
        futures=[pool.submit(run,old,program,geometric,out,eye,row) for row in jobs]
        for future in as_completed(futures):
            for result in future.result():
                print(pack(result),file=sink,flush=True)
                print(result["n"],result["seed"],result["arm"],
                      [round(block["overall"],5) for block in result["blocks"]],flush=True)
    complete = list(map(json.loads,(out/"runs.jsonl").read_text().splitlines()))
    expected |= {(n,s,"G") for n in SIZES for s in SEEDS}
    require(len(complete)==45 and {(x["n"],x["seed"],x["arm"]) for x in complete}==expected,
            "incomplete comparisons")
    source = Path(__file__).resolve()
    meta = dict(protocol="EFR2",order=ORDER,recordings=records,program=r.sha(program),
                geometry=r.sha(geometric),source=r.sha(source),neural=r.sha(source.parents[1]/"examples/retinal_geometry.rs"),
                original=r.sha(old/"runs.jsonl"),retina=r.sha(out/"retina.npz"),runs=r.sha(out/"runs.jsonl"),
                plan=r.sha(source.parents[1]/"regionalization/EFR2.md"),
                audit=r.sha(root/"H271/tests/audit.json"),numpy=np.__version__,igraph=r.ig.__version__)
    tmp=out/"summary.tmp"
    tmp.write_text(pack(meta)+"\n")
    tmp.replace(out/"summary.json")


if __name__=="__main__":
    os.umask(0o077)
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ("archive","previous","program","geometry","output"):
        cli.add_argument(name,type=Path)
    cli.add_argument("--workers",type=int,choices=(1,2,3),default=3)
    args=cli.parse_args()
    memory_limit(100_000_000)
    measure(args.archive,args.previous,args.program,args.geometry,args.output,args.workers)
