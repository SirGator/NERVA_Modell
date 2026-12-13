"""H210. A local requirement for visual evidence at the plastic contacts only."""
import argparse
import os
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

from observatory import journal
from .audit import require
from . import interference_study as lab, live_provisional as previous
from .hundred import sizes
from .hundred_controls import change, memory_limit
from .long_build import compile_models, hashes
from .terminal_audit import read


def gated(src):
    # The contacts all receive the 1024 visual events. No identity,
    # inferred cause or lab clock enters the new plasticity condition.
    src = change(src, "if learn && copy[i] {", "if learn && copy[i] && !active.is_empty() {")
    return src + """
#[cfg(test)]
mod evidence_tests {
    use super::*;
    #[test]
    fn empty_copy_preserves_only_the_contacts() -> Result<()> {
        let mut f = Field::new()?;
        f.last = vec![0; WIDTH * HEIGHT];
        let mut own = [false; P];
        own[3] = true;
        let mut image = [false; D];
        image[1..9].fill(true);
        f.integrate(&image, &own, SimTime(10_000), true, true)?;
        let w = f.weights.clone();
        let mask = f.on.clone();
        assert_eq!(mask[3], image);
        for n in 1..=5 {
            let at = SimTime(10_000 + n * 320_000);
            let (_, result) = f.integrate(&[false; D], &own, at, true, true)?;
            assert_eq!(result["drive"][3], -256);
            assert!(result["confirmed"].is_null());
            assert_eq!(result["down"], 0);
            assert_eq!(result["removed"], 0);
            assert_eq!(f.weights, w);
            assert_eq!(f.on, mask);
            f = serde_json::from_slice(&serde_json::to_vec(&f).unwrap())?;
        }
        let (_, seen) = f.integrate(&image, &[false; P], SimTime(1_930_000), false, true)?;
        assert_eq!(seen["drive"][3], 8);
        assert!(f.valid());
        Ok(())
    }
}
"""


def source(root):
    old = root.parent/"H209"
    baseline = lab.verify(old)
    files,_ = previous.source(root.parent/"H203")
    require(hashes(files)==baseline["native"],"H209 model has changed")
    path = "hundred/reentry.rs"
    files[path] = gated(files[path])
    return files, dict(study="H210",iso=baseline["iso"],parent=baseline["parent"],dims=baseline["dims"],
        setup=baseline["setup"],reference=journal.fingerprint(old/"study.json"),
        native=hashes(files),sources={p:journal.fingerprint(Path(__file__).with_name(p)) for p in
                                     ("H210.md","evidence_build.py")})


def verify(root):
    _,expected = source(root)
    study = read(root/"study.json")
    require(all(study[k]==v for k,v in expected.items()) and
            set(study["artifacts"])==set(lab.prep.FILES) and
            all(journal.fingerprint(root/f)==digest for f,digest in study["artifacts"].items()) and
            study["artifacts"]["start.nvm"]==study["parent"]["sha256"] and
            all(sizes(root/f)==study["dims"] for f in lab.prep.FILES[1:]),"H210 provenance")
    return study


def build(root):
    memory_limit(100_000_000)
    require(not (root/"study.json").exists() and not any((root/p).exists() for p in lab.prep.FILES),
            "preserve experiment")
    files,study = source(root)
    with TemporaryDirectory(dir=root.parent) as work:
        tmp = Path(work)
        compile_models(tmp,files)
        (root/"coupled").mkdir()
        for p in ("balanced","hold"):
            shutil.copy2(tmp/p,root/"coupled"/p)
    shutil.copyfile(root.parent/"H209/start.nvm",root/"start.nvm")
    study["artifacts"] = {p:journal.fingerprint(root/p) for p in lab.prep.FILES}
    journal.store(root/"study.json",study)
    verify(root)
    print("verified",journal.fingerprint(root/"study.json"))


if __name__=="__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    build(cli.parse_args().archive.resolve())
