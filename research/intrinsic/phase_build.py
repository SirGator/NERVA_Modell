"""H131. Add a native RateSensoryTransducer for changes alongside unchanged brightness.

Only the external screen adapter differs. Preserve all neuron states, including
sensory refractory periods and the previously measured local motor currents.
"""
import argparse
import os
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

from observatory import journal
from .audit import require
from .hundred import budget, process, sizes
from .hundred_audit import exact
from .hundred_controls import change, memory_limit
from .regulate_build import generate as h124
from .route_build import PROGRAMS, compile_models, hashes
from .terminal_audit import N, read

START = 16432
PARENT = "train/states/aligned-1.nvm"
PROFILES = ("poisson", "quarter", "phase", "phase_quarter")
MAGIC = dict(zip(PROFILES, ("NV120S01", "NV131Q01", "NV131F01", "NV131D01"), strict=True))


def generate(root, profile):
    files = h124(root, "fast")
    original = read(root.parent/"H124/study.json")["records"]["fast"]
    require(hashes(files) == original["sources"], "H124 sources")
    deterministic = profile.startswith("phase")
    divisor = 4 if profile.endswith("quarter") else 1
    # Retain exact checksum coverage of both the old and new header.
    state = files["hundred/checkpoint.rs"].replace("NV120S01", MAGIC[profile])
    state = change(state, "fn new(head: &[u8]) -> Self {", """fn new(head: &[u8]) -> Self {
        Self::from_magic(head, MAGIC)
    }

    fn from_magic(head: &[u8], magic: &[u8; 8]) -> Self {""")
    state = change(state, "for &b in MAGIC", "for &b in magic")
    state = change(state, "if &magic != MAGIC || len", 'if (&magic != MAGIC && &magic != b"NV120S01") || len')
    state = change(state, "    let mut sum = Checksum::new(&json);\n    let mut cells", """
    if &magic != MAGIC && head.tick != super::TRANSFER {
        return Err("wrong transfer checkpoint".into());
    }
    let mut sum = Checksum::from_magic(&json, &magic);
    let mut cells""")
    files["hundred/checkpoint.rs"] = state
    for name in PROGRAMS:
        src = files[name+".rs"]
        src = change(src, "const DT: u64", f"""const TRANSFER: u32 = {START};
const REGULAR: bool = {str(deterministic).lower()};
const DT: u64""")
        src = change(src, "63.54697897904241;", f"63.54697897904241 / {divisor}.0;")
        src = change(src, "    poisson: PoissonSensoryTransducer,", """    poisson: PoissonSensoryTransducer,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    phase: Option<nerva::transduction::RateSensoryTransducer>,""")
        src = change(src, "        if h.tick < SWITCH {", """        if h.tick < TRANSFER || h.phase.is_some() != (REGULAR && h.tick > TRANSFER) {
            return Err("wrong phase history".into());
        }
        if h.tick < SWITCH {""")
        src = change(src, "            let mut vision = [0u8; V];", """            if let Some(phase) = self.h.phase.as_mut() {
                // Disjoint channels. Within a channel the original order is retained.
                phase.advance_until(at, &mut incoming)?;
            }
            let mut vision = [0u8; V];""")
        files[name+".rs"] = src
    pool = files["hundred/pool.rs"]
    pool = change(pool, "    for (i, &v) in gray.iter().enumerate() {", """    let switching = REGULAR && h.phase.is_none();
    if switching {
        assert_eq!(h.tick, TRANSFER);
        h.phase = Some(nerva::transduction::RateSensoryTransducer::new());
    }
    for (i, &v) in gray.iter().enumerate() {""")
    pool = change(pool, "            h.poisson.push(ReceptorSignal {", "            let signal = ReceptorSignal {")
    pool = change(pool, "                value,\n            })?;", """                value,
            };
            if p > 0 && let Some(phase) = h.phase.as_mut() {
                if switching {
                    h.poisson.push(ReceptorSignal { value: 0., ..signal })?;
                }
                phase.push(signal)?;
            } else {
                h.poisson.push(signal)?;
            }""")
    files["hundred/pool.rs"] = pool
    return files


def origin(root):
    prior = root.parent/"H128"
    audit = read(prior/"train/audit.json")
    parent = audit["endpoints"][PARENT]
    require(audit["replayed"] and audit["manifest_sha256"] == journal.fingerprint(prior/"train/meta.json")
            and parent["sha256"] == journal.fingerprint(prior/PARENT) and parent["tick"] == START,
            "H128 checkpoint")
    return prior, parent


def exercise(tmp, prior, profile, samples):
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
        end, saved, resumed = (tmp/k for k in ("end", "middle", "resumed"))
        direct = execute(tmp/name, prior/PARENT, end, 0, 3)
        split = execute(tmp/name, prior/PARENT, saved, 0, 1) + execute(tmp/name, saved, resumed, 1, 3)
        digest = journal.fingerprint(end)
        require(all(exact(x, y) for x, y in zip(direct, split, strict=True))
                and digest == journal.fingerprint(resumed), "restart")
        if profile == "poisson":
            reference = execute(prior/"fast"/name, prior/PARENT, tmp/"reference", 0, 3)
            require(all(exact(x, y) for x, y in zip(direct, reference, strict=True))
                    and digest == journal.fingerprint(tmp/"reference"), "disagreement with H128")
            (tmp/"reference").unlink()
            if name == "hold":
                require(all(exact(x, r["net"]) for x, r in zip(direct, samples, strict=True)),
                        "reference trace")
        with end.open("rb") as f:
            require(f.read(8) == MAGIC[profile].encode(), "magic")
        records.append(dict(name=name, end=digest, peak=peak))
        print("verified", profile, name, digest, flush=True)
        for f in (end, saved, resumed):
            f.unlink()
    return records


def build(root, dest):
    memory_limit(100_000_000)
    require(not dest.exists() and not dest.is_relative_to(root), "need a fresh private destination")
    prior, parent = origin(root)
    study = read(prior/"study.json")
    require(all(journal.fingerprint(prior/p) == h for p, h in study["artifacts"].items()) and
            read(prior/"tests/meta.json")["hashes"]["journal.jsonl"] == journal.fingerprint(prior/"tests/journal.jsonl"),
            "H128 identity")
    samples = [r for r in journal.entries(prior/"tests") if r["trial"] == 8 and r["slot"] < 3]
    require(len(samples) == 3 and samples[0]["executed"] == parent["last_action"], "wrong input history")
    dest.mkdir()
    artifacts, records = {}, {}
    for profile in PROFILES:
        with TemporaryDirectory(dir=dest) as work:
            tmp, files = Path(work), generate(root, profile)
            compile_models(tmp, files)
            require(all(sizes(tmp/p) == study["dims"] for p in PROGRAMS), "changed cell size")
            checks = exercise(tmp, prior, profile, samples)
            records[profile] = dict(sources=hashes(files), tests=checks)
            (dest/profile).mkdir()
            for name in PROGRAMS:
                path = f"{profile}/{name}"
                shutil.copy2(tmp/name, dest/path)
                artifacts[path] = journal.fingerprint(dest/path)
    shutil.copyfile(prior/PARENT, dest/"start.nvm")
    artifacts["start.nvm"] = journal.fingerprint(dest/"start.nvm")
    require(artifacts["start.nvm"] == parent["sha256"], "parent copy")
    journal.store(dest/"build.json", dict(study="H131", parent=parent, dims=study["dims"], artifacts=artifacts,
                  records=records, rates=dict.fromkeys(PROFILES, 1), builder=journal.fingerprint(Path(__file__)),
                  plan=journal.fingerprint(Path(__file__).with_name("H131.md"))))


def verify(root):
    prior, parent = origin(root)
    record = read(root/"study.json")
    here = Path(__file__).parent
    require(record["study"] == "H131" and record["parent"] == parent and
            record["builder"] == journal.fingerprint(Path(__file__)) and
            record["plan"] == journal.fingerprint(here/"H131.md") and
            record["setup"] == journal.fingerprint(root/"setup/meta.json") and
            record["training"] == journal.fingerprint(prior/"train/meta.json") and
            record["artifacts"]["start.nvm"] == parent["sha256"] and
            record["rates"] == dict.fromkeys(PROFILES, 1) and
            all(journal.fingerprint(root/p) == h for p, h in record["artifacts"].items()), "H131 identity")
    return record


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("dest", type=Path)
    args = cli.parse_args()
    build(args.archive.resolve(), args.dest.resolve())
