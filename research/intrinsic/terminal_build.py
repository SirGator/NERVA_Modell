"""H105. Extend an audited H103 state in an isolated offline build."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

from observatory import journal
from . import affine
from .audit import require
from .hundred import budget, process, sizes
from .hundred_controls import ROOT, change, variants

N = 1_000_000
PARENT = "32af5d07087225a02d28c7415ec9f748a9b576bf83316cd3d6189fd4491c4fdb"


def between(text, start, end, value):
    a = text.index(start)
    return change(text, text[a:text.index(end, a)], value)


def keyboard(src, ports):
    src = src[:src.index("\n#[cfg(test)]\nmod tests {")]
    src = between(src, "    keyboard::Key,", "    vision_encoder::", "")
    src = between(src, "// Eight nonoverlapping sources", "struct Network", ports + "\n")
    src = between(src, "        if !(5120..=", "        if h.sensory", """        if n != N || seed != 71 {
            return Err("wrong H105 population".into());
        }
        let (h, cells) = checkpoint::load(&load.ok_or("H105 requires a parent")?, n, seed)?;
""")
    src = between(src, "        let copy = match input.feedback", "            let time = Instant", """        let copy = feedback(&input.feedback)?;
        let mut bins = Vec::new();
        let mut motor = [0u32; P];
        let mut first = [STEPS; P];
        let mut totals = [0u32; P];
        for sub in 0..STEPS {
""")
    src = between(src, "                    pulses.push(", "                }\n            }\n            bins.push",
                  "                    first[i] = first[i].min(sub);\n")
    edits = (
        ("const OUT: usize = 64;", "const OUT: usize = 256;"),
        ("copy: [bool; 2]", "copy: [bool; P]"),
        ("j < 2 * COPY / AREAS && b.copy[j % 2]", "j < P * COPY / AREAS && b.copy[copy_port(j)]"),
        ("if h.sensory.len() != V || h.motor.len() != 2 || h.copies.len() != 2",
         "if h.sensory.len() != V || h.motor.len() != P || h.copies.len() != P"),
        ("u32::MAX - 4", "u32::MAX - STEPS"),
        ("let mut copied = [false; 2]", "let mut copied = [false; P]"),
        ("let mut hits = [0u32; 2]", "let mut hits = [0u32; P]"),
        ("let mut arrivals = [0u32; 2]", "let mut arrivals = [0u32; P]"),
        ("for (i, key) in [Key::A, Key::D].into_iter().enumerate()", "for i in 0..P"),
        ("if arrivals[i] > 0", "totals[i] += arrivals[i];\n                if arrivals[i] > 0"),
        ("arrivals[i] as f32 * 0.075", "arrivals[i] as f32 * 0.01875"),
        ("decode_ad(&pulses, start, end, AdRule::CountThenFirstSpike, 0)?", "decode(&motor, &first, &totals)"),
        ('"neurons":n+V+4', '"neurons":n+V+2*P'),
        ("n*5+2*(COPY+OUT)", "n*5+P*(COPY+OUT)"),
        ("chosen.map(|k|k.qcode())", "chosen.map(|k|PORTS[k])"),
        ('    if args == ["--sizes"]', '''    if args.len() == 3 && args[0] == "--extend" {
        return extend(std::path::Path::new(&args[1]), std::path::Path::new(&args[2]));
    }
    if args == ["--sizes"]'''),
    )
    for old, new in edits:
        src = change(src, old, new)
    return src


def generate(study):
    inputs = ROOT/"examples"
    for name, digest in affine.BASE.items():
        require(journal.fingerprint(inputs/name) == digest, "unreviewed H100 source")
    files = {k: (inputs/k).read_text() for k in (*affine.BASE, "hundred/affine.rs")}
    affine.intervention(files)
    require({k: hashlib.sha256(v.encode()).hexdigest() for k, v in files.items()} == study["sources"],
            "unreviewed H103 source")
    files["hundred/legacy.rs"] = files["hundred/checkpoint.rs"]
    files["hundred/checkpoint.rs"] = files["hundred/legacy.rs"].replace("NV103A01", "NV105K01")
    ports = (inputs/"hundred/terminal.rs").read_text()
    original = files.pop("hundred.rs")
    frozen = variants((inputs/"hundred.rs").read_text())["frozen"]
    block = frozen[frozen.index("let weights = cell.plastic.weights;"):frozen.index("        m.up +=")]
    files["keys.rs"] = keyboard(original, ports)
    files["fixed.rs"] = keyboard(change(original, "let (up, down, change) = cell.plastic.step(pre, spike);\n",
                                        block), ports)
    return files


def build(archive, out):
    os.umask(0o077)
    study = json.loads((archive/"study.json").read_text())
    parent = archive/"H100/states/2-1.nvm"
    require(journal.fingerprint(parent) == PARENT ==
            json.loads((archive/"H100/audit.json").read_text())["states"][parent.name], "wrong parent")
    require(journal.fingerprint(archive/"affine") == study["binary"], "reference executable")
    files = generate(study)
    out.mkdir(exist_ok=True, parents=True)
    require(not any((out/key).exists() for key in ("keys", "fixed", "study.json", "start.nvm")), "existing study")
    with TemporaryDirectory() as work:
        tmp = Path(work)
        dest = tmp/"examples"
        (dest/"hundred").mkdir(parents=True)
        for k, text in files.items():
            (dest/k).write_text(text)
        shutil.copyfile(ROOT/"Cargo.lock", tmp/"Cargo.lock")
        manifest = (ROOT/"Cargo.toml").read_text()
        for path in ("../../NERVA", "../Modell", "../nerva-qemu"):
            manifest = change(manifest, json.dumps(path), json.dumps(str((ROOT/path).resolve()), ensure_ascii=False))
        (tmp/"Cargo.toml").write_text(manifest)
        target = Path(os.environ.get("CARGO_TARGET_DIR", tmp/"target")).resolve()
        for job in ("test", "build"):
            command = ["cargo", job, "--offline", "--release", "--locked", "-j1",
                       "--example", "keys", "--example", "fixed"]
            subprocess.run(command, env={**os.environ, "CARGO_TARGET_DIR": str(target)}, cwd=tmp, check=True)
        dims = sizes(target/"release/examples/keys")
        guard = budget(out, N, dims, 0)
        start = tmp/"start.nvm"
        subprocess.run([target/"release/examples/keys", "--extend", parent, start], check=True)
        for key in ("keys", "fixed"):
            shutil.copy2(target/"release/examples"/key, out/key)
        shutil.copy2(start, out/start.name)
        journal.store(out/"study.json", dict(study="H105", parent=PARENT, magic="NV105K01", dims=dims,
                      builder=journal.fingerprint(Path(__file__)), budget=guard,
                      artifacts={k: journal.fingerprint(out/k) for k in ("keys", "fixed", "start.nvm")},
                      sources={k: journal.fingerprint(dest/k) for k in files}))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("out", type=Path)
    args = cli.parse_args()
    build(args.archive.resolve(), args.out.resolve())
