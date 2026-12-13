"""H227. Sparse traces before the frozen H220 projection, inside the native observer."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

from observatory import journal
from . import follow_study as lab, quiet_build as old
from .audit import require
from .hundred import sizes
from .hundred_controls import ROOT, change, memory_limit
from .long_build import hashes
from .terminal_audit import read

TRACE = r"""
#[derive(Serialize, Deserialize, Default)]
pub struct Traces {
    pub quiet: bool,
    marks: std::collections::BTreeMap<usize, (u64, u8, bool)>,
}

impl Traces {
    fn update(&mut self, old: &[u64], now: &mut [u64], copy: bool, optical: bool) -> Value {
        assert_eq!(old.len(), now.len());
        let surprise = self.quiet && !copy && optical;
        let stable = self.quiet && !copy && !optical;
        let mut changed = 0usize;
        for (i, (&a, &b)) in old.iter().zip(now.iter()).enumerate() {
            if a != b {
                changed += 1;
                let origin = self.marks.remove(&i).map_or(a, |m| m.0);
                if copy && b != origin {
                    self.marks.insert(i, (origin, 0, false));
                }
            }
        }
        let (mut active, mut mature) = (0usize, 0usize);
        for (&i, (origin, count, on)) in &mut self.marks {
            if old[i] == now[i] {
                if *count == 2 {
                    *on |= surprise;
                } else {
                    *count = if stable { *count + 1 } else { 0 };
                }
            }
            mature += usize::from(*count == 2);
            if *on {
                now[i] = *origin;
                active += 1;
            }
        }
        json!({"active":active, "marked":self.marks.len(), "mature":mature,
               "changed":changed, "surprise":surprise, "stable":stable})
    }

    pub fn projection(&mut self, before: &[u64], field: &Field, copy: bool, optical: bool)
            -> (Vec<u64>, Value) {
        let mut codes = field.locations();
        let stats = self.update(before, &mut codes, copy, optical);
        let mut distinct: Vec<_> = codes.into_iter().collect::<std::collections::HashSet<_>>()
            .into_iter().collect();
        distinct.sort_unstable();
        (distinct, stats)
    }
}

impl Field {
    pub fn locations(&self) -> Vec<u64> {
        locations(&self.last, WIDTH)
    }
}

#[cfg(test)]
#[test]
fn confirmation_before_pooling() -> Result<()> {
    let mut trace = Traces::default();
    let x = [1,2,3];
    let y = [4,5,3];
    trace.update(&x,&mut y.clone(),true,true);
    trace.quiet = true;
    trace.update(&y,&mut y.clone(),false,false);
    assert_eq!(trace.update(&y,&mut y.clone(),false,true)["active"],0);
    for _ in 0..2 {
        trace.update(&y,&mut y.clone(),false,false);
    }
    let mut trace: Traces = serde_json::from_slice(&serde_json::to_vec(&trace)?)?;
    let z = [4,6,3];
    let mut actual = z;
    let event = trace.update(&y,&mut actual,false,true);
    assert_eq!(event["active"],1);
    assert_eq!(actual,[1,6,3]);
    trace.quiet = false;
    actual = z;
    trace.update(&z,&mut actual,false,false);
    assert_eq!(actual,[1,6,3]);
    assert_eq!(trace.update(&z,&mut [8,6,3],true,true)["active"],0);
    assert_eq!(trace.update(&[8,6,3],&mut [1,6,3],true,true)["marked"],0);
    Ok(())
}
"""


def variant(src,field):
    # Reuse the exact sliding 8x8 encoder before its original deduplication.
    block = field[field.index("fn pooled("):field.index("fn dual(")]
    prefix = block[:block.index("    let mut codes")]
    field += prefix.replace("fn pooled(", "fn locations(") + """
    (0..lines.len() - 7 * stride).map(|i|
        u64::from_le_bytes(std::array::from_fn(|y| lines[i + y * stride]))).collect()
}
""" + TRACE
    field = change(field, "route: Option<usize>) ->", "route: Option<usize>, projection: Option<Vec<u64>>) ->")
    field = change(field,"let codes = pooled(&field.last, WIDTH);",
                   "let codes = projection.unwrap_or_else(|| pooled(&field.last, WIDTH));")
    field = change(field,"false,true,8,route);","false,true,8,route,None);")
    src = change(src,"    prediction: reentry::Prediction,", """    prediction: reentry::Prediction,
    #[serde(default)]
    traces: reentry::Traces,""")
    src = change(src,"        let patterns = local.sample(&frame)?;", """        let before = local.locations();
        let patterns = local.sample(&frame)?;
        let mut trace = Value::Null;""")
    site = "                (fired,prediction,quiet,inhibition) = self.h.prediction.evaluate("
    src = change(src,site,"""                let (projection, activity) = self.h.traces.projection(
                    &before, local, copied.iter().any(|&v| v), patterns.iter().any(|&v| v));
                trace = activity;
""" + site)
    src = change(src,"fired, false, true, 8, Some(0));", """fired, false, true, 8, Some(0), Some(projection));
                self.h.traces.quiet = inhibition != 0;""")
    return change(src,'"prediction":prediction,','"prediction":prediction,"trace":trace,'),field


def source(root):
    previous = root.parent/"H223"
    study = lab.verify(previous)
    files,base = old.source(root.parent/"H220")
    require(base["native"]==read(root.parent/"H220/study.json")["native"],"H220 source")
    program,field = variant(files["local.rs"],files["hundred/reentry.rs"])
    for f in old.PROGRAMS:
        files.pop(f+".rs")
    files.update({"field.rs":program,"hundred/reentry.rs":field})
    return files,dict(study="H227",native=hashes(files),reference=journal.fingerprint(previous/"study.json"),
                      **{k:study[k] for k in ("iso","dims","parent","course","training","setup")},
                      sources={f:journal.fingerprint(Path(__file__).with_name(f))
                               for f in ("field_build.py","H227.md")})


def verify(root):
    _,expected = source(root)
    study = read(root/"study.json")
    require(all(study[k]==v for k,v in expected.items()) and
            study["artifacts"]=={k:journal.fingerprint(root/k) for k in ("field","course.nvm")}
            and study["artifacts"]["course.nvm"]==study["parent"]["sha256"] and
            sizes(root/"field")==study["dims"],"H227 provenance")
    return study


def build(root):
    memory_limit(100_000_000)
    require(not root.exists(),"preserve experiment")
    files,study = source(root)
    with TemporaryDirectory(dir=root.parent) as work:
        tmp = Path(work)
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
        for task in ("test","build"):
            subprocess.run(["cargo",task,"--offline","--release","--locked","-j2","--example","field"],
                           env={**os.environ,"CARGO_TARGET_DIR":str(target)},cwd=tmp,check=True)
        root.mkdir()
        shutil.copy2(target/"release/examples/field",root/"field")
    shutil.copyfile(root.parent/"H223/course.nvm",root/"course.nvm")
    study["artifacts"] = {p:journal.fingerprint(root/p) for p in ("field","course.nvm")}
    journal.store(root/"study.json",study)
    verify(root)
    print("verified",journal.fingerprint(root/"study.json"))


if __name__=="__main__":
    os.umask(0o077)
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    build(cli.parse_args().archive.resolve())
