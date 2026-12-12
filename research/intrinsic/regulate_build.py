"""H124. Give the same H120 network its native, local motor maintenance clock."""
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
from .route_build import PROGRAMS, compile_models, generate as h120, hashes
from .terminal_audit import N, read

RATES = {"baseline": None, "medium": 0.1, "fast": 1.0}
START = 4144
PARENT = "train/states/shift-1.nvm"


def generate(root, profile):
    src = root.parent/"H120"
    files = h120(src, "shift")
    require(hashes(files) == read(src/"study.json")["records"]["shift"]["sources"], "H120 sources")
    for name in PROGRAMS:
        rate = RATES[profile] if name == "balanced" else None
        text = files[name+".rs"]
        text = change(text, "struct Network {", f"""
const SWITCH: u32 = {START};
const LOCAL_RATE: f32 = {rate or 0.0}f32;
struct Network {{
    regulation: nerva::learning::LocalHomeostasis,""")
        text = change(text, "        let (h, cells) = checkpoint::load(&load", "        let (mut h, cells) = checkpoint::load(&load")
        text = change(text, "        let previous = cells", """        if h.tick < SWITCH {
            return Err("requires H120 practice history".into());
        }
        let config = nerva::config::HomeostasisConfig {
            enabled: LOCAL_RATE > 0.,
            intrinsic_adjustment_rate: LOCAL_RATE,
            min_intrinsic_current: -25.,
            max_intrinsic_current: 25.,
            ..Default::default()
        };
        config.validate()?;
        assert_eq!(config.update_interval_us, 10 * DT);
        let regulation = nerva::learning::LocalHomeostasis::new(&config);
        if h.tick == SWITCH && config.enabled {
            for cell in &mut h.motor {
                cell.reset_homeostasis_time_anchor(SimTime(u64::from(h.tick)*DT))?;
            }
        }
        let previous = cells""")
        text = change(text, "            kernel: Kernel::new()?,", "            regulation,\n            kernel: Kernel::new()?,")
        text = change(text, "            let fan: [u64; 3] =", """            if self.regulation.is_enabled() && (tick - SWITCH).is_multiple_of(10) {
                for cell in &mut self.h.motor {
                    self.regulation.maintain(cell, at).map_err(|nerva::learning::HomeostasisError::Neuron(e)| e)?;
                    assert!(cell.predicted_intrinsic_spike_at(at).is_none());
                }
            }
            let current: [f32; P] = std::array::from_fn(|i| self.h.motor[i].intrinsic_current());
            let fan: [u64; 3] =""")
        files[name+".rs"] = change(text, 'json!({"planes":planes', 'json!({"current":current,"planes":planes')
    return files


def verify(tmp, old, parent, profile, samples):
    path = tmp/"screen.ppm"
    records = []
    peak = 0

    def execute(binary, source, save, first, last):
        nonlocal peak
        guard = budget(tmp, N, sizes(binary), peak)
        with process(binary, N, source, save, expected_tick=START+32*first) as (info, query):
            trace = []
            for r in samples[first:last]:
                journal.restore_frame(old/"train", r["sensor"], path)
                trace.append(query(path, r["executed"]))
        require(info["peak"] < guard["reserve"], "resources")
        peak = max(peak, info["peak"])
        return trace

    for name in PROGRAMS:
        end, saved, resumed, reference = (tmp/k for k in ("end", "middle", "resumed", "reference"))
        full = execute(tmp/name, parent, end, 0, 3)
        split = execute(tmp/name, parent, saved, 0, 1) + execute(tmp/name, saved, resumed, 1, 3)
        require(all(exact(x, y) for x, y in zip(full, split, strict=True))
                and journal.fingerprint(end) == journal.fingerprint(resumed), "restart")
        original = execute(old/"shift"/name, parent, reference, 0, 3)
        active = name == "balanced" and profile != "baseline"
        for tick, b in enumerate((b for w in full for b in w["bins"]), 1):
            amps = b.pop("current")
            require(len(amps) == 29 and all(-25 <= x <= 25 for x in amps) and
                    (active and tick >= 10 or not any(amps)), "maintenance schedule")
            if tick == 10 and active:
                require(any(amps), "inert controller")
        # No pre-update difference. In inactive mode compare every field and the payload.
        for j in range(10):
            a, b = full[0]["bins"][j], original[0]["bins"][j]
            require(dict(a, us=0) == dict(b, us=0), "premature response")
        if not active:
            require(all(exact(x, y) for x, y in zip(full, original, strict=True)) and
                    journal.fingerprint(end) == journal.fingerprint(reference), "H120 discrepancy")
        digest = journal.fingerprint(end)
        records.append(dict(name=name, end=digest, peak=peak))
        print("verified", profile, name, digest, flush=True)
        for f in (end, saved, resumed, reference):
            f.unlink()
    return records


def build(root):
    os.umask(0o077)
    memory_limit(100_000_000)
    require(not any(root.iterdir()), "need an empty directory")
    old = root.parent/"H120"
    study = read(old/"study.json")
    audit = read(old/"train/audit.json")
    prior = audit["endpoints"][PARENT]
    parent = old/PARENT
    require(audit["replayed"] and prior["sha256"] == journal.fingerprint(parent) and
            prior["tick"] == START and audit["manifest_sha256"] == journal.fingerprint(old/"train/meta.json") and
            read(old/"train/meta.json")["hashes"]["journal.jsonl"] == journal.fingerprint(old/"train/journal.jsonl"),
            "parent study")
    samples = [r for r in journal.entries(old/"train") if r["i"] in (128, 129, 130)]
    artifacts, records = {}, {}
    with TemporaryDirectory(dir=root.parent) as work:
        for profile in RATES:
            tmp, files = Path(work)/profile, generate(root, profile)
            compile_models(tmp, files)
            dims = sizes(tmp/"balanced")
            require(dims == study["dims"], "changed cell size")
            checks = verify(tmp, old, parent, profile, samples)
            records[profile] = dict(sources=hashes(files), tests=checks)
            for name in PROGRAMS:
                artifacts[f"{profile}/{name}"] = journal.fingerprint(tmp/name)
        for k in artifacts:
            dest = root/k
            dest.parent.mkdir(exist_ok=True)
            shutil.copy2(Path(work)/k, dest)
    shutil.copyfile(parent, root/"start.nvm")
    artifacts["start.nvm"] = journal.fingerprint(root/"start.nvm")
    require(artifacts["start.nvm"] == prior["sha256"], "copy of original state")
    journal.store(root/"study.json", dict(study="H124", dims=dims, artifacts=artifacts, records=records,
                  rates=RATES, parent=prior, reference=journal.fingerprint(old/"study.json"),
                  training=audit["manifest_sha256"], builder=journal.fingerprint(Path(__file__)),
                  plan=journal.fingerprint(Path(__file__).with_name("H124.md"))))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    build(cli.parse_args().archive.resolve())
