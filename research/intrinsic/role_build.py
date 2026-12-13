"""H248. Build an optical coincidence control on top of the untouched H242 checkpoint."""
import argparse
import os
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

from observatory import journal
from .audit import require
from . import required_build as old, terminal_audit as k
from .hundred import budget, sizes
from .hundred_controls import change, memory_limit
from .long_build import hashes

START, END = old.END, old.END + 48*32
PROGRAMS = old.PROGRAMS

BINDING = r"""
// The first raster and sparse differences encode the complete receptive fields.
// Only sites seen both ways in eligible predecessor rasters conduct at recall.
#[derive(Serialize, Deserialize)]
struct Unit {
    different: Vec<u32>,
    weights: [u8; P+1],
}

#[derive(Default,Serialize,Deserialize)]
pub struct Binding {
    prior: Vec<u64>,
    base: Vec<u64>,
    varying: Vec<u64>,
    units: Vec<Unit>,
}

impl Field {
    pub fn binding_image(&self) -> &[u8] { &self.last }
}

impl Binding {
    fn pattern(gray: &[u8]) -> Vec<u64> {
        gray.chunks(64).map(|row| row.iter().enumerate().fold(0, |v,(j,&x)|
            v | (u64::from(x<=71) << j))).collect()
    }

    fn contrast(&self, image: &[u64], masked: bool) -> Vec<u32> {
        let mut result = Vec::new();
        for (i, (&x,&y)) in self.base.iter().zip(image).enumerate() {
            let mut delta = x ^ y;
            if masked { delta &= self.varying[i]; }
            while delta != 0 {
                result.push((64*i) as u32 + delta.trailing_zeros());
                delta &= delta - 1;
            }
        }
        result
    }

    fn observe(&mut self, optical: &[usize], stable: bool) -> usize {
        if self.prior.is_empty() || (optical.is_empty() && !stable) { return 0; }
        if self.base.is_empty() {
            self.base = self.prior.clone();
            self.varying.resize(self.base.len(),0);
        }
        let different = self.contrast(&self.prior,false);
        let index = self.units.iter().position(|u| u.different == different)
            .unwrap_or_else(|| {
                // Reject unsupported growth before storing a partial episode.
                assert!(self.units.len() < 32);
                assert!(self.units.iter().map(|u| u.different.len()).sum::<usize>()
                    + different.len() <= 240_000);
                for &j in &different { self.varying[j as usize / 64] |= 1 << (j % 64); }
                self.units.push(Unit {different, weights: [0; P+1]});
                self.units.len()-1
            });
        let mut changes = 0;
        for i in optical.iter().copied().chain(stable.then_some(P)) {
            let w = &mut self.units[index].weights[i];
            if *w < 2 { *w += 1; changes += 1; }
        }
        changes
    }

    pub fn step(&mut self, gray: &[u8], optical: &[usize], stable: bool, learn: bool, connected: bool)
            -> ([bool; P],bool,Value) {
        let image = Self::pattern(gray);
        let active = self.contrast(&image,true);
        let mut output = [false; P+1];
        let mut hits = 0;
        if self.varying.iter().any(|&v| v != 0) {
            for unit in &self.units {
                if active == unit.different {
                    hits += 1;
                    for (o,&w) in output.iter_mut().zip(&unit.weights) { *o |= w == 2; }
                }
            }
        }
        let mut changes = 0;
        if learn {
            changes = self.observe(optical,stable);
            self.prior = image;
        }
        let contacts = self.units.iter().flat_map(|u| &u.weights).filter(|&&w| w>0).count();
        let confirmed = self.units.iter().flat_map(|u| &u.weights).filter(|&&w| w==2).count();
        let varying = self.varying.iter().map(|v| v.count_ones()).sum::<u32>();
        let fired: Vec<_> = (0..P).filter(|&j| output[j]).collect();
        let quiet = output[P];
        let info = json!({"learn":learn,"connected":connected,"varying":varying,
            "units":self.units.len(),"hits":hits,"contacts":contacts,"confirmed":confirmed,
            "fired":fired,"quiet":quiet,"changes":changes});
        (std::array::from_fn(|i| output[i]), quiet, info)
    }
}

#[cfg(test)]
mod binding_tests {
    use super::*;
    #[test]
    fn register_and_recall_only_varying_sites() -> Result<()> {
        let mut layer = Binding::default();
        for n in 1..=2 {
            layer.step(&[71,72],&[],false,true,false);
            layer.step(&[72,72],&[7],false,true,false);
            layer.step(&[72,72],&[],true,true,false);
            let mut probe: Binding = serde_json::from_slice(&serde_json::to_vec(&layer)?)?;
            let (f, q, _) = probe.step(&[71,71],&[],false,false,true);
            assert_eq!(f[7], n==2);
            assert!(!q);
            assert_eq!(probe.step(&[72,71],&[],false,false,true).1, n==2);
            assert_eq!(probe.varying,vec![1]);
        }
        Ok(())
    }
    #[test]
    fn no_constant_stimulus_can_activate_a_contact() {
        let mut layer = Binding::default();
        for _ in 0..4 {
            assert!(!layer.step(&[0; 128],&[3],false,true,false).0[3]);
        }
        assert_eq!(layer.units.len(),1);
    }
}
"""


def variant(src, mode):
    src=change(src,"    required: reentry::Required,", """    required: reentry::Required,
    #[serde(default)]
    binding: reentry::Binding,""")
    src=change(src,"        let mut required = Value::Null;", """        let mut required = Value::Null;
        let mut binding = Value::Null;""")
    site="                self.h.traces.quiet = inhibition != 0;"
    src=change(src,site,"""                let (signals, still, event) = self.h.binding.step(
                    local.binding_image(), &optical, !patterns.iter().any(|&x| x), LEARN_BINDING, CONNECT_BINDING);
                binding = event;
                if CONNECT_BINDING {
                    for i in 0..P { fired[i] |= signals[i]; }
                    inhibition |= u32::from(still);
                    prediction["relay"] = json!((0..P).filter(|&i| fired[i]).collect::<Vec<_>>());
                    quiet["connected"] = json!(inhibition != 0);
                }
"""+site)
    src=change(src,'"required":required,','"required":required,"binding":binding,')
    if mode=="teach":
        site="        let frame = Frame::read_ppm(&input.frame)?;"
        src=change(src,site,'        if !input.feedback.is_empty() { return Err("teaching copy".into()); }\n'+site)
    return src+f"""
const LEARN_BINDING: bool = {str(mode=="teach").lower()};
const CONNECT_BINDING: bool = {str(mode=="joined").lower()};
"""


def source(root):
    parent=root.parent/"H242"
    files,base=old.source(parent)
    study=k.read(parent/"study.json")
    require(all(study[key]==value for key,value in base.items()) and
            study["artifacts"]["course.nvm"]==study["parent"]["sha256"]==journal.fingerprint(parent/"course.nvm")
            and study["artifacts"]["joined"]==journal.fingerprint(parent/"joined")
            and study["parent"]["tick"]==START,"H242 checkpoint")
    files[old.old.lib.lib.FIELD]+=BINDING
    src=files["successor.rs"]
    for p,label in zip(old.old.build.PROGRAMS,PROGRAMS,strict=True):
        files[p+".rs"]=variant(src,label)
    return files,dict(study="H248",native=hashes(files),baseline=study["parent"],
                      reference=journal.fingerprint(parent/"study.json"),
                      **{key:study[key] for key in ("iso","dims","library","nerva")})


def compile_all(root):
    require(not any((root/p).exists() for p in (*PROGRAMS,"start.nvm","native.json")), "existing build")
    files,base=source(root)
    with TemporaryDirectory(dir=root.parent) as work:
        tmp=Path(work)
        budget(root,k.N,base["dims"],0)
        old.old.build.compile_all(tmp,files)
        for p,name in zip(old.old.build.PROGRAMS,PROGRAMS,strict=True):
            shutil.copy2(tmp/p,root/name)
            require(sizes(root/name)==base["dims"],"different kernel")
    shutil.copyfile(root.parent/"H242/course.nvm",root/"start.nvm")
    base["artifacts"]={p:journal.fingerprint(root/p) for p in (*PROGRAMS,"start.nvm")}
    journal.store(root/"native.json",base)


if __name__=="__main__":
    os.umask(0o077)
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    memory_limit(100_000_000)
    compile_all(cli.parse_args().archive.resolve())
