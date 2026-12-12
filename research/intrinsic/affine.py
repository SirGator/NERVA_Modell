"""Build the H103 intervention in isolation. Preserve the H100 archive and executable."""
import argparse
import difflib
import json
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

from observatory import journal
from .audit import require
from .hundred import sizes
from .hundred_controls import ROOT, change


BASE = {
    "hundred.rs": "97b20e5aa00d4f39ce6c9253c24eb54fe7e4dc02a02a8900f98ed13ec49a2e41",
    "hundred/plastic.rs": "8b884098859db34d1634b9515b551c58ffe66c98050f580dcd6dce164db7288e",
    "hundred/checkpoint.rs": "93c1ef2540b5a1e8fad7d37710402bd5c62545fd9d1e20bc93cef333cd379db1",
    "hundred/reference.rs": "7e9dbc94b88431078a4233b99e5e9433e1b8da67bbbf4e47e7fc491ab521470e",
}


def intervention(files):
    source = files["hundred.rs"]
    block = source[source.index("fn sources("):source.index("struct Batch")]
    source = change(source, block, 'include!("hundred/affine.rs");\n\n')
    source = change(source, "!n.is_multiple_of(AREAS)", "!n.is_multiple_of(40) || n.is_multiple_of(11)")
    # A test ring must also be divisible by 40. 5120 preserves even region widths.
    files["hundred.rs"] = source.replace("4096", "5120")
    files["hundred/checkpoint.rs"] = files["hundred/checkpoint.rs"].replace("NV100M01", "NV103A01")
    ref = files["hundred/reference.rs"].split("/// Count structural ancestors")[0]
    ref = change(ref, "const N: usize = 4096;", "const N: usize = 5120;")
    ref = change(ref, "let center = 32 + p * 64;", "let center = (N / 64) * p + N / 128;")
    ref = change(ref, "let long = WIDTH + 17;", """let mut incoming = [usize::MAX; N];
    for src in 0..N {
        let target = (11 * src + 2) % N;
        assert_eq!(incoming[target], usize::MAX);
        incoming[target] = src;
    }""")
    ref = change(ref, "offset) in [N - 1, 1, N - long, long]",
                 "src) in [(i+N-1)%N, (i+1)%N, incoming[i], (11*i+2)%N]")
    files["hundred/reference.rs"] = change(ref, "((i + offset) % N) as u64", "src as u64")


def build(out):
    os.umask(0o077)
    examples = ROOT/"examples"
    for name, digest in BASE.items():
        require(journal.fingerprint(examples/name) == digest, f"unreviewed H100 source {name}")
    out.mkdir(parents=True)
    inputs = {name: (examples/name).read_text() for name in (*BASE, "hundred/affine.rs")}
    updated = inputs.copy()
    intervention(updated)
    delta = "".join("".join(difflib.unified_diff(inputs[k].splitlines(True), v.splitlines(True),
                    fromfile="base/"+k, tofile="variant/"+k)) for k, v in updated.items())
    (out/"changes.diff").write_text(delta)
    with TemporaryDirectory() as work:
        tmp = Path(work)
        dest = tmp/"examples"
        (dest/"hundred").mkdir(parents=True)
        for k, text in updated.items():
            (dest/k).write_text(text)
        shutil.copyfile(ROOT/"Cargo.lock", tmp/"Cargo.lock")
        manifest = (ROOT/"Cargo.toml").read_text()
        for path in ("../../NERVA", "../Modell", "../nerva-qemu"):
            manifest = change(manifest, json.dumps(path), json.dumps(str((ROOT/path).resolve()), ensure_ascii=False))
        (tmp/"Cargo.toml").write_text(manifest)
        for job in ("test", "build"):
            command = ["cargo", job, "--offline", "--release", "--locked", "-j1", "--example", "hundred"]
            subprocess.run(command, env={**os.environ, "CARGO_TARGET_DIR": str(tmp/"target")}, cwd=tmp, check=True)
        binary = out/"affine"
        shutil.copy2(tmp/"target/release/examples/hundred", binary)
        journal.store(out/"study.json", dict(study="H103", templates=BASE, magic="NV103A01",
                      builder=journal.fingerprint(Path(__file__)), binary=journal.fingerprint(binary),
                      dims=sizes(binary), sources={k: journal.fingerprint(dest/k) for k in updated},
                      delta=journal.fingerprint(out/"changes.diff")))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("out", type=Path)
    build(cli.parse_args().out.resolve())
