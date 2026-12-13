"""H267. Persist local receptive-field limits learned only from H249 retinal input."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

from observatory import journal
from .audit import require
from . import edge_context_build as old, terminal_audit as k, unique_margins as reference
from .anticipation_study import header
from .hundred import budget, process, sizes
from .hundred_controls import change, memory_limit
from .provisional_audit import state
from .sequence_origin import archive, raster

SHA=journal.fingerprint
ARMS={"joined":"successor","uniform":"disconnected","calibrate":"teach"}
START=33840
RULE=r"""
fn window(sites: &[usize], len: usize, margin: [usize;2]) -> Vec<usize> {
    let mut expanded = Vec::new();
    for &i in sites {
        let start = i - i%WIDTH;
        let left = i.saturating_sub(margin[0]).max(start);
        let end = (i+margin[1]+1).min(start+WIDTH).min(len);
        expanded.extend(left..end);
    }
    expanded.sort_unstable();
    expanded.dedup();
    expanded
}

fn width([l,r,n]: [u32;3], adaptive: bool) -> [usize;2] {
    if n == 0 || !adaptive { return [2,2]; }
    assert!((2..=16).contains(&l) && (2..=16).contains(&r));
    [2+l.saturating_sub(r) as usize, 2+r.saturating_sub(l) as usize]
}

fn reach(sites: &[usize], expected: &[u64], image: &[u64],
         len: usize, d: isize, sign: isize, limit: u32) -> u32 {
    for k in 3..=limit {
        for &i in sites {
            let x = (i%WIDTH) as isize + sign*k as isize;
            if !(0..WIDTH as isize).contains(&x) { continue; }
            let j = i-i%WIDTH+x as usize;
            if j >= len { continue; }
            if !(0..WIDTH as isize).contains(&(x+d)) { return k-1; }
            let target = (j as isize+d) as usize;
            if target>=len || bit(expected,j)!=bit(image,target) { return k-1; }
        }
    }
    limit
}

impl Binding {
    fn widths(&self, n: usize) -> Vec<[usize;2]> {
        if self.margins.is_empty() { return vec![[2,2]; n]; }
        assert_eq!(self.margins.len(),n);
        self.margins.iter().map(|&m| width(m,crate::APPLY_MARGINS)).collect()
    }

    pub fn calibrate(&mut self, gray: &[u8]) -> Value {
        let groups = positions(&self.varying);
        if self.margins.is_empty() { self.margins.resize(groups.len(),[16,16,0]); }
        assert_eq!(groups.len(),self.margins.len());
        let image = Self::pattern(gray);
        let mut expected = self.base.clone();
        let mut locations = Vec::new();
        for (g,sites) in groups.iter().enumerate() {
            let base = support(sites,gray.len(),2);
            let mut found = None;
            let mut ambiguous = false;
            let [mut left,mut right,n] = self.margins[g];
            // Stage the update until all local matches have agreed on the location.
            for unit in &self.units {
                expected.copy_from_slice(&self.base);
                for &j in &unit.different {
                    expected[j as usize/64] ^= 1u64 << (j%64);
                }
                for d in offsets(&base,&expected,&image,gray.len()) {
                    if found.is_some_and(|prior| prior!=d) { ambiguous=true; break; }
                    found=Some(d);
                    left=reach(sites,&expected,&image,gray.len(),d,-1,left);
                    right=reach(sites,&expected,&image,gray.len(),d,1,right);
                }
                if ambiguous { break; }
            }
            if ambiguous { found=None; }
            if found.is_some() {
                self.margins[g]=[left,right,n.saturating_add(1)];
            }
            locations.push(found);
        }
        json!({"limits":self.margins,"locations":locations})
    }
}

#[cfg(test)]
mod margin_tests {
    use super::*;
    #[test]
    fn bounded_and_symmetric() {
        for l in 2..=16 {
            for r in 2..=16 {
                let [a,b]=width([l,r,1],true);
                assert!(a<=l as usize && b<=r as usize && a.min(b)==2);
                assert_eq!(width([r,l,1],true),[b,a]);
                assert_eq!(width([l,r,0],true),[2,2]);
                assert_eq!(width([l,r,5],false),[2,2]);
            }
        }
    }
    #[test]
    fn asymmetric_edges_and_reach() {
        assert_eq!(window(&[WIDTH],2*WIDTH,[7,2]),vec![WIDTH,WIDTH+1,WIDTH+2]);
        assert_eq!(window(&[WIDTH-1],2*WIDTH,[2,7]),vec![WIDTH-3,WIDTH-2,WIDTH-1]);
        assert_eq!(reach(&[5],&[0],&[1<<1],20,0,-1,16),3);
        assert_eq!(reach(&[5],&[0],&[0],20,1,1,16),13);
    }
    #[test]
    fn ambiguous_observation_does_not_commit_a_partial_update() {
        let mut b=Binding::default();
        b.varying=vec![1<<5];
        b.base=vec![1<<5];
        b.units.push(Unit{different:vec![],weights:[0;P+1]});
        let mut gray=[72;24];
        gray[5]=71;
        gray[15]=71;
        b.calibrate(&gray);
        assert_eq!(b.margins,vec![[16,16,0]]);
        gray[15]=72;
        b.calibrate(&gray);
        assert_eq!(b.margins,vec![[16,16,1]]);
        b.units.push(Unit{different:vec![],weights:[1;P+1]});
        b.calibrate(&gray);
        assert_eq!(b.margins,vec![[16,16,2]]);
    }
}
"""


def source(root):
    parent=root.parent/"H260"
    files,meta=old.source(parent)
    record=k.read(parent/"study.json")
    require(record==dict(meta,artifacts={p:SHA(parent/p) for p in (*old.ARMS,"course.nvm")})
            and record["artifacts"]["course.nvm"]==meta["parent"]["sha256"],"invalid H260")
    field=old.base.FIELD
    code=change(files[field],"    units: Vec<Unit>,","""    units: Vec<Unit>,
    #[serde(default)]
    margins: Vec<[u32;3]>,""")
    code=change(code,"""        let expanded: Vec<_> = groups.iter().map(|g|
            support(g,gray.len(),crate::HORIZONTAL_CONTEXT)).collect();""","""        let margins=self.widths(groups.len());
        let expanded: Vec<_> = groups.iter().zip(&margins).map(|(g,&w)|
            window(g,gray.len(),w)).collect();""")
    files[field]=change(code,'"context":crate::HORIZONTAL_CONTEXT,',
                        '"context":crate::HORIZONTAL_CONTEXT,"margins":margins,')+RULE
    src=files["successor.rs"]
    for name,p in ARMS.items():
        program=src
        if name=="calibrate":
            # This executable has no project(), network tick, or motor phase in step.
            start=src.index("        let n = self.h.n;",src.index("    fn step(&mut self, input: Input)"))
            end=src.index("\n    }\n}\n\nfn main()",start)
            program=src[:start]+"""        if !input.feedback.is_empty() { return Err("calibration is visual only".into()); }
        let frame=Frame::read_ppm(&input.frame)?;
        if (frame.width(),frame.height())!=(1280,800) { return Err("wrong screen size".into()); }
        let mut sensor = reentry::Field::new()?;
        sensor.sample(&frame)?;
        Ok(self.h.binding.calibrate(sensor.binding_image()))"""+src[end:]
        files[p+".rs"]=program+f"\nconst APPLY_MARGINS: bool = {str(name=='joined').lower()};\n"
    pins={p:SHA(Path(__file__).with_name(p)) for p in ("margin_build.py","H267.md")}
    return files,dict(meta,study="H267",reference=SHA(parent/"study.json"),native=old.base.hashes(files),
                      sources=dict(meta["sources"],**pins),initial=meta["parent"],
                      exposure=SHA(root.parent/"H249/tests/audit.json"))


def compile_all(root):
    require(not any((root/f).exists() for f in (*ARMS,"native.json")),"existing observer")
    files,meta=source(root)
    with TemporaryDirectory(dir=root.parent) as temp:
        tmp=Path(temp)
        budget(root,k.N,meta["dims"],0)
        old.base.BOOT.compile_all(tmp,files)
        subprocess.run(["cargo","test","--offline","--release","--locked","-j2",
                        "--example",ARMS["uniform"]],cwd=tmp,check=True)
        for arm,target in ARMS.items():
            shutil.copy2(tmp/target,root/arm)
            require(sizes(root/arm)==meta["dims"],"changed kernel")
    journal.store(root/"native.json",dict(meta,programs={arm:SHA(root/arm) for arm in ARMS}))


def compare(before,after):
    a,b=header(before),header(after)
    limits=b["binding"].pop("margins")
    require(a==b,"non-calibration state changed")
    with before.open("rb") as x,after.open("rb") as y:
        for stream in (x,y):
            stream.seek(8)
            stream.seek(int.from_bytes(stream.read(4),"little"),1)
        require(x.read(44*k.N)==y.read(44*k.N) and x.tell()==before.stat().st_size-8 and
                y.tell()==after.stat().st_size-8,"changed core")
    return limits


def expected(fields,frame,limits):
    evidence=reference.evidence(fields,frame)["group"]
    locations=[]
    for i,entries in enumerate(evidence):
        bound=reference.select(entries,"unique")
        if bound is None:
            locations.append(None)
            continue
        d,={d for _,d in entries}
        locations.append(d)
        l,r,n=limits[i]
        limits[i]=[min(l,bound[0]),min(r,bound[1]),n+1]
    return dict(limits=[row.copy() for row in limits],locations=locations)


def receipts(root,meta):
    table=k.read(root/"calibration.json")
    limits=compare(root.parent/"H248/course.nvm",root/"course.nvm")
    require(table["before"]==meta["initial"]["sha256"] and table["after"]==SHA(root/"course.nvm")
            and table["limits"]==limits and table["exposure"]==meta["exposure"]
            and table["trace"]==SHA(root/"calibration.jsonl") and table["inputs"]==136,"calibration provenance")
    parent=state(root,"course.nvm",table["after"],START,[])
    require(parent==dict(meta["initial"],sha256=parent["sha256"]),"changed kernel state")
    return dict(meta,parent=parent,limits=limits,calibration=SHA(root/"calibration.json"),
                artifacts={p:SHA(root/p) for p in (*ARMS,"course.nvm")})


def verify(root):
    _,meta=source(root)
    study=k.read(root/"study.json")
    require(study==receipts(root,meta) and k.read(root/"native.json")==
            dict(meta,programs={arm:SHA(root/arm) for arm in ARMS}),"changed observation history")
    return study


def calibrate(root):
    require(not any((root/p).exists() for p in ("course.nvm","study.json","calibration.jsonl",
                                               "calibration.json")),"existing calibration")
    _,meta=source(root)
    require(k.read(root/"native.json")==dict(meta,programs={arm:SHA(root/arm) for arm in ARMS}),"build")
    initial=root.parent/"H248/course.nvm"
    lesson,model=reference.m.factors.lesson(initial.parent)
    require(lesson["course"]==SHA(initial)==meta["initial"]["sha256"],"wrong lesson")
    fields=reference.m.Fields(model)
    lab=root.parent/"H249"
    _,audit,rows=archive(lab,"tests")
    inputs=[r for r in rows if r["arm"]=="joined"]
    require(len(inputs)==136 and audit["replayed"],"incomplete visual stream")
    limits=[[16,16,0] for _ in fields.groups]
    observed=[]
    memory=[]
    cache={}
    with TemporaryDirectory(dir=root.parent) as temp:
        tmp=Path(temp)
        path=tmp/"eye.ppm"
        def replay(before,after,start,end,record):
            guard=budget(root,k.N,meta["dims"],max((r["peak"] for r in memory),default=0))
            with process(root/"calibrate",k.N,before,after,expected_tick=START) as (info,query):
                for i in range(start,end):
                    r=inputs[i]
                    key=r["sensor"]
                    journal.restore_frame(lab/"tests",key,path)
                    response=query(path,[])
                    if record:
                        if key not in cache:
                            cache[key]=raster(lab/"tests",r)<=71
                        require(response==expected(fields,cache[key],limits),"calibration at "+str(i))
                        observed.append(dict(i=i,sensor=key,response=response))
                    else:
                        require(response==observed[i]["response"],"restart at "+str(i))
            require(info["peak"]<guard["reserve"] and compare(initial,after)==observed[end-1]["response"]["limits"],
                    "restart state")
            memory.append(info)
        replay(initial,tmp/"full.nvm",0,136,True)
        replay(initial,tmp/"part.nvm",0,54,False)
        replay(tmp/"part.nvm",tmp/"continued.nvm",54,136,False)
        digest=SHA(tmp/"full.nvm")
        require(SHA(tmp/"continued.nvm")==digest,"checkpoint restart")
        with (root/"calibration.jsonl").open("x") as log:
            for r in observed:
                print(journal.compact(r),file=log)
        shutil.copyfile(tmp/"continued.nvm",root/"course.nvm")
        journal.store(root/"calibration.json",dict(before=SHA(initial),after=digest,limits=limits,
                      exposure=meta["exposure"],trace=SHA(root/"calibration.jsonl"),inputs=len(inputs),
                      memory=memory,split=54,partial=SHA(tmp/"part.nvm")))
    journal.store(root/"study.json",receipts(root,meta))
    print("verified",limits,digest,flush=True)


if __name__=="__main__":
    os.umask(0o077)
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("phase",choices=("build","calibrate"))
    args=cli.parse_args()
    memory_limit(100_000_000)
    (compile_all if args.phase=="build" else calibrate)(args.archive.resolve())
