"""H135. Add a native local receptive field to the connected H131 continuation."""
import argparse
import json
import os
from pathlib import Path
import shutil
import struct
from tempfile import TemporaryDirectory

from observatory import journal
from .audit import require
from .hundred import budget, process, sizes
from .hundred_audit import exact
from .hundred_controls import change, memory_limit
from . import phase_build as old
from .long_build import PROGRAMS, compile_models, hashes
from .terminal_audit import N, read

START = 20528
PARENT = "train/states/poisson-1.nvm"
MAGIC = {"coupled": "NV135C01", "muted": "NV135M01"}
PROFILES = tuple(MAGIC)
SHAPE = (1_012_375, 52_044_805)


def generate(root, profile):
    prior = root.parent/"H131"
    files = old.generate(prior, "poisson")
    require(hashes(files) == read(prior/"study.json")["records"]["poisson"]["sources"], "H131 source")
    files["hundred/reentry.rs"] = (Path(__file__).parents[1]/"examples/hundred/reentry.rs").read_text()
    state = change(files["hundred/checkpoint.rs"], 'const MAGIC: &[u8; 8] = b"NV120S01";',
                   f'const MAGIC: &[u8; 8] = b"{MAGIC[profile]}";')
    files["hundred/checkpoint.rs"] = change(state, "head.tick != super::TRANSFER", "head.tick != super::LOCAL_START")
    for name in PROGRAMS:
        src = files[name+".rs"]
        src = change(src, "const TRANSFER: u32", f"""#[path = "hundred/reentry.rs"]
mod reentry;
const LOCAL_START: u32 = {START};
const COUPLED: bool = {str(profile == "coupled").lower()};
const LOCAL_LEARN: bool = {str(name == "balanced").lower()};
const TRANSFER: u32""")
        src = change(src, "    motor: Vec<Neuron>,", """    #[serde(default, skip_serializing_if = "Option::is_none")]
    reentry: Option<reentry::Field>,
    motor: Vec<Neuron>,""")
        src = change(src, "        if h.tick < SWITCH {", """        if h.tick == LOCAL_START && h.reentry.is_none() {
            h.reentry = Some(reentry::Field::new()?);
        } else if h.tick <= LOCAL_START || !h.reentry.as_ref().is_some_and(|f| f.valid()) {
            return Err("invalid association state".into());
        }
        if h.tick < SWITCH {""")
        src = change(src, "        let mut visual_trace = Vec::new();", """        let local = self.h.reentry.as_mut().unwrap();
        let patterns = local.sample(&frame)?;
        let mut fired = [false; P];
        let mut info = Value::Null;
        let mut visual_trace = Vec::new();""")
        src = change(src, "            let batch = Batch {", """            if sub == 0 {
                (fired,info) = local.integrate(&patterns, &copied, at, LOCAL_LEARN, COUPLED)?;
            }
            let relay: [u32; P] = std::array::from_fn(|p|
                u32::from(COUPLED && fired[p] && (1..=8).contains(&sub)));
            let batch = Batch {""")
        src = change(src, "                if arrivals[i] > 0", "                if arrivals[i]+relay[i] > 0")
        src = change(src, ".integrate_input(at, arrivals[i] as f32 * 0.01875)?",
                     ".integrate_input(at, arrivals[i] as f32 * 0.01875 + relay[i] as f32 * 0.65)?")
        src = change(src, 'json!({"current":current', 'json!({"relay":relay,"current":current')
        src = change(src, '"neurons":n+V+2*P,', '"local":info,"neurons":n+V+3*P,')
        files[name+".rs"] = change(src, '"synapses":n*52+P*(COPY+OUT),',
                                   '"synapses":n*52+P*(COPY+OUT)+reentry::CONTACTS,')
    return files


def origin(root):
    prior = root.parent/"H131"
    record = old.verify(prior)
    audit = read(prior/"train/audit.json")
    parent = audit["endpoints"][PARENT]
    require(audit["replayed"] and audit["manifest_sha256"] == journal.fingerprint(prior/"train/meta.json")
            and parent["sha256"] == journal.fingerprint(prior/PARENT) and parent["tick"] == START and
            journal.fingerprint(prior/"tests/journal.jsonl") == read(prior/"tests/meta.json")["hashes"]["journal.jsonl"]
            and read(prior/"tests/audit.json")["replayed"] and
            all(journal.fingerprint(prior/p) == h for p, h in record["artifacts"].items()), "H131 checkpoint")
    return prior, parent


def projection(net):
    out = dict(net, neurons=N+12346, synapses=52_014_848,
               bins=[{k:v for k,v in b.items() if k != "relay"} for b in net["bins"]])
    del out["local"]
    return out


def comparable(path):
    with path.open("rb") as f:
        _, length = struct.unpack("<8sI", f.read(12))
        require(length < 32*2**20, "header")
        header = json.loads(f.read(length))
        header.pop("reentry", None)
        return header, f.read()[:-8]


def check(tmp, prior, profile, samples):
    path = tmp/"screen.ppm"
    peak = 0

    def execute(binary, source, save, first, last):
        nonlocal peak
        guard = budget(tmp, N, sizes(binary), peak)
        with process(binary, N, source, save, expected_tick=START+32*first) as (info, query):
            trace = []
            for r in samples[first:last]:
                journal.restore_frame(prior/"tests", r["sensor"], path)
                trace.append(query(path, r["executed"]))
        require(info["peak"] < guard["reserve"], "resources")
        peak = max(peak, info["peak"])
        return trace

    records = []
    for name in PROGRAMS:
        end, middle, resumed, ref = (tmp/k for k in ("end", "middle", "resumed", "ref"))
        direct = execute(tmp/name, prior/PARENT, end, 0, 4)
        split = execute(tmp/name, prior/PARENT, middle, 0, 3) + execute(tmp/name, middle, resumed, 3, 4)
        digest = journal.fingerprint(end)
        require(all(exact(x, y) for x, y in zip(direct, split, strict=True))
                and digest == journal.fingerprint(resumed), "restart")
        require(all((d["neurons"],d["synapses"]) == SHAPE for d in direct), "dimensions")
        reference = execute(prior/"poisson"/name, prior/PARENT, ref, 0, 4)
        if name == "hold":
            require(all(exact(x, r["net"]) for x,r in zip(reference, samples, strict=True)), "original H131")
        # No local recall is expected before the first learned pattern repeats.
        for x,y in zip(direct, reference, strict=True):
            require(not x["local"]["fired"] and exact(projection(x), y), "baseline discrepancy")
        require(comparable(end) == comparable(ref), "legacy state")
        require((direct[-1]["local"]["contacts"] > 0) == (name == "balanced"), "local learning switch")
        records.append(dict(name=name, end=digest, peak=peak))
        print("verified",profile,name,digest,flush=True)
        for f in (end, middle, resumed, ref):
            f.unlink()
    return records


def build(root):
    memory_limit(100_000_000)
    prior, parent = origin(root)
    require(not (root/"study.json").exists(), "preserve existing study")
    samples = [r for r in journal.entries(prior/"tests") if r["trial"] == 4 and r["slot"] < 4]
    require(len(samples) == 4 and samples[0]["executed"] == parent["last_action"], "origin")
    records, artifacts = {}, {}
    with TemporaryDirectory(dir=root.parent) as work:
        for profile in PROFILES:
            tmp, files = Path(work)/profile, generate(root, profile)
            compile_models(tmp, files)
            dims = sizes(tmp/"balanced")
            require(dims == read(prior/"study.json")["dims"], "changed cell size")
            records[profile] = dict(sources=hashes(files), tests=check(tmp,prior,profile,samples))
            for name in PROGRAMS:
                artifacts[f"{profile}/{name}"] = journal.fingerprint(tmp/name)
        for path in artifacts:
            target = root/path
            require(not target.exists(), "preserve existing binary")
            target.parent.mkdir(exist_ok=True)
            shutil.copy2(Path(work)/path,target)
    shutil.copyfile(prior/PARENT,root/"start.nvm")
    artifacts["start.nvm"] = parent["sha256"]
    journal.store(root/"study.json",dict(study="H135",parent=parent,dims=dims,artifacts=artifacts,records=records,
                  setup=journal.fingerprint(prior/"setup/meta.json"),builder=journal.fingerprint(Path(__file__)),
                  plan=journal.fingerprint(Path(__file__).with_name("H135.md"))))
    verify(root)


def verify(root):
    prior, parent = origin(root)
    data = read(root/"study.json")
    require(data["study"] == "H135" and data["parent"] == parent and
            data["setup"] == journal.fingerprint(prior/"setup/meta.json") and
            data["plan"] == journal.fingerprint(Path(__file__).with_name("H135.md")) and
            data["builder"] == journal.fingerprint(Path(__file__)) and
            set(data["artifacts"]) == {"start.nvm"} | {f"{p}/{n}" for p in PROFILES for n in PROGRAMS}
            and all(journal.fingerprint(root/k) == v for k,v in data["artifacts"].items())
            and all(data["records"][p]["sources"] == hashes(generate(root,p)) for p in PROFILES), "H135 identity")
    return data


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    build(cli.parse_args().archive.resolve())
