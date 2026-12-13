"""Build the H100 observer in a private directory. No edits to the H100 sources."""

import argparse
from hashlib import sha256
import difflib
import json
import os
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]
PINS = {
    "hundred.rs": "97b20e5aa00d4f39ce6c9253c24eb54fe7e4dc02a02a8900f98ed13ec49a2e41",
    "hundred/checkpoint.rs": "93c1ef2540b5a1e8fad7d37710402bd5c62545fd9d1e20bc93cef333cd379db1",
    "hundred/plastic.rs": "8b884098859db34d1634b9515b551c58ffe66c98050f580dcd6dce164db7288e",
    "hundred/reference.rs": "7e9dbc94b88431078a4233b99e5e9433e1b8da67bbbf4e47e7fc491ab521470e",
}


def replace(s, before, after):
    if s.count(before) != 1:
        raise ValueError(f"unrecognised source near {before!r}")
    return s.replace(before, after)


def instrument(s):
    # A labelled projection from every cell, grouped by the address of
    # its primary visual afferent. No access to voltages or learned weights.
    s = replace(s, "struct Metrics {", "struct Metrics {\n    population: Vec<u32>,")
    s = replace(
        s,
        "let mut m = Metrics::default();",
        "let mut m = Metrics { population: vec![0; V], ..Metrics::default() };",
    )
    s = replace(
        s,
        "m.spikes += u64::from(spike);",
        """m.spikes += u64::from(spike);
        m.population[id as u8 as usize] += u32::from(spike);""",
    )
    s = replace(
        s,
        "            bins.push(json!",
        """            let mut population = [0u32; V];
            for group in &regions {
                for (sum, count) in population.iter_mut().zip(&group.population) {
                    *sum += *count;
                }
            }
            assert_eq!(population.iter().copied().sum::<u32>() as u64,
                       regions.iter().map(|r| r.spikes).sum::<u64>());
            bins.push(json!""",
    )
    return replace(
        s,
        '{"core":regions.iter()',
        """{"population":population.as_slice(),
                "receptors":vision.as_slice(),"core":regions.iter()""",
    )


def make(out, drive=False, focus=False):
    out = out.resolve()
    out.mkdir()
    folder = out / "examples"
    (folder / "hundred").mkdir(parents=True)
    for name, pin in PINS.items():
        path = ROOT / "examples" / name
        if sha256(path.read_bytes()).hexdigest() != pin:
            raise ValueError("unverified H100 source " + name)
        shutil.copyfile(path, folder / name)
    src = (folder / "hundred.rs").read_text()
    variants = {"observe_memory": instrument(src)}
    if drive or focus:
        from .connect import connect

        variants["recall_memory"] = connect(variants["observe_memory"])
        shutil.copyfile(ROOT / "working_memory/recall.rs", folder / "hundred/recall.rs")
        if focus:
            src_reader = ROOT / "working_memory/recall.rs"
            shutil.copyfile(ROOT / "working_memory/focus.rs", folder / "hundred/focus.rs")
            (folder / "hundred/focused.rs").write_text(
                src_reader.read_text() + '\ninclude!("focus.rs");\n'
            )
            variant = replace(
                variants["recall_memory"], '"hundred/recall.rs"', '"hundred/focused.rs"'
            )
            variants["focus_memory"] = replace(
                variant,
                "    let mut net = Network::start(n, seed,",
                """    if std::path::Path::new(&args[4]).is_dir() {
        if args[2] != "-" || args[3] != "-" {
            return Err("no checkpoints for two rings".into());
        }
        return recall::active(n, seed, &args[4]);
    }
    let mut net = Network::start(n, seed,""",
            )
    for name, text in variants.items():
        (folder / f"{name}.rs").write_text(text)
        diff = difflib.unified_diff(
            src.splitlines(True), text.splitlines(True), fromfile="hundred.rs", tofile=name + ".rs"
        )
        (out / (name + ".diff")).write_text("".join(diff))
    manifest = (ROOT / "Cargo.toml").read_text()
    for name in ("../../NERVA", "../Modell", "../nerva-qemu"):
        manifest = replace(
            manifest, json.dumps(name), json.dumps(str((ROOT / name).resolve()), ensure_ascii=False)
        )
    (out / "Cargo.toml").write_text(manifest)
    shutil.copyfile(ROOT / "Cargo.lock", out / "Cargo.lock")
    for action in ("build", "test"):
        args = ["cargo", action, "--release", "--offline", "--locked", "-j", "2"]
        for name in ("hundred", *variants):
            args.extend(["--example", name])
        subprocess.run(
            args, cwd=out, env={**os.environ, "CARGO_TARGET_DIR": str(out / "target")}, check=True
        )
    for name in ("hundred", *variants):
        shutil.copy2(out / "target/release/examples" / name, out / name)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("out", type=Path)
    p.add_argument("--drive", action="store_true")
    p.add_argument("--focus", action="store_true")
    make(**vars(p.parse_args()))
