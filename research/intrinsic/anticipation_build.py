"""H217. Add the H216 pooled, one-frame prediction field to the frozen H210 network."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

from observatory import journal
from . import evidence_build
from .audit import require
from .hundred import sizes
from .hundred_controls import ROOT, change, memory_limit
from .long_build import hashes
from .terminal_audit import read

START = 29232
PARENT = "train/states/clean-1.nvm"
PROGRAMS = ("teach", "silent", "exact", "tolerant")
FILES = ("start.nvm", *PROGRAMS)

FIELD = r"""
// H217. The same coordinates and bit order as H216, with no positional tags.
type Counters = std::collections::BTreeMap<u64, u8>;

#[derive(Serialize, Deserialize)]
pub struct Prediction {
    prior: Vec<u64>,
    seen: Counters,
    coactive: [Counters; P],
}

impl Default for Prediction {
    fn default() -> Self {
        Self { prior: vec![], seen: Counters::new(), coactive: std::array::from_fn(|_| Counters::new()) }
    }
}

fn pooled(gray: &[u8], width: usize) -> Vec<u64> {
    let stride = width - 7;
    let mut lines = Vec::with_capacity(stride * (gray.len() / width));
    for row in gray.chunks_exact(width) {
        let mut code = 0u8;
        for (x, &value) in row.iter().enumerate() {
            code = (code >> 1) | (u8::from(value <= 71) << 7);
            if x >= 7 {
                lines.push(code);
            }
        }
    }
    let mut codes = std::collections::HashSet::new();
    for i in 0..lines.len() - 7 * stride {
        codes.insert(u64::from_le_bytes(std::array::from_fn(|y| lines[i + y * stride])));
    }
    let mut result: Vec<_> = codes.into_iter().collect();
    result.sort_unstable();
    result
}

fn dual(field: &Field, x: &[bool; D]) -> Vec<usize> {
    let size = x.iter().filter(|&&v| v).count() as i32;
    let distance: [i32; P] = std::array::from_fn(|p|
        field.on[p].iter().zip(x).filter(|(a,b)| a != b).count() as i32);
    for factor in [16, 4] {
        let hits: Vec<_> = (0..P).filter(|&p| size - factor * distance[p] >= 8).collect();
        if !hits.is_empty() {
            return hits;
        }
    }
    vec![]
}

fn strengthen(counters: &mut Counters, code: u64, changes: &mut [usize]) {
    let weight = counters.entry(code).or_default();
    if *weight < 2 {
        *weight += 1;
        changes[0] += 1;
        changes[1] += usize::from(*weight == 2);
    }
}

impl Prediction {
    fn learn(&mut self, current: Vec<u64>, optical: &[usize]) -> [usize; 4] {
        let mut changes = [0; 4];
        for &code in &self.prior {
            strengthen(&mut self.seen, code, &mut changes[..2]);
            for &p in optical {
                strengthen(&mut self.coactive[p], code, &mut changes[2..]);
            }
        }
        self.prior = current;
        changes
    }

    fn discharge(&self, current: &[u64], tolerance: usize) -> (usize, [usize; P], Vec<usize>) {
        let mut familiar = 0;
        let mut excite = [0; P];
        for code in current {
            if self.seen.get(code) == Some(&2) {
                familiar += 1;
                for (v, row) in excite.iter_mut().zip(&self.coactive) {
                    *v += usize::from(row.get(code) == Some(&2));
                }
            }
        }
        let fired = (0..P).filter(|&p|
            excite[p] > 0 && familiar - excite[p] <= tolerance).collect();
        (familiar, excite, fired)
    }

    pub fn evaluate(&mut self, field: &Field, x: &[bool; D], mut relay: [bool; P],
                    teach: bool, connected: bool, tolerance: usize) -> ([bool; P], Value) {
        let codes = pooled(&field.last, WIDTH);
        let active = codes.len();
        let (familiar, excite, fired) = self.discharge(&codes, tolerance);
        if connected {
            for &p in &fired {
                relay[p] = true;
            }
        }
        // No pre-course observation is eligible for the first association.
        let optical = if self.prior.is_empty() { vec![] } else { dual(field, x) };
        let changes = if teach { self.learn(codes, &optical) } else { [0; 4] };
        let contacts: usize = self.coactive.iter().map(Counters::len).sum();
        let confirmed = self.coactive.iter().flat_map(|row| row.values()).filter(|&&n| n == 2).count();
        let indices: Vec<_> = (0..P).filter(|&p| relay[p]).collect();
        (relay, json!({"active":active, "familiar":familiar, "excite":excite, "fired":fired,
            "relay":indices, "changes":changes, "optical":optical, "afferents":self.seen.len(),
            "contacts":contacts, "confirmed":confirmed}))
    }
}

#[cfg(test)]
mod anticipation_tests {
    use super::*;
    #[test]
    fn overlapping_patterns_preserve_all_bits() {
        let mut gray = [72; 72];
        gray[0] = 71;
        gray[71] = 0;
        assert_eq!(pooled(&gray, 9), vec![1, 1 << 63]);
        assert_eq!(pooled(&[71;81], 9), vec![u64::MAX]);
    }
    #[test]
    fn strict_tie_blocks_the_wider_readout() -> Result<()> {
        let mut field = Field::new()?;
        let mut x = [false; D];
        x[1..13].fill(true);
        field.on[0][1..12].fill(true);
        assert_eq!(dual(&field, &x), vec![0]);
        field.on[1].copy_from_slice(&x);
        field.on[2].copy_from_slice(&x);
        assert_eq!(dual(&field, &x), vec![1,2]);
        Ok(())
    }
    #[test]
    fn two_prior_exposures_and_tolerance() -> Result<()> {
        let mut pred = Prediction::default();
        let codes: Vec<_> = (0..10).collect();
        assert_eq!(pred.learn(codes.clone(), &[]), [0; 4]);
        assert_eq!(pred.learn(codes, &[]), [10,0,0,0]);
        assert_eq!(pred.learn(vec![0], &[]), [10,10,0,0]);
        assert_eq!(pred.learn(vec![0], &[3]), [0,0,1,0]);
        assert!(pred.discharge(&[0], 8).2.is_empty());
        pred = serde_json::from_slice(&serde_json::to_vec(&pred)?)?;
        assert_eq!(pred.learn(vec![0], &[3]), [0,0,1,1]);
        assert_eq!(pred.learn(vec![0], &[3]), [0;4]);
        assert_eq!(pred.discharge(&[0, 100], 0).2, vec![3]);
        assert!(pred.discharge(&[0,1], 0).2.is_empty());
        assert_eq!(pred.discharge(&(0..9).collect::<Vec<_>>(), 8).2, vec![3]);
        assert!(pred.discharge(&(0..10).collect::<Vec<_>>(), 8).2.is_empty());
        assert!(pred.discharge(&[1], 8).2.is_empty());
        Ok(())
    }
}
"""


def variant(hold, program):
    require(program in PROGRAMS and "const LOCAL_LEARN: bool = false;" in hold, "H210 frozen source")
    teach = str(program == "teach").lower()
    relay = str(program in ("exact", "tolerant")).lower()
    tolerance = 8 if program == "tolerant" else 0
    code = change(hold, "    motor: Vec<Neuron>,", """    #[serde(default)]
    prediction: reentry::Prediction,
    motor: Vec<Neuron>,""")
    code = change(code, "        let mut info = Value::Null;", """        let mut info = Value::Null;
        let mut prediction = Value::Null;""")
    if program == "teach":
        entry = "        let frame = Frame::read_ppm(&input.frame)?;"
        code = change(code, entry, """        if !input.feedback.is_empty() {
            return Err("unexpected teaching copy".into());
        }
""" + entry)
    site = "                (fired,info) = local.integrate(&patterns, &copied, at, LOCAL_LEARN, COUPLED)?;"
    code = change(code, site, site + f"""
                (fired,prediction) = self.h.prediction.evaluate(
                    local, &patterns, fired, {teach}, {relay}, {tolerance});""")
    return change(code, '"local":info,', '"local":info,"prediction":prediction,')


def source(root):
    old = root.parent/"H211"
    files, baseline = evidence_build.source(root.parent/"H210")
    study = read(old/"study.json")
    audit = read(old/"train/audit.json")
    parent = audit["endpoints"][PARENT]
    require(study["study"]=="H211" and study["native"]==baseline["native"]
            and study["reference"]==journal.fingerprint(root.parent/"H210/study.json")
            and audit["protocol"]=="H211" and audit["replayed"]
            and audit["manifest_sha256"]==journal.fingerprint(old/"train/meta.json")
            and read(old/"train/meta.json")["study"]==journal.fingerprint(old/"study.json")
            and parent["sha256"]==journal.fingerprint(old/PARENT) and parent["tick"]==START
            and not parent["last_action"], "H211 clean origin")
    files.pop("balanced.rs")
    hold = files.pop("hold.rs")
    files["hundred/reentry.rs"] += FIELD
    for program in PROGRAMS:
        files[program+".rs"] = variant(hold, program)
    return files, dict(study="H217", iso=study["iso"], parent=parent, dims=study["dims"],
        setup=study["setup"], reference=journal.fingerprint(old/"study.json"),
        training=journal.fingerprint(old/"train/audit.json"), native=hashes(files),
        sources={p:journal.fingerprint(Path(__file__).with_name(p)) for p in
                 ("H217.md", "anticipation_build.py", "anticipate.py")})


def compile_models(tmp, files):
    dest = tmp/"examples"
    (dest/"hundred").mkdir(parents=True)
    for name, text in files.items():
        (dest/name).write_text(text)
    shutil.copyfile(ROOT/"Cargo.lock", tmp/"Cargo.lock")
    manifest = (ROOT/"Cargo.toml").read_text()
    for path in ("../../NERVA", "../Modell", "../nerva-qemu"):
        manifest = change(manifest, json.dumps(path), json.dumps(str((ROOT/path).resolve()), ensure_ascii=False))
    (tmp/"Cargo.toml").write_text(manifest)
    target = Path(os.environ.get("CARGO_TARGET_DIR", tmp/"target")).resolve()
    for task, names in (("test", ("teach",)), ("build", PROGRAMS)):
        command = ["cargo", task, "--offline", "--release", "--locked", "-j2"]
        for name in names:
            command.extend(("--example", name))
        subprocess.run(command, env={**os.environ, "CARGO_TARGET_DIR": str(target)}, cwd=tmp, check=True)
    for name in PROGRAMS:
        shutil.copy2(target/"release/examples"/name, tmp/name)


def verify(root):
    _, expected = source(root)
    study = read(root/"study.json")
    require(all(study[k]==v for k,v in expected.items()) and set(study["artifacts"])==set(FILES)
            and all(journal.fingerprint(root/f)==digest for f,digest in study["artifacts"].items())
            and study["artifacts"]["start.nvm"]==study["parent"]["sha256"]
            and all(sizes(root/f)==study["dims"] for f in PROGRAMS), "H217 provenance")
    return study


def build(root):
    memory_limit(100_000_000)
    root.mkdir(exist_ok=True)
    require(not (root/"study.json").exists() and not any((root/p).exists() for p in FILES),
            "preserve experiment")
    files,study = source(root)
    with TemporaryDirectory(dir=root.parent) as work:
        tmp = Path(work)
        compile_models(tmp,files)
        for p in PROGRAMS:
            shutil.copy2(tmp/p,root/p)
    shutil.copyfile(root.parent/"H211"/PARENT,root/"start.nvm")
    study["artifacts"] = {p:journal.fingerprint(root/p) for p in FILES}
    journal.store(root/"study.json",study)
    verify(root)
    print("verified",journal.fingerprint(root/"study.json"))


if __name__=="__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    build(cli.parse_args().archive.resolve())
