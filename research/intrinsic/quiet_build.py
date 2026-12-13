"""H220. Two time alignments for prediction of a quiet sensory transition.

Generate private variants of H217. The decoder, feedback and elementary
motor contacts are unchanged. Only the selected quiet cell can inhibit.
"""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

from observatory import journal
from . import anticipation_build as previous
from .audit import require
from .hundred import sizes
from .hundred_controls import ROOT, change, memory_limit
from .long_build import hashes
from .terminal_audit import read

START, PARENT = previous.START, previous.PARENT
PROGRAMS = ("teach", "open", "shifted", "local")
FILES = ("start.nvm", *PROGRAMS)


QUIET = r"""
impl Prediction {
    // Read before changing either set of counters. Familiarity is shared
    // with the usual key predictors, including in the shifted control.
    fn silence(&self, codes: &[u64], familiar: usize) -> ([usize; 2], [bool; 2]) {
        let excite = [&self.quiet, &self.shifted].map(|row|
            codes.iter().filter(|&c| self.seen.get(c) == Some(&2) && row.get(c) == Some(&2)).count());
        (excite, excite.map(|n| n > 0 && n == familiar))
    }

    fn learn_silence(&mut self, x: &[bool; D]) -> [usize; 4] {
        let mut changes = [0; 4];
        if !self.prior.is_empty() && !x.iter().any(|&v| v) {
            for &code in &self.prior {
                strengthen(&mut self.quiet, code, &mut changes[..2]);
            }
            // No wrap or substitution at the beginning of a course.
            for &code in &self.older {
                strengthen(&mut self.shifted, code, &mut changes[2..]);
            }
        }
        changes
    }
}

#[cfg(test)]
mod quiet_tests {
    use super::*;
    #[test]
    fn old_format_and_distinct_predecessors() -> Result<()> {
        let mut old = serde_json::to_value(Prediction::default())?;
        for key in ["older","quiet","shifted"] {
            old.as_object_mut().unwrap().remove(key).unwrap();
        }
        let mut p: Prediction = serde_json::from_value(old)?;
        let mut x = [false; D];
        assert_eq!(p.learn_silence(&x), [0;4]);
        p.learn(vec![1,2], &[]);
        assert_eq!(p.learn_silence(&x), [2,0,0,0]);
        p.learn(vec![2,3], &[]);
        assert_eq!(p.learn_silence(&x), [2,1,2,0]);
        p.learn(vec![1,2], &[]);
        assert_eq!(p.older, vec![2,3]);
        assert_eq!(p.quiet, Counters::from([(1,1),(2,2),(3,1)]));
        assert_eq!(p.shifted, Counters::from([(1,1),(2,1)]));
        x[7] = true;
        assert_eq!(p.learn_silence(&x), [0;4]);
        p.learn(vec![3], &[]);
        assert_eq!(p.silence(&[1,2],2), ([1,0],[false,false]));
        assert_eq!(p.silence(&[2,3],1), ([1,0],[true,false]));
        assert_eq!(p.silence(&[3],0), ([0,0],[false,false]));
        x[7] = false;
        assert_eq!(p.learn_silence(&x), [1,1,2,2]);
        p.learn(vec![3], &[]);
        assert_eq!(p.learn_silence(&x), [0,0,1,0]);
        Ok(())
    }

    #[test]
    fn test_programs_leave_all_three_traces_frozen() -> Result<()> {
        let mut field = Field::new()?;
        field.last = vec![80; WIDTH * HEIGHT];
        let mut p = Prediction::default();
        p.seen.insert(0,2);
        p.quiet.insert(0,2);
        p.shifted.insert(0,1);
        p.prior = vec![1];
        p.older = vec![3];
        let before = serde_json::to_vec(&p)?;
        for (route, enabled) in [(None,false), (Some(0),true), (Some(1),false)] {
            let (_,_,q,inhibit) = p.evaluate(&field,&[false;D],[false;P],false,true,8,route);
            assert_eq!(q, json!({"excite":[1,0],"fired":[true,false],"changes":[0,0,0,0],"connected":enabled}));
            assert_eq!(inhibit, u32::from(enabled));
            assert_eq!(serde_json::to_vec(&p)?, before);
        }
        Ok(())
    }
}
"""


def field(src):
    src = change(src, "    prior: Vec<u64>,", """    prior: Vec<u64>,
    #[serde(default)]
    older: Vec<u64>,
    #[serde(default)]
    quiet: Counters,
    #[serde(default)]
    shifted: Counters,""")
    src = change(src, "Self { prior: vec![], seen:", """Self { prior: vec![], older: vec![],
            quiet: Counters::new(), shifted: Counters::new(), seen:""")
    src = change(src, "self.prior = current;", "self.older = std::mem::replace(&mut self.prior, current);")
    src = change(src, "connected: bool, tolerance: usize) -> ([bool; P], Value) {",
                 """connected: bool, tolerance: usize,
                    route: Option<usize>) -> ([bool; P], Value, Value, u32) {""")
    site = "        let changes = if teach { self.learn(codes, &optical) } else { [0; 4] };"
    src = change(src, site, """        let (q_excite, q_fired) = self.silence(&codes, familiar);
        let q_changes = if teach { self.learn_silence(x) } else { [0; 4] };
        let inhibit = route.is_some_and(|p| q_fired[p]);
        let quiet = json!({"excite":q_excite,"fired":q_fired,"changes":q_changes,"connected":inhibit});
""" + site)
    return change(src, '"confirmed":confirmed}))',
                  '"confirmed":confirmed}), quiet, u32::from(inhibit))') + QUIET


MOTOR = r"""
fn motor_input(cell: &mut Neuron, at: SimTime, arrivals: u32, relay: u32, inhibition: u32) -> Result<bool> {
    let pos = arrivals as f32 * 0.01875 + relay as f32 * 0.65;
    if inhibition != 0 {
        // Preserve the full inhibitory arrival even when excitation cancels it.
        let neg = 0.65;
        Ok(cell.integrate_input_with_components(at, pos - neg, pos + neg, neg)?.is_some())
    } else {
        Ok(arrivals + relay > 0 && cell.integrate_input(at, pos)?.is_some())
    }
}

#[cfg(test)]
#[test]
fn inhibition_even_without_other_arrivals() -> Result<()> {
    let mut baseline = neuron(5)?;
    let mut measured = neuron(5)?;
    for tick in 1..=STEPS {
        let at = SimTime(u64::from(tick)*DT);
        assert!(!motor_input(&mut measured, at, 0, 0, 1)?);
        baseline.integrate_input_with_components(at,-0.65,0.65,0.65)?;
        assert_eq!(measured.last_update(), at);
    }
    assert_eq!(serde_json::to_value(&baseline)?, serde_json::to_value(&measured)?);
    Ok(())
}
"""


def variant(src, program):
    require(program in PROGRAMS, "unknown quiet condition")
    route = {"local":"Some(0)", "shifted":"Some(1)"}.get(program, "None")
    args = "true, false, 0" if program=="teach" else "false, true, 8"
    src = change(src, "        let mut prediction = Value::Null;", """        let mut prediction = Value::Null;
        let mut quiet = Value::Null;
        let mut inhibition = 0u32;""")
    src = change(src, "(fired,prediction) = self.h.prediction.evaluate(",
                 "(fired,prediction,quiet,inhibition) = self.h.prediction.evaluate(")
    src = change(src, f"local, &patterns, fired, {args});", f"local, &patterns, fired, {args}, {route});")
    src = change(src, """if arrivals[i]+relay[i] > 0
                    && self.h.motor[i]
                        .integrate_input(at, arrivals[i] as f32 * 0.01875 + relay[i] as f32 * 0.65)?
                        .is_some()""",
                 "if motor_input(&mut self.h.motor[i], at, arrivals[i], relay[i], inhibition)?")
    src = change(src, '"relay":relay,"current":current,', '"relay":relay,"inhibition":inhibition,"current":current,')
    return change(src, '"prediction":prediction,', '"prediction":prediction,"quiet":quiet,') + MOTOR


def source(root):
    old = root.parent/"H217"
    files, baseline = previous.source(old)
    study = read(old/"study.json")
    require(all(study[k] == v for k,v in baseline.items())
            and journal.fingerprint(old/"start.nvm") == study["artifacts"]["start.nvm"]
            == baseline["parent"]["sha256"], "H217 sources or parent changed")
    programs = {p:files.pop(p+".rs") for p in previous.PROGRAMS}
    files["hundred/reentry.rs"] = field(files["hundred/reentry.rs"])
    for program in PROGRAMS:
        files[program+".rs"] = variant(programs["teach" if program=="teach" else "tolerant"],program)
    sources = dict(baseline["sources"])
    sources.update({p:journal.fingerprint(Path(__file__).with_name(p)) for p in ("H220.md","quiet_build.py")})
    return files, dict(baseline, study="H220", reference=journal.fingerprint(old/"study.json"),
                       native=hashes(files), sources=sources)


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
            and all(sizes(root/f)==study["dims"] for f in PROGRAMS), "H220 provenance")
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
    shutil.copyfile(root.parent/"H217/start.nvm",root/"start.nvm")
    study["artifacts"] = {p:journal.fingerprint(root/p) for p in FILES}
    journal.store(root/"study.json",study)
    verify(root)
    print("verified",journal.fingerprint(root/"study.json"))


if __name__=="__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    build(cli.parse_args().archive.resolve())
