"""H145. Replace the short rectangular projection with a local decaying current."""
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
from .long_audit import checked_lines
from .long_build import PROGRAMS, compile_models, hashes
from .terminal_audit import N, read
from . import drive_build, trace_study, tail_motor

START = drive_build.START
MAGIC = {"slow": "NV145S01", "open": "NV145O01", "charge": "NV145Q01"}
ARMS = ("slow", "quiet", "open", "charge")
SHAPE = (1_012_375, 52_044_631)


def profile(arm):
    require(arm in ARMS, "unknown arm")
    return "slow" if arm == "quiet" else arm


def program(arm):
    return profile(arm)+"/hold"


def generate(root, name):
    """Reuse the H139 input pathways, homeostasis and motor decoder verbatim."""
    files = drive_build.generate(root.parent/"H136", "damped")
    require(hashes(files) == read(root.parent/"H139/study.json")["records"]["damped"]["sources"],
            "incompatible reference")
    # Old format is only valid for a cold transition at the exact study origin.
    state = change(files["hundred/checkpoint.rs"], 'b"NV135C01"', f'b"{MAGIC[name]}"')
    state = change(state, '&& &magic != b"NV120S01"', '&& &magic != b"NV135C01"')
    files["hundred/checkpoint.rs"] = change(state, "if &magic != MAGIC && head.tick != super::LOCAL_START {",
        f"""if (&magic != MAGIC && (head.tick != {START} || !head.tail.is_empty()))
        || (&magic == MAGIC && (head.tick <= {START} || head.tail.len() != super::P
        || head.tail.iter().any(|&v| v > 65_536))) {{""")
    # One dynamic contact and one local inhibitory input per port in place of
    # eight fixed delays. The inhibitory input is silent in the open control.
    files["hundred/reentry.rs"] = change(files["hundred/reentry.rs"], "P * (D + 1 + 8)", "P * (D + 1 + 2)")
    for stem in PROGRAMS:
        code = files[stem+".rs"]
        code = change(code, "    motor: Vec<Neuron>,", """    #[serde(default)]
    tail: Vec<u32>,
    motor: Vec<Neuron>,""")
        code = change(code, "        if h.tick < SWITCH {", """        if h.tail.is_empty() {
            h.tail = vec![0; P];
        }
        if h.tick < SWITCH {""")
        code = change(code, """            let relay: [u32; P] = std::array::from_fn(|p|
                u32::from(COUPLED && fired[p] && (1..=8).contains(&sub)));""",
        """            let relay: [u32; P] = std::array::from_fn(|p| {
                let active = if INHIBIT && copied[p] { 0 } else { self.h.tail[p] };
                self.h.tail[p] = if fired[p] && sub == 0 { 65_536 } else { active * 63 / 64 };
                active
            });""")
        code = change(code, "const COUPLED: bool = true;", f"""const COUPLED: bool = true;
const INHIBIT: bool = {str(name != 'open').lower()};
const WEIGHT: f32 = {'0.08125' if name == 'charge' else '0.65'} / 65_536.0;""")
        files[stem+".rs"] = change(code, "relay[i] as f32 * 0.65", "relay[i] as f32 * WEIGHT")
    return files


def origin(root):
    src = root.parent/"H141"
    prior = trace_study.verify(src)
    record = read(src/"tests/audit.json")
    require(record["replayed"] and record["manifest_sha256"] == journal.fingerprint(src/"tests/meta.json")
            and read(src/"tests/meta.json")["setup"] == journal.fingerprint(src.parent/"H136/setup/meta.json"),
            "source study")
    return src, prior, record["manifest_sha256"]


def compare(net, reference):
    """Only motor spikes, relay levels, total contact count and choice may change."""
    bins = [dict(b, motor=q["motor"], relay=q["relay"])
            for b,q in zip(reference["bins"], net["bins"], strict=True)]
    require((net["neurons"],net["synapses"]) == SHAPE and exact(net, dict(reference,
            bins=bins, keys=net["keys"], motor=net["motor"], synapses=SHAPE[1])), "upstream changed")


def check(tmp, src, rows, name):
    def execute(old, save, first, last):
        limit = budget(tmp, N, sizes(tmp/"hold"), 0)
        trace = []
        path = tmp/"screen.ppm"
        with process(tmp/"hold", N, old, save, expected_tick=START+32*first) as (info, query):
            for r in rows[first:last]:
                journal.restore_frame(src/"tests", r["sensor"], path)
                trace.append(query(path, r["executed"]))
        require(info["peak"] < limit["reserve"], "resources")
        return trace

    mid, end, restart = (tmp/k for k in ("mid", "end", "restart"))
    direct = execute(src/"start.nvm", end, 0, 4)
    split = execute(src/"start.nvm", mid, 0, 2)+execute(mid, restart, 2, 4)
    require(all(exact(x,y) for x,y in zip(direct, split, strict=True))
            and journal.fingerprint(end) == journal.fingerprint(restart), "restart")
    expected = [40209 if i in rows[1]["net"]["local"]["fired"] else 0 for i in range(29)]
    require(any(expected) and tail_motor.header(mid, journal.fingerprint(mid))["tail"] == expected,
            "nonzero synaptic state")
    for x, r in zip(direct, rows, strict=True):
        compare(x, r["net"])
    print("verified", name, journal.fingerprint(end), flush=True)
    return journal.fingerprint(end)


def build(root):
    memory_limit(100_000_000)
    require(not (root/"study.json").exists(), "preserve study")
    src, prior, digest = origin(root)
    rows = checked_lines(src/"tests/journal.jsonl", read(src/"tests/meta.json")["hashes"]["journal.jsonl"],
                         keep=lambda i: i//6 == 22 and i%6 < 4)
    require(len(rows) == 4 and rows[0]["cue"] == ["w"], "reference trial")
    records, artifacts = {}, {}
    with TemporaryDirectory(dir=root.parent) as work:
        for name in MAGIC:
            tmp, files = Path(work)/name, generate(root, name)
            compile_models(tmp, files)
            records[name] = dict(sources=hashes(files), restart=check(tmp, src, rows, name))
            artifacts[program(name)] = journal.fingerprint(tmp/"hold")
        for file in artifacts:
            target = root/file
            target.parent.mkdir(exist_ok=True)
            require(not target.exists(), "preserve binary")
            shutil.copy2(Path(work)/file, target)
    shutil.copyfile(src/"start.nvm", root/"start.nvm")
    artifacts["start.nvm"] = prior["parent"]["sha256"]
    journal.store(root/"study.json", dict(study="H145", parent=prior["parent"], artifacts=artifacts, records=records,
                  reference=digest, gain=prior["gain"], dims=sizes(root/program("slow")),
                  builder=journal.fingerprint(Path(__file__)),
                  plan=journal.fingerprint(Path(__file__).with_name("H145.md"))))
    verify(root)


def verify(root):
    _, prior, digest = origin(root)
    data = read(root/"study.json")
    require(data["study"] == "H145" and data["parent"] == prior["parent"] and data["reference"] == digest
            and data["artifacts"]["start.nvm"] == prior["parent"]["sha256"] and data["gain"] == prior["gain"]
            and data["plan"] == journal.fingerprint(Path(__file__).with_name("H145.md"))
            and data["builder"] == journal.fingerprint(Path(__file__))
            and set(data["artifacts"]) == {"start.nvm"} | {program(a) for a in MAGIC}
            and all(journal.fingerprint(root/k) == v for k, v in data["artifacts"].items())
            and all(data["records"][p]["sources"] == hashes(generate(root, p)) for p in MAGIC),
            "H145 source or archive")
    return data


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    build(cli.parse_args().archive.resolve())
