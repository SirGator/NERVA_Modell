"""H231. Learn temporal connections between optical responses during a passive native replay."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

from observatory import journal
from . import field_library, field_build, quiet_study, terminal_audit as k
from .audit import require
from .hundred import budget, process, sizes
from .hundred_audit import exact
from .hundred_controls import ROOT, change, memory_limit
from .long_build import hashes
from .provisional_audit import state

PROGRAMS = ("teach","successor","disconnected")
START,END = quiet_study.START,quiet_study.END

TEMPORAL = r"""
#[derive(Serialize, Deserialize, Default)]
pub struct Successor {
    previous: [bool; P],
    weights: [[u8; P+1]; P],
    sustained: bool,
}

impl Successor {
    pub fn step(&mut self, optical: &[usize], change: bool, copy: bool, learn: bool)
            -> ([bool; P], bool, Value) {
        let mut current = [false; P+1];
        for &i in optical { current[i] = true; }
        current[P] = !change;
        let mut response = [false; P+1];
        let mut changes = 0usize;
        for (i, row) in self.weights.iter_mut().enumerate() {
            if learn {
                if self.previous[i] {
                    for (n, &event) in row.iter_mut().zip(&current) {
                        if event && *n < 2 {
                            *n += 1;
                            changes += 1;
                        }
                    }
                }
            } else if current[i] {
                for (active, &n) in response.iter_mut().zip(row.iter()) {
                    *active |= n == 2;
                }
            }
        }
        if learn { self.previous.copy_from_slice(&current[..P]); }
        let held = !learn && self.sustained && !change && !copy;
        let quiet = response[P];
        self.sustained = quiet || held;
        let fired: Vec<_> = (0..P).filter(|&j| response[j]).collect();
        let confirmed = self.weights.iter().flatten().filter(|&&w| w == 2).count();
        let info = json!({"fired":fired,"quiet":quiet,"held":held,
            "changes":changes,"confirmed":confirmed});
        (std::array::from_fn(|i| response[i]), self.sustained, info)
    }
}

#[cfg(test)]
mod successor_tests {
    use super::*;
    #[test]
    fn one_pair_is_provisional_and_unknown_change_is_not_quiet() -> Result<()> {
        let mut unit = Successor::default();
        for n in 1..=4 {
            unit.step(&[6], true, false, true);
            unit.step(&[4], true, false, true);
            unit.step(&[], true, false, true);
            let mut probe: Successor = serde_json::from_slice(&serde_json::to_vec(&unit)?)?;
            let (f, q, _) = probe.step(&[6],true,true,false);
            assert_eq!(f[4], n>=2);
            assert!(!q && !probe.step(&[4],true,true,false).1);
            assert_eq!(probe.weights,unit.weights);
            assert_eq!(unit.weights[6][4],n.min(2));
        }
        Ok(())
    }

    #[test]
    fn competing_successors_and_sustained_quiet() {
        let mut unit = Successor::default();
        for _ in 0..2 {
            unit.step(&[9],true,false,true);
            unit.step(&[5,3],true,false,true);
            unit.step(&[],false,false,true);
        }
        let (f,q,_) = unit.step(&[9],true,false,false);
        assert!(f[3] && f[5] && !q);
        assert!(unit.step(&[3],true,true,false).1);
        assert!(unit.step(&[],false,false,false).1);
        assert!(!unit.step(&[],true,false,false).1);
        assert!(!unit.step(&[],false,false,false).1);
        assert!(unit.step(&[5],true,true,false).1);
        assert!(!unit.step(&[],false,true,false).1);
    }
}
"""


def variant(src,program):
    require(program in PROGRAMS,"observer program")
    teach = program=="teach"
    src = change(src,"    traces: reentry::Traces,", """    traces: reentry::Traces,
    #[serde(default)]
    successor: reentry::Successor,""")
    src = change(src,"        let mut trace = Value::Null;", """        let mut trace = Value::Null;
        let mut successor = Value::Null;""")
    if teach:
        site = "        let frame = Frame::read_ppm(&input.frame)?;"
        src = change(src,site,'        if !input.feedback.is_empty() { return Err("teaching copy".into()); }\n'+site)
        src = change(src,"fired, false, true, 8, Some(0),", "fired, true, false, 0, None,")
    src = change(src,"(fired,prediction,quiet,inhibition) = self.h.prediction.evaluate(",
                 """let optical;
                (fired,prediction,quiet,inhibition,optical) = self.h.prediction.evaluate(""")
    site = "                self.h.traces.quiet = inhibition != 0;"
    src = change(src,site,"""                let (next, pause, report) = self.h.successor.step(
                    &optical, patterns.iter().any(|&v| v), copied.iter().any(|&v| v), LEARN_NEXT);
                successor = report;
                if CONNECT_NEXT {
                    for i in 0..P { fired[i] |= next[i]; }
                    inhibition |= u32::from(pause);
                    prediction["relay"] = json!((0..P).filter(|&i| fired[i]).collect::<Vec<_>>());
                    quiet["connected"] = json!(inhibition != 0);
                }
""" + site)
    src = change(src,'"trace":trace,','"trace":trace,"successor":successor,')
    return src+f"""
const LEARN_NEXT: bool = {str(teach).lower()};
const CONNECT_NEXT: bool = {str(program=="successor").lower()};
"""


def source(root):
    before = root.parent/"H227"
    files,baseline = field_build.source(before)
    require(all(k.read(before/"study.json")[key]==v for key,v in baseline.items()),"H227 source")
    files = field_library.substitute(files)
    field = files[field_library.FIELD]
    field = change(field,"([bool; P], Value, Value, u32) {","([bool; P], Value, Value, u32, Vec<usize>) {")
    field = change(field,"quiet, u32::from(inhibit))","quiet, u32::from(inhibit), optical)")
    field = change(field,"let (_,_,q,inhibit) = p.evaluate","let (_,_,q,inhibit,_) = p.evaluate")
    files[field_library.FIELD] = field+TEMPORAL
    old = files.pop("field.rs")
    files.update({p+".rs":variant(old,p) for p in PROGRAMS})
    return files,dict(study="H231",native=hashes(files),library=field_library.library_hashes(),
                      reference=journal.fingerprint(before/"study.json"),
                      **{key:baseline[key] for key in ("iso","dims","training","setup")},
                      baseline=baseline["parent"],sources={f:journal.fingerprint(Path(__file__).with_name(f))
                       for f in ("successor_build.py","H231.md","field_library.py","field_build.py")})


def compile_all(tmp,files):
    dest = tmp/"examples"
    (dest/"hundred").mkdir(parents=True)
    for name,text in files.items():
        (dest/name).write_text(text)
    shutil.copyfile(ROOT/"Cargo.lock",tmp/"Cargo.lock")
    manifest = (ROOT/"Cargo.toml").read_text()
    for path in ("../../NERVA","../Modell","../nerva-qemu"):
        manifest = change(manifest,json.dumps(path),json.dumps(str((ROOT/path).resolve()),ensure_ascii=False))
    (tmp/"Cargo.toml").write_text(manifest)
    target = Path(os.environ.get("CARGO_TARGET_DIR",tmp/"target")).resolve()
    for task,programs in (("test",("successor",)),("build",PROGRAMS)):
        cmd = ["cargo",task,"--offline","--release","--locked","-j2"]
        for p in programs:
            cmd.extend(["--example",p])
        subprocess.run(cmd,env={**os.environ,"CARGO_TARGET_DIR":str(target)},cwd=tmp,check=True)
    for p in PROGRAMS:
        shutil.copy2(target/"release/examples"/p,tmp/p)


def lesson(records):
    """Independent co-occurrence count on native optical responses."""
    p = len(k.PORTS)
    weights = [[0]*(p+1) for _ in range(p)]
    previous = []
    for r in records:
        current = r["prediction"]["optical"]
        changes = 0
        for i in previous:
            for j in current+([] if r["local"]["active"] else [p]):
                if weights[i][j]<2:
                    weights[i][j]+=1
                    changes+=1
        require(r["successor"]==dict(fired=[],quiet=False,held=False,changes=changes,
                confirmed=sum(v==2 for row in weights for v in row)),"course contacts")
        previous = current
    return dict(weights=weights,previous=[i in previous for i in range(p)],sustained=False)


def course(root,study):
    prior = root.parent/"H220"
    ref = quiet_study.course(prior)
    origin,rows = quiet_study.old.teaching(prior)
    dest = root/"course.nvm"
    require(ref["endpoint"]==study["baseline"] and ref["start"]["sha256"]==
            journal.fingerprint(root/"start.nvm") and not dest.exists(),"course origin")
    baseline = k.h.lines(prior/"course.jsonl")
    peak = 0
    with TemporaryDirectory(dir=root) as work:
        frame = Path(work)/"input.ppm"
        def replay(old,new,start,end):
            nonlocal peak
            guard = budget(root,k.N,study["dims"],peak)
            with process(root/"teach",k.N,old,new,expected_tick=START+32*start) as (info,query):
                out = []
                for r in rows[start:end]:
                    journal.restore_frame(origin,r["sensor"],frame)
                    out.append(query(frame,[]))
            require(info["peak"]<guard["reserve"],"course memory")
            peak=max(peak,info["peak"])
            return out
        start = root/"start.nvm"
        direct = replay(start,dest,0,48)
        middle,joined = Path(work)/"half",Path(work)/"joined"
        resumed = replay(start,middle,0,22)+replay(middle,joined,22,48)
        require(all(exact(a,b) for a,b in zip(direct,resumed,strict=True))
                and journal.fingerprint(dest)==journal.fingerprint(joined),"course restart")
    header = quiet_study.old.header(dest)
    learned = lesson(direct)
    require(header.pop("successor")==learned and header.pop("traces")==dict(quiet=False,marks={})
            and header==quiet_study.old.header(prior/"course.nvm"),"stored contacts or old state")
    with dest.open("rb") as left,(prior/"course.nvm").open("rb") as right:
        for stream in (left,right):
            stream.seek(8)
            stream.seek(12+int.from_bytes(stream.read(4),"little"))
        # The trailing checksum also covers the extended header. Compare the
        # cell bytes themselves. File integrity is checked on native loading.
        require(left.read(44*k.N)==right.read(44*k.N) and len(left.read())==len(right.read())==8,
                "different core or trailer size")
    with (root/"course.jsonl").open("x") as f:
        for r,v,old in zip(rows,direct,baseline,strict=True):
            require(r["sensor"]==old["sensor"] and exact({key:value for key,value in v.items()
                    if key not in ("trace","successor")},old["net"]),"H220 dynamics changed")
            print(journal.compact(dict(i=r["i"],sensor=r["sensor"],net=v)),file=f)
    endpoint = state(root,"course.nvm",journal.fingerprint(dest),END,[])
    result = dict(protocol="H231",peak=peak,reference=journal.fingerprint(prior/"course.json"),
                  trace=journal.fingerprint(root/"course.jsonl"),endpoint=endpoint,start=ref["start"],
                  confirmed=direct[-1]["successor"]["confirmed"],changes=sum(r["successor"]["changes"] for r in direct))
    journal.store(root/"course.json",result)
    print("verified lesson",result,flush=True)
    return endpoint


def verify(root):
    _,expected = source(root)
    study = k.read(root/"study.json")
    saved = k.read(root/"course.json")
    require(all(study[key]==value for key,value in expected.items()) and
            study["artifacts"]=={p:journal.fingerprint(root/p) for p in (*PROGRAMS,"start.nvm","course.nvm")}
            and all(sizes(root/p)==study["dims"] for p in PROGRAMS)
            and study["course"]==journal.fingerprint(root/"course.json")
            and saved["trace"]==journal.fingerprint(root/"course.jsonl")
            and saved["reference"]==journal.fingerprint(root.parent/"H220/course.json")
            and saved["endpoint"]==study["parent"] and study["artifacts"]["course.nvm"]==saved["endpoint"]["sha256"]
            and study["artifacts"]["start.nvm"]==saved["start"]["sha256"],"H231 provenance")
    return study


def build(root):
    memory_limit(100_000_000)
    require(not root.exists(),"preserve experiment")
    files,study = source(root)
    with TemporaryDirectory(dir=root.parent) as work:
        tmp = Path(work)
        compile_all(tmp,files)
        root.mkdir()
        for p in PROGRAMS:
            shutil.copy2(tmp/p,root/p)
    shutil.copyfile(root.parent/"H220/start.nvm",root/"start.nvm")
    study["parent"] = course(root,study)
    study["course"] = journal.fingerprint(root/"course.json")
    study["artifacts"] = {p:journal.fingerprint(root/p) for p in (*PROGRAMS,"start.nvm","course.nvm")}
    journal.store(root/"study.json",study)
    verify(root)
    print("verified",journal.fingerprint(root/"study.json"))


if __name__=="__main__":
    os.umask(0o077)
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    build(cli.parse_args().archive.resolve())
