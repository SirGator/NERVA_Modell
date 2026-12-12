"""H114. Install an audited visual front end on the same H108 core."""
import argparse
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
from tempfile import TemporaryDirectory

from observatory import journal
from .audit import require
from .hundred import budget, process, sizes
from .hundred_audit import exact
from .hundred_controls import ROOT, change, memory_limit
from .long_build import between, compile_models, generate as h108, hashes, PROGRAMS
from .terminal_audit import N, read

BRIGHT = 0.06249011066696483
GAINS = {"mixed": (BRIGHT/2, 63.54697897904241), "dim": (BRIGHT/2, 0.), "light": (BRIGHT, 0.)}
MAGIC = {"mixed": "NV114M01", "dim": "NV114D01", "light": "NV114B01"}


def generate(root, profile):
    files = h108(root.parent/"H108")
    require(hashes(files) == read(root.parent/"H108/study.json")["sources"], "unreviewed H108")
    files["hundred/pool.rs"] = (ROOT/"examples/hundred/pool.rs").read_text()
    old = files["hundred/legacy.rs"] = files["hundred/checkpoint.rs"]
    files["hundred/checkpoint.rs"] = change(old.replace("NV108B01", MAGIC[profile]), "16 << 20", "32 << 20")
    lum, trans = GAINS[profile]
    edits = (
        ("    vision_encoder::{Encoding, VisionEncoder},\n", ""),
        ("const V: usize = 256;", f'const LUMA: f64 = {lum!r};\nconst TRANSIENT: f64 = {trans!r};\n'
         'include!("hundred/pool.rs");'),
        ("if id < V { 1_000 }", "if id < 256 || id >= OFFSET { 1_000 }"),
        ("    fn new(i: usize, seed: u64) -> Self", "    #[allow(dead_code)]\n    fn new(i: usize, seed: u64) -> Self"),
        ("    sensory: Vec<Neuron>,", "    sensory: Vec<Neuron>,\n    #[serde(default)]\n    prev_gray: Vec<f32>,"),
        ("    visual: u64,", "    visual: u64,\n    fan: [u64; 3],"),
        ("        let visual = b.vision[id as u8 as usize];", """        let mut visual = 0u16;
        for p in 0..3 {
            let n = b.vision[anchor(id, p)];
            visual += u16::from(n);
            m.fan[p] += u64::from(n);
        }"""),
        ("if h.sensory.len() != V ||", """if h.prev_gray.len() != if h.tick == 48 { 0 } else { GRID }
            || h.prev_gray.iter().any(|&v| !(0.0..=1.0).contains(&v))
            || h.sensory.len() != V ||"""),
        ("            let mut copied =", """            let mut planes = [0u64; 3];
            let mut active = Vec::new();
            for (i, &num) in vision.iter().enumerate() {
                if num > 10 { return Err("refractory bound".into()); }
                if num > 0 {
                    planes[i / GRID] += u64::from(num);
                    active.push((i, num));
                }
            }
            visual_trace.push(active);
            let pooled = pools(&vision);
            let mut copied ="""),
        ("                vision: &vision,", "                vision: &pooled,"),
        ('            bins.push(json!({"core":', '''            let fan: [u64; 3] = std::array::from_fn(|p| regions.iter().map(|r| r.fan[p]).sum());
            bins.push(json!({"planes":planes, "fan":fan, "core":'''),
        ('"synapses":n*5+P*(COPY+OUT)', '"synapses":n*52+P*(COPY+OUT),"visual_trace":visual_trace'),
    )
    for name in PROGRAMS:
        src = between(files[name+".rs"], "    let (h, cells) = legacy::", "    checkpoint::save(dest",
                      "    let (mut h, cells) = legacy::load(path, N, 71)?;\n    retune(&mut h)?;\n")
        src = between(src, "        for v in VisionEncoder::new", "        let copy = feedback",
                      "        project(&mut self.h, &frame, start)?;\n        let mut visual_trace = Vec::new();\n")
        for a, b in edits:
            src = change(src, a, b)
        files[name+".rs"] = src
    return files


def header(path):
    with path.open("rb") as f:
        magic, size = struct.unpack("<8sI", f.read(12))
        require(size <= 32*2**20 and path.stat().st_size == 20+size+44*N, "checkpoint size")
        return magic.decode(), json.loads(f.read(size)), f.read(44*N)


def verify(tmp, root, profile, parent):
    start = tmp/"start.nvm"
    _, old, core = header(parent)
    magic, new, cells = header(start)
    require(magic == MAGIC[profile] and cells == core and all(new[k] == old[k]
            for k in ("seed", "n", "tick", "motor", "copies")), "core or motor change")
    require(new["prev_gray"] == [] and len(new["sensory"]) == 12288 and
            len({v["id"] for k in ("motor", "copies", "sensory") for v in new[k]}) == 12288+58,
            "sensor IDs or history")
    del cells, core, old, new
    source = root.parent/"H108/balance"
    with (source/"journal.jsonl").open() as fp:
        rows = [json.loads(next(fp)) for _ in range(3)]
    frames = [tmp/f"{i}.ppm" for i in range(3)]
    for row, frame in zip(rows, frames, strict=True):
        journal.restore_frame(source, row["sensor"], frame)
    check = []
    peak = 0
    for name in PROGRAMS:
        binary = tmp/name
        dims = sizes(binary)
        budget(tmp, N, dims, peak)
        end = tmp/f"{name}.nvm"
        with process(binary, N, start, end, expected_tick=48) as (info, query):
            trace = [query(f, []) for f in frames]
        peak = max(peak, info["peak"])
        for i, out in enumerate(trace):
            active = sum(sum(b["planes"][1:]) for b in out["bins"])
            require((active > 0) == (i > 0 and profile == "mixed"), "absent or spurious contrast")
            require(out["neurons"] == N+12346 and out["synapses"] == N*52+11136, "physical counts")
        mid = tmp/f"{name}.part"
        result = tmp/f"{name}.continued"
        for first, last, before, after in ((0, 2, start, mid), (2, 3, mid, result)):
            budget(tmp, N, dims, peak)
            with process(binary, N, before, after, expected_tick=48+32*first) as (info, query):
                for i in range(first, last):
                    require(exact(query(frames[i], []), trace[i]), "changed responses after resume")
            peak = max(peak, info["peak"])
        require(journal.fingerprint(end) == journal.fingerprint(result), "changed checkpoint after resume")
        check.append(dict(binary=name, end=journal.fingerprint(end), peak=peak))
        print("replayed", profile, name, check[-1], flush=True)
    return check


def build(root):
    os.umask(0o077)
    memory_limit(100_000_000)
    parent = root.parent/"H108/start.nvm"
    old = read(root.parent/"H108/study.json")
    require(journal.fingerprint(parent) == old["artifacts"]["start.nvm"], "parent identity")
    require(not any(root.iterdir()), "choose an empty directory")
    records, artifacts = {}, {}
    with TemporaryDirectory(dir=root.parent) as work:
        for profile in GAINS:
            tmp = Path(work)/profile
            files = generate(root, profile)
            compile_models(tmp, files)
            dims = sizes(tmp/"balanced")
            guard = budget(root, N, dims, 0)
            subprocess.run([tmp/"balanced", "--extend", parent, tmp/"start.nvm"], check=True)
            test = verify(tmp, root, profile, parent)
            records[profile] = dict(sources=hashes(files), guard=guard, tests=test)
            for k in (*PROGRAMS, "start.nvm"):
                artifacts[f"{profile}/{k}"] = journal.fingerprint(tmp/k)
        for k in artifacts:
            (root/k).parent.mkdir(exist_ok=True)
            shutil.copy2(Path(work)/k, root/k)
    journal.store(root/"study.json", dict(study="H114", dims=dims, gains=GAINS, magic=MAGIC,
                  parent=journal.fingerprint(parent), artifacts=artifacts, records=records,
                  builder=journal.fingerprint(Path(__file__)), plan=journal.fingerprint(Path(__file__).with_name("H114.md"))))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    build(cli.parse_args().archive.resolve())
