"""Rebuild the H275 observer with optional bounded temporal view association."""

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

from observatory import journal
from . import contact_library, field_library, tolerance_build
from .audit import require
from .hundred import sizes
from .hundred_controls import ROOT, change
from .long_build import hashes


def build(origin, library, retinal, output, target):
    reference = tolerance_build.verify(origin)
    field_library.LIBRARY = library
    require(field_library.library_hashes() == contact_library.git_hashes(reference["nerva"]),
            "library sources are not the pinned H275 version")
    limits = json.loads((origin / "limits.json").read_text())["limits"]
    files, meta = tolerance_build.source(origin, retinal, limits)
    require(all(reference[k] == value for k, value in meta.items()), "different H275 source")
    filename = field_library.FIELD
    field = change(files[filename], "    margins: Vec<[u32;3]>,", """    margins: Vec<[u32;3]>,
    #[serde(default)]
    views: view_associations::ViewAssociations,""")
    field = change(field, "        let (accepted, supplemental) = if gray.len()==WIDTH*HEIGHT", """        static PLASTIC: std::sync::OnceLock<bool> = std::sync::OnceLock::new();
        static RECALL_SOURCE: std::sync::OnceLock<bool> = std::sync::OnceLock::new();
        let plastic = *PLASTIC.get_or_init(|| std::env::var("NERVA_VIEW_PLASTICITY").is_ok_and(|v| v == "1"));
        let recall_sources = *RECALL_SOURCE.get_or_init(|| std::env::var("NERVA_VIEW_SOURCE").is_ok_and(|v| v == "recall"));
        let views = if gray.len() == WIDTH*HEIGHT {
            self.views.step(&image, WIDTH, &groups, &mut all, plastic, recall_sources)
        } else { view_associations::Report::default() };
        let (accepted, supplemental) = if gray.len()==WIDTH*HEIGHT""")
    field = change(field, '"matches":matches,"regional":supplemental', '"matches":matches,"regional":supplemental,"views":views')
    files[filename] = field + '\n#[path = "view_associations.rs"]\nmod view_associations;\n'
    files["hundred/view_associations.rs"] = (ROOT / "examples/hundred/view_associations.rs").read_text()
    output.mkdir(mode=0o700)
    with TemporaryDirectory() as work:
        work = Path(work)
        for name, source in files.items():
            p = work / "examples" / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(source)
        manifest = (ROOT / "Cargo.toml").read_text()
        runtime = library.parent / "NERVA_Modell"
        for relative, absolute in (("../../NERVA", library), ("../Modell", runtime / "Modell"),
                                   ("../nerva-qemu", runtime / "nerva-qemu")):
            manifest = change(manifest, json.dumps(relative), json.dumps(str(absolute)))
        (work / "Cargo.toml").write_text(manifest)
        shutil.copy2(ROOT / "Cargo.lock", work / "Cargo.lock")
        env = {**os.environ, "CARGO_TARGET_DIR": str(target)}
        for task in ("test", "build"):
            subprocess.run(["cargo", task, "--offline", "--release", "--locked", "-j2", "--example", "successor"],
                           cwd=work, env=env, check=True)
    candidate = output / "observer"
    shutil.copy2(target / "release/examples/successor", candidate)
    require(sizes(candidate) == reference["dims"], "different observer state layout")
    journal.store(output / "meta.json", dict(candidate=journal.fingerprint(candidate), files=hashes(files),
                  original=reference["artifacts"]["joined"], h275=journal.fingerprint(origin / "study.json")))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("origin", "library", "retinal", "output", "target"):
        cli.add_argument(name, type=lambda s: Path(s).resolve())
    build(**vars(cli.parse_args()))
