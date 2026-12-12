"""H120. Redistribute a physical feedback pulse without changing the retina."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

import numpy as np

from observatory import journal
from .audit import require
from .hundred import budget, process, sizes
from .hundred_audit import exact
from .hundred_controls import change, memory_limit
from .long_build import PROGRAMS, between, compile_models, hashes
from .pool_build import generate as h114
from .pool_coverage import P, PORTS, wiring
from .terminal_audit import N, read

PROFILES = {"random": ("random", 0.45), "shift": ("shifted", 0.45), "strong": ("shifted", 0.9)}
MAGIC = {"random": "NV120R01", "shift": "NV120S01", "strong": "NV120H01"}
PINS = {"random": "d53f6d752a30a2e60f548d4c92eefec961a1d154d07c6011044cbb2459f7176a",
        "shifted": "bedcb4ffdd5a7ef7d9fef756ac9929a5419f7ab8c6390a4ca83b438d9a1e01e0"}


def panel(root, profile):
    src = root.parent/"setup-H116"
    ref = read(src/"coverage.json")
    name, gain = PROFILES[profile]
    path = src/(name+".bin")
    require(ref["ports"] == list(PORTS) and journal.fingerprint(path) == PINS[name], "panel hash")
    ids = np.fromfile(path, dtype="<u4").reshape(P, 256)
    require(np.unique(ids).size == P*256 and ids.max() < N and
            wiring(ids, name)[1] == ref["coverage"][name], "panel integrity")
    return ids, gain


def generate(root, profile):
    old = root.parent/"H114"
    files = h114(old, "mixed")
    require(hashes(files) == read(old/"study.json")["records"]["mixed"]["sources"], "H114 source")
    ids, gain = panel(root, profile)
    files["hundred/checkpoint.rs"] = files["hundred/checkpoint.rs"].replace("NV114M01", MAGIC[profile])
    route = (f"const COPY_GAIN: f32 = {gain}f32;\n"
             f"const RECEIVERS: [[usize; COPY]; P] = {journal.compact(ids.tolist())};\n") + """
// Index zero denotes no copy port. Each target has at most one owner.
static OWNER: [u8; N] = {
    let mut index = [0; N];
    let mut port = 0;
    while port < P {
        let mut j = 0;
        while j < COPY {
            let i = RECEIVERS[port][j];
            assert!(index[i] == 0);
            index[i] = (port + 1) as u8;
            j += 1;
        }
        port += 1;
    }
    index
};

"""
    for name in PROGRAMS:
        src = files[name+".rs"]
        src = change(src, "const COPY: usize = 128;", "const COPY: usize = 256;")
        src = between(src, "// Preserve every existing A", "fn feedback(", route)
        src = change(src, "if j < P * COPY / AREAS && b.copy[copy_port(j)] {", """let owner = OWNER[i] as usize;
        if owner != 0 && b.copy[owner - 1] {""")
        src = change(src, "pos += f64::from(0.9f32);", "pos += f64::from(COPY_GAIN);")
        src = between(src, "        let mut counts = [0; P];", '        assert!(feedback(&["xx"',
                      """        let mut direct = vec![0u8; N];
        for (port, row) in RECEIVERS.iter().enumerate() {
            let mut buckets = [0; AREAS];
            for &i in row {
                assert!(ids.insert(i));
                buckets[i / (N / AREAS)] += 1;
                direct[i] = (port + 1) as u8;
            }
            assert_eq!(buckets, [32; AREAS]);
        }
        assert_eq!(direct.as_slice(), OWNER.as_slice());
""")
        files[name+".rs"] = src
    return files


def verify(tmp, old, baseline):
    start = tmp/"start.nvm"
    # Exclude only the version tag and trailing checksum. Compare the entire
    # serialized dynamic payload, including sensory, motor and generator state.
    require(start.read_bytes()[8:-8] == (old/"mixed/start.nvm").read_bytes()[8:-8], "new initial state")
    checks = []
    for name in PROGRAMS:
        rows = [r for r in baseline if r["arm"] == ("mixed" if name == "balanced" else "frozen")]
        require(len(rows) == 8 and all(not r["executed"] for r in rows[:7]) and
                rows[7]["executed"] == rows[6]["sent"] != [], "need first actual copy")
        target, middle, resumed = (tmp/k for k in ("end.nvm", "mid.nvm", "after.nvm"))
        path = tmp/"input.ppm"
        peak, trace = 0, []
        for lo, hi, before, dest in ((0, 8, start, target), (0, 7, start, middle), (7, 8, middle, resumed)):
            guard = budget(tmp, N, sizes(tmp/name), peak)
            with process(tmp/name, N, before, dest, expected_tick=48+32*lo) as (info, query):
                for i in range(lo, hi):
                    journal.restore_frame(old/"train", rows[i]["sensor"], path)
                    net = query(path, rows[i]["executed"])
                    require(net["synapses"] == 52_014_848, "feedback count")
                    if hi == 8 and not lo:
                        if i < 7:
                            require(exact(net, dict(rows[i]["net"], synapses=net["synapses"])), "premature change")
                        trace.append(net)
                    else:
                        require(exact(net, trace[i]), "restart changed response")
            require(info["peak"] < guard["reserve"], "resources")
            peak = max(peak, info["peak"])
        digest = journal.fingerprint(target)
        require(digest == journal.fingerprint(resumed), "restart state")
        checks.append(dict(binary=name, peak=peak, end=digest))
        for path in (target, middle, resumed):
            path.unlink()
        print("verified", tmp.name, name, digest, flush=True)
    return checks


def build(root):
    os.umask(0o077)
    memory_limit(100_000_000)
    require(not (root/"study.json").exists(), "preserve existing study")
    old, parent = root.parent/"H114", root.parent/"H108/start.nvm"
    study = read(old/"study.json")
    audit = read(old/"train/audit.json")
    require(study["parent"] == journal.fingerprint(parent) and
            journal.fingerprint(old/"mixed/start.nvm") == study["artifacts"]["mixed/start.nvm"] and
            audit["replayed"] and audit["manifest_sha256"] == journal.fingerprint(old/"train/meta.json") and
            read(old/"train/meta.json")["hashes"]["journal.jsonl"] == journal.fingerprint(old/"train/journal.jsonl"),
            "H114 provenance")
    baseline = [r for r in journal.entries(old/"train") if r["i"] in (*range(256, 264), *range(384, 392))]
    artifacts, records = {}, {}
    with TemporaryDirectory(dir=root.parent) as work:
        for profile in PROFILES:
            tmp, files = Path(work)/profile, generate(root, profile)
            compile_models(tmp, files)
            dims = sizes(tmp/"balanced")
            require(dims == study["dims"], "changed cell size")
            guard = budget(root, N, dims, 0)
            subprocess.run([tmp/"balanced", "--extend", parent, tmp/"start.nvm"], check=True)
            checks = verify(tmp, old, baseline)
            records[profile] = dict(sources=hashes(files), guard=guard, tests=checks)
            for name in (*PROGRAMS, "start.nvm"):
                artifacts[f"{profile}/{name}"] = journal.fingerprint(tmp/name)
        for k in artifacts:
            dest = root/k
            require(not dest.exists(), "preserve prior program")
            dest.parent.mkdir(exist_ok=True)
            shutil.copy2(Path(work)/k, dest)
    journal.store(root/"study.json", dict(study="H120", magic=MAGIC, dims=dims, artifacts=artifacts, records=records,
                  profiles=PROFILES, panels=PINS, parent=journal.fingerprint(parent),
                  reference=journal.fingerprint(old/"study.json"), builder=journal.fingerprint(Path(__file__)),
                  plan=journal.fingerprint(Path(__file__).with_name("H120.md"))))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    build(cli.parse_args().archive.resolve())
