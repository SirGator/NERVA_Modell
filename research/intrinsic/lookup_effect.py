"""H244. Cross recorded first-question rasters and native histories, then stop after one choice."""
import argparse
import os
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

from observatory import journal
from .audit import require
from . import required_build as build, required_study as paired, lookup_study as single
from . import terminal_audit as k
from .hundred import budget, process, sizes
from .hundred_controls import change, memory_limit
from .hundred_audit import exact
from .long_build import hashes
from .sequence_origin import archive

MODES={"strict":(0,False),"wider":(8,False),"release":(0,True),"both":(8,True)}


def variants(root):
    original=root.parent/"H242"
    files,expected=build.source(original)
    study=k.read(original/"study.json")
    require(all(study[key]==value for key,value in expected.items()) and
            study["artifacts"]["joined"]==journal.fingerprint(original/"joined") and
            study["parent"]["sha256"]==journal.fingerprint(original/"course.nvm"),"H242 sources")
    module=build.old.lib.lib.FIELD
    code=files[module]
    code=change(code,"learn: bool, connected: bool) -> ([bool; P], Value, Value, u32, Value)",
                "learn: bool, connected: bool, allowance: usize) -> ([bool; P], Value, Value, u32, Value)")
    code=change(code,"field, x, [false; P], learn, true, 0,","field, x, [false; P], learn, true, allowance,")
    code=change(code,"self.counts[i] == 2 && missing[i] == 0","self.counts[i] == 2 && missing[i] <= allowance")
    files[module]=code
    source=files["successor.rs"]
    for p,label in zip(build.old.build.PROGRAMS,tuple(MODES)[1:],strict=True):
        tolerance,release=MODES[label]
        prog=change(source,"LEARN_SOURCE, CONNECT_SOURCE);",f"LEARN_SOURCE, CONNECT_SOURCE, {tolerance});")
        if release:
            prog=change(prog,"8, Some(0), Some(projection));","8, None, Some(projection));")
        files[p+".rs"]=prog
    return files,study


def compile_all(root):
    require(not root.exists(),"existing output")
    files,study=variants(root)
    with TemporaryDirectory(dir=root.parent) as work:
        tmp=Path(work)
        budget(tmp,k.N,study["dims"],0)
        build.old.build.compile_all(tmp,files)
        root.mkdir()
        for p,name in zip(build.old.build.PROGRAMS,tuple(MODES)[1:],strict=True):
            shutil.copy2(tmp/p,root/name)
    shutil.copy2(root.parent/"H242/joined",root/"strict")
    journal.store(root/"native.json",dict(native=hashes(files),programs={m:journal.fingerprint(root/m) for m in MODES}))


def threshold(net):
    """Minimum common tolerance for each response. Unobserved channels stay ineligible."""
    pred=net["source"]["prediction"]
    counts=net["required"]["counts"]
    missing=net["required"]["missing"]
    return {k.PORTS[i]:max(pred["familiar"]-x,missing[i])
            for i,x in enumerate(pred["excite"]) if x>0 and counts[i]==2}


def signal(net,mode):
    allowance,release=MODES[mode]
    limits=threshold(net)
    src=net["source"]
    p=src["prediction"]
    known=p["familiar"]
    before=[i for i,n in enumerate(p["excite"]) if n>0 and known-n<=allowance]
    after=[k.PORTS.index(key) for key,t in limits.items() if t<=allowance]
    require(net["required"]["fired"]==before and p["fired"]==p["relay"]==after
            and src["connected"],"excitation intervention")
    quiet=net["quiet"]
    seq=net["successor"]
    prior=quiet["fired"][0]
    stop=(prior and not release) or seq["quiet"] or seq["held"] or src["quiet"]["connected"]
    require(quiet["connected"]==stop and all(b["inhibition"]==int(stop) for b in net["bins"]),
            "inhibition intervention")
    return dict(limits=limits,fired=[k.PORTS[i] for i in after],old_quiet=prior,
                stop=stop,spikes=net["motor"],keys=net["keys"])


def measure(root):
    native=k.read(root/"native.json")
    files,study=variants(root)
    require(native["native"]==hashes(files) and all(
        native["programs"][m]==journal.fingerprint(root/m) and sizes(root/m)==study["dims"]
        for m in MODES) and native["programs"]["strict"]==study["artifacts"]["joined"],"observer provenance")
    before,one=(root.parent/n for n in ("H242","H243"))
    _,a,rows=archive(before,"tests")
    _,b,tests=archive(one,"tests")
    start=before/"course.nvm"
    require(a["windows"]==len(rows)==272 and b["windows"]==len(tests)==144 and
            journal.fingerprint(start)==journal.fingerprint(one/"course.nvm")
            and journal.fingerprint(one/"joined")==native["programs"]["strict"],"historical arms")
    cases=[]
    peak=0
    with TemporaryDirectory(dir=root) as work:
        tmp=Path(work)
        frame=tmp/"sensor.ppm"

        def run(mode,checkpoint,tick,steps,dest=None):
            nonlocal peak
            guard=budget(root,k.N,study["dims"],peak)
            with process(root/mode,k.N,checkpoint,dest,expected_tick=tick) as (info,query):
                out=[]
                for folder,r,feedback in steps:
                    journal.restore_frame(folder/"tests",r["sensor"],frame)
                    out.append(query(frame,feedback))
            require(info["peak"]<guard["reserve"],"working set")
            peak=max(peak,info["peak"])
            return out

        def compare(history,checkpoint,tick,frames,condition,letter,original):
            variants={}
            for mode in MODES:
                nets=run(mode,checkpoint,tick,frames)
                if mode=="strict" and original:
                    require(all(exact(v,r["net"]) for v,(_,r,_) in zip(nets,frames,strict=True)),
                            "actual arm failed replay")
                variants[mode]=[signal(v,mode) for v in nets]
            require(all(v[0]["limits"]==variants["strict"][0]["limits"] and
                        v[-1]["limits"]==variants["strict"][-1]["limits"] for v in variants.values()),
                    "sensory recognition changed across interventions")
            cases.append(dict(history=history,condition=condition,initial=letter,
                              frames=[r["sensor"] for _,r,_ in frames],actual=original,variants=variants))
            print(history,condition,letter,[v[-1]["keys"] for v in variants.values()],flush=True)

        for j,name in enumerate(single.NAMES):
            letter=name[0].lower()
            index=paired.NAMES.index(name[0]+"blue")
            i=(index+8)*17
            prefix=rows[i:i+9]
            blue=rows[i+9]
            require(blue["task"]==34 and not blue["executed"] and
                    [x["sent"] for x in prefix if x["sent"]]==[["l"],["s"],["ret"]],"own origin")
            state=tmp/f"prefix-{j}.nvm"
            restored=run("strict",start,single.START,[(before,r,r["executed"]) for r in prefix],state)
            require(all(exact(x,r["net"]) for x,r in zip(restored,prefix,strict=True)),"prefix replay")
            fern=tests[9*j]
            compare("own",state,single.START+9*32,[(before,blue,[])],"blue",letter,True)
            compare("own",state,single.START+9*32,[(one,fern,[])],"visible",letter,False)
            compare("fresh",start,single.START,[(before,blue,[])]*2,"blue",letter,False)
            for part,condition in enumerate(single.CONDITIONS):
                first=9*(4*part+j)
                pair=tests[first:first+2]
                require([r["slot"] for r in pair]==[0,1] and not any(r["executed"] for r in pair)
                        and not pair[0]["sent"],"preview must be motor-disconnected")
                compare("fresh",start,single.START,[(one,r,[]) for r in pair],condition,letter,True)
    return dict(protocol="H244",cases=cases,peak=peak,programs=native["programs"],
                source=journal.fingerprint(Path(__file__)),plan=journal.fingerprint(Path(__file__).with_name("H244.md")),
                references={p.name:journal.fingerprint(p/"tests/audit.json") for p in (before,one)})


if __name__=="__main__":
    os.umask(0o077)
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    target=cli.parse_args().archive.resolve()
    memory_limit(100_000_000)
    if not target.exists():
        compile_all(target)
    result=measure(target)
    with (target/"results.json").open("x") as f:
        print(journal.compact(result),file=f)
    print("verified",len(result["cases"]),journal.fingerprint(target/"results.json"))
