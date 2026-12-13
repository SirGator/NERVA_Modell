"""H242. Learn persistent sensory co-occurrences alongside H239, before connecting them."""
import argparse
import os
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

from observatory import journal
from . import folder_build as old, required_fields as ref, terminal_audit as k
from .audit import require
from .hundred import budget, process, sizes
from .hundred_audit import exact
from .hundred_controls import change, memory_limit
from .long_build import hashes
from .provisional_audit import state
from .sequence_origin import raster

START, END, PROGRAMS = old.START, old.END, old.PROGRAMS

REQUIRED = r"""
#[derive(Default,Serialize,Deserialize)]
pub struct Required {
    shared: [Vec<u64>; P+1],
    counts: [u8; P+1],
}

impl Required {
    fn observe(&mut self, port: usize, prior: &[u64]) {
        if prior.is_empty() { return; }
        let row = &mut self.shared[port];
        if self.counts[port] == 0 {
            row.extend_from_slice(prior);
        } else {
            // Both inputs are the sorted unique patterns of pooled().
            let mut j = 0;
            row.retain(|&x| {
                while j < prior.len() && prior[j] < x { j += 1; }
                prior.get(j) == Some(&x)
            });
        }
        self.counts[port] = (self.counts[port]+1).min(2);
    }

    fn missing(&self, codes: &[u64]) -> [usize; P+1] {
        std::array::from_fn(|i| {
            let mut j = 0;
            let mut absent = 0;
            for x in &self.shared[i] {
                while j < codes.len() && codes[j] < *x { j += 1; }
                absent += usize::from(codes.get(j) != Some(x));
            }
            absent
        })
    }

    pub fn step(&mut self, raw: &mut Prediction, field: &Field, x: &[bool; D],
                learn: bool, connected: bool) -> ([bool; P], Value, Value, u32, Value) {
        let codes = pooled(&field.last, WIDTH);
        let missing = self.missing(&codes);
        let (mut fired, mut pred, mut quiet, mut inhibition, optical) = raw.evaluate(
            field, x, [false; P], learn, true, 0,
            if connected { Some(0) } else { None }, Some(codes));
        let info = json!({"missing":missing,"counts":self.counts,
            "sizes":self.shared.each_ref().map(Vec::len),
            "fired":pred["fired"],"quiet":quiet["fired"][0]});
        if learn {
            // The prediction layer moved its own visual trace forward just now.
            for port in optical { self.observe(port, &raw.older); }
            if !x.iter().any(|&v| v) { self.observe(P, &raw.older); }
        } else {
            for i in 0..P {
                fired[i] &= self.counts[i] == 2 && missing[i] == 0;
            }
            let active: Vec<_> = (0..P).filter(|&i| fired[i]).collect();
            pred["fired"] = json!(active);
            pred["relay"] = json!(active);
            if self.counts[P] < 2 || missing[P] > 0 {
                quiet["fired"][0] = json!(false);
                quiet["connected"] = json!(false);
                inhibition = 0;
            }
        }
        (fired,pred,quiet,inhibition,info)
    }
}

#[cfg(test)]
mod required_tests {
    use super::*;
    #[test]
    fn intersection_updates_even_after_confirmation() -> Result<()> {
        let mut r = Required::default();
        r.observe(0,&[]);
        assert_eq!(r.counts[0],0);
        r.observe(0,&[0,2,4,7,u64::MAX]);
        r.observe(0,&[0,2,3,7,u64::MAX]);
        r.observe(P,&[1,2]);
        let mut r: Required = serde_json::from_slice(&serde_json::to_vec(&r)?)?;
        assert_eq!(r.missing(&[0,3,4,7])[0],2);
        r.observe(0,&[0,7,8]);
        assert_eq!(r.shared[0],vec![0,7]);
        assert_eq!(r.missing(&[0,1,7])[0],0);
        assert_eq!(r.counts[0],2);
        assert_eq!(r.counts[P],1);
        assert_eq!(r.missing(&[0,1,7])[P],1);
        r.observe(P,&[3,4]);
        assert!(r.shared[P].is_empty());
        Ok(())
    }
}
"""


def variant(src):
    src=change(src,"    source: reentry::Prediction,", """    source: reentry::Prediction,
    #[serde(default)]
    required: reentry::Required,""")
    src=change(src,"        let mut source = Value::Null;", """        let mut source = Value::Null;
        let mut required = Value::Null;""")
    src=change(src,"""                let (raw_fired, raw_pred, raw_quiet, stop, _) = self.h.source.evaluate(
                    local, &patterns, [false; P], LEARN_SOURCE, true, 0,
                    if CONNECT_SOURCE { Some(0) } else { None }, None);""",
               """                let (raw_fired, raw_pred, raw_quiet, stop, gate) = self.h.required.step(
                    &mut self.h.source, local, &patterns, LEARN_SOURCE, CONNECT_SOURCE);
                required = gate;""")
    return change(src,'"source":source,','"source":source,"required":required,')


def source(root):
    prior=root.parent/"H239"
    files,base=old.source(prior)
    study=k.read(prior/"study.json")
    require(all(study[key]==value for key,value in base.items()) and study["sources"]==old.sources()
            and study["setup"]==journal.fingerprint(prior/"setup/meta.json")
            and study["course"]==journal.fingerprint(prior/"course.json")
            and k.read(prior/"course.json")["trace"]==journal.fingerprint(prior/"course.jsonl")
            and study["parent"]["sha256"]==journal.fingerprint(prior/"course.nvm"),"H239 origin")
    files[old.lib.lib.FIELD]+=REQUIRED
    for p in old.build.PROGRAMS:
        files[p+".rs"]=variant(files[p+".rs"])
    return files,dict(study="H242",native=hashes(files),baseline=base["baseline"],
                      reference=journal.fingerprint(prior/"study.json"),
                      **{f:study[f] for f in ("iso","dims","library","nerva","setup")})


def compile_all(root):
    require(not root.exists(),"preserve prior work")
    files,base=source(root)
    with TemporaryDirectory(dir=root.parent) as work:
        tmp=Path(work)
        budget(tmp,k.N,base["dims"],0)
        old.build.compile_all(tmp,files)
        root.mkdir()
        for p,name in zip(old.build.PROGRAMS,PROGRAMS,strict=True):
            shutil.copy2(tmp/p,root/name)
    shutil.copyfile(root.parent/"H239/start.nvm",root/"start.nvm")
    base["artifacts"]={p:journal.fingerprint(root/p) for p in (*PROGRAMS,"start.nvm")}
    journal.store(root/"native.json",base)


def snapshot(layer):
    return dict(counts=[layer.count[i] for i in range(ref.REST+1)],
                shared=[sorted(x for _,x in layer.shared.get(i,())) for i in range(ref.REST+1)])


def check_course(root,prior,rows,outputs):
    """Verify every old observation before checking local changes and saved neuron bytes."""
    layer=ref.Required()
    previous=None
    for row,v in zip(rows,outputs,strict=True):
        require(exact(row["net"],{k:x for k,x in v.items() if k!="required"}),"H239 dynamics")
        codes=set(old.anticipate.features(raster(prior/"train",row),"pooled"))
        source=v["source"]
        counts,sizes,missing=[],[],[]
        for i in range(ref.REST+1):
            required=layer.shared.get(i,set())
            counts.append(layer.count[i])
            sizes.append(len(required))
            missing.append(len(required-codes))
        require(v["required"]==dict(fired=source["prediction"]["fired"],quiet=source["quiet"]["fired"][0],
                counts=counts,sizes=sizes,missing=missing),"wrong pre-learning signal")
        if previous is not None:
            outputs_now=list(source["prediction"]["optical"])
            if not v["local"]["active"]:
                outputs_now.append(ref.REST)
            layer.observe(previous,outputs_now)
        previous=codes
    saved=old.a.header(root/"course.nvm")
    required=saved.pop("required")
    require(required==snapshot(layer) and saved==old.a.header(prior/"course.nvm"),"stored traces")
    with (root/"course.nvm").open("rb") as a,(prior/"course.nvm").open("rb") as b:
        for stream in (a,b):
            stream.seek(8)
            stream.seek(12+int.from_bytes(stream.read(4),"little"))
        require(a.read(44*k.N)==b.read(44*k.N) and len(a.read())==len(b.read())==8,"core state")
    return [len(row) for row in required["shared"]]


def teach(root,study):
    prior=root.parent/"H239"
    rows=k.h.lines(prior/"course.jsonl")
    start,dest=root/"start.nvm",root/"course.nvm"
    require(journal.fingerprint(start)==study["baseline"]["sha256"] and not dest.exists()
            and len(rows)==48 and [r["i"] for r in rows]==list(range(48)),"course input")
    peak=0
    with TemporaryDirectory(dir=root) as work:
        tmp=Path(work)
        frame=tmp/"sensor.ppm"
        def replay(source,target,begin,end):
            nonlocal peak
            guard=budget(root,k.N,study["dims"],peak)
            with process(root/"teach",k.N,source,target,expected_tick=START+32*begin) as (info,query):
                out=[]
                for r in rows[begin:end]:
                    journal.restore_frame(prior/"train",r["sensor"],frame)
                    out.append(query(frame,[]))
            require(info["peak"]<guard["reserve"],"course memory")
            peak=max(peak,info["peak"])
            return out
        direct=replay(start,dest,0,48)
        middle,joined=tmp/"half",tmp/"joined"
        resumed=replay(start,middle,0,24)+replay(middle,joined,24,48)
        require(all(exact(x,y) for x,y in zip(direct,resumed,strict=True))
                and journal.fingerprint(dest)==journal.fingerprint(joined),"course restart")
    shared=check_course(root,prior,rows,direct)
    with (root/"course.jsonl").open("x") as f:
        for r,v in zip(rows,direct,strict=True):
            print(journal.compact(dict(r,net=v)),file=f)
    endpoint=state(root,"course.nvm",journal.fingerprint(dest),END,[])
    result=dict(k.read(prior/"course.json"),protocol="H242",peak=peak,shared=shared,
                reference=journal.fingerprint(prior/"course.json"),
                trace=journal.fingerprint(root/"course.jsonl"),endpoint=endpoint)
    journal.store(root/"course.json",result)
    print("verified lesson",result,flush=True)
    return endpoint


def sources():
    files=("H242.md","required_build.py","required_study.py","required_fields.py")
    return {f:journal.fingerprint(Path(__file__).with_name(f)) for f in files}


def verify(root):
    study=k.read(root/"study.json")
    saved=k.read(root/"course.json")
    _,expected=source(root)
    require(all(study[key]==value for key,value in expected.items()) and
            study["artifacts"]=={p:journal.fingerprint(root/p) for p in (*PROGRAMS,"start.nvm","course.nvm")}
            and all(sizes(root/p)==study["dims"] for p in PROGRAMS) and study["sources"]==sources()
            and study["course"]==journal.fingerprint(root/"course.json")
            and saved["trace"]==journal.fingerprint(root/"course.jsonl")
            and saved["endpoint"]==study["parent"] and study["artifacts"]["course.nvm"]==saved["endpoint"]["sha256"]
            and study["artifacts"]["start.nvm"]==saved["start"]["sha256"],"H242 provenance")
    return study


def run(root):
    memory_limit(100_000_000)
    if not (root/"native.json").exists():
        compile_all(root)
    study=k.read(root/"native.json")
    _,expected=source(root)
    require(all(study[key]==value for key,value in expected.items()) and
            study["artifacts"]=={p:journal.fingerprint(root/p) for p in (*PROGRAMS,"start.nvm")},"native")
    study["sources"]=sources()
    study["parent"]=teach(root,study)
    study["course"]=journal.fingerprint(root/"course.json")
    study["artifacts"]["course.nvm"]=journal.fingerprint(root/"course.nvm")
    journal.store(root/"study.json",study)
    print("verified",journal.fingerprint(root/"study.json"))


if __name__=="__main__":
    os.umask(0o077)
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    run(cli.parse_args().archive.resolve())
