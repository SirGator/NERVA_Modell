"""H108. Install H107 table 3 in a private H105 build and verify it offline.

python3 -B -m intrinsic.long_build H108
The sibling directories H103, H105 and setup-H107 must contain the audited
archives. The replay uses the original H105 echoes, never its new choices.
"""
import argparse
from hashlib import sha256
from itertools import islice
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
from tempfile import TemporaryDirectory

import numpy as np

from observatory import journal
from . import hundred, hundred_audit, terminal_balance, terminal_build, terminal_panels
from .audit import require
from .hundred_controls import ROOT, change, memory_limit
from .terminal_audit import PORTS, read
from .terminal_build import N, between

MAGIC = "NV108B01"
CONTACTS = "f6e973e47395fa95f61e941cc3dcb940e8d740a1ef9c7ea2cd043a35968415eb"
PROGRAMS = ("balanced", "hold")


def hashes(files):
    return {k: sha256(v.encode()).hexdigest() for k, v in files.items()}


def generate(root):
    """Reconstruct H105, changing only motor sources and checkpoint identity."""
    previous = read(root.parent/"H105/study.json")
    files = terminal_build.generate(read(root.parent/"H103/study.json"))
    require(previous["study"] == "H105" and previous["magic"] == "NV105K01"
            and hashes(files) == previous["sources"], "different H105 source")
    folder = root.parent/"setup-H107"
    plan = read(folder/"summary.json")
    raw = (folder/"contacts.bin").read_bytes()
    require(plan["ports"] == list(PORTS) and sha256(raw).hexdigest() == plan["sha256"] == CONTACTS,
            "expected original H107 contacts")
    tables = np.frombuffer(raw, dtype="<u4").reshape(terminal_balance.SHAPE)
    terminal_balance.validate(tables)
    require(np.array_equal(terminal_balance.tables()[3], tables[3]), "table 3 is not reproducible")
    sources = "const CONTACTS: [[usize; OUT]; P] = " + journal.compact(tables[3].tolist()) + """;
fn motor_sources(n: usize, k: usize) -> impl Iterator<Item = usize> {
    assert_eq!(n, N);
    CONTACTS[k].iter().copied()
}

"""
    files["hundred/legacy.rs"] = files["hundred/checkpoint.rs"]
    files["hundred/checkpoint.rs"] = files["hundred/legacy.rs"].replace("NV105K01", MAGIC)
    for old, new in zip(("keys", "fixed"), PROGRAMS, strict=True):
        source = between(files.pop(old+".rs"), "fn motor_sources(", "// Preserve every", sources)
        source = between(source, "    let (mut h, cells) = legacy::", "#[cfg(test)]", """    let (h, cells) = legacy::load(path, N, 71)?;
    if h.tick != 48 || h.motor.len() != P || h.copies.len() != P || h.sensory.len() != V {
        return Err("wrong H105 start".into());
    }
    checkpoint::save(dest, &h, &cells)?;
    let (new, loaded) = checkpoint::load(dest, N, 71)?;
    if loaded != cells || serde_json::to_value(&h)? != serde_json::to_value(&new)? {
        return Err("migration changed state".into());
    }
    Ok(())
}

""")
        source = change(source, "            for index in motor_sources(N, k) {", """            for (c, index) in motor_sources(N, k).enumerate() {
                assert_eq!(code(index, 71) as u8 as usize, c);
                assert_eq!(index / (N / AREAS), c / 32);""")
        files[new+".rs"] = source.replace("wrong H105 population", "wrong H108 population")
    return files


def compile_models(tmp, files):
    dest = tmp/"examples"
    (dest/"hundred").mkdir(parents=True)
    for name, text in files.items():
        (dest/name).write_text(text)
    shutil.copyfile(ROOT/"Cargo.lock", tmp/"Cargo.lock")
    manifest = (ROOT/"Cargo.toml").read_text()
    for path in ("../../NERVA", "../Modell", "../nerva-qemu"):
        manifest = change(manifest, json.dumps(path), json.dumps(str((ROOT/path).resolve()), ensure_ascii=False))
    (tmp/"Cargo.toml").write_text(manifest)
    target = Path(os.environ.get("CARGO_TARGET_DIR", tmp/"target")).resolve()
    for task in ("test", "build"):
        command = ["cargo", task, "--offline", "--release", "--locked", "-j1",
                   "--example", "balanced", "--example", "hold"]
        subprocess.run(command, env={**os.environ, "CARGO_TARGET_DIR": str(target)}, cwd=tmp, check=True)
    for name in PROGRAMS:
        shutil.copy2(target/"release/examples"/name, tmp/name)


def state(path):
    with path.open("rb") as f:
        magic, length = struct.unpack("<8sI", f.read(12))
        require(length <= 16*1024**2 and path.stat().st_size == 20+length+44*N, "state layout")
        head = f.read(length)
    cells = np.memmap(path, dtype="<u4", mode="r", offset=12+length, shape=(N, 11))
    return magic.decode(), head, cells


def equivalent(original, new, *, migration=False):
    old_magic, old_header, old_cells = state(original)
    magic, header, cells = state(new)
    require(old_magic == "NV105K01" and magic == MAGIC and np.array_equal(old_cells, cells),
            "different core bytes or state format")
    before, after = json.loads(old_header), json.loads(header)
    if migration:
        require(old_header == header and before["tick"] == 48, "lossy H105 migration")
    else:
        before.pop("motor")
        after.pop("motor")
    require(before == after, "state difference outside motor pairings")


def expected(row, observed):
    require(observed["i"] == row["i"] and len(observed["panels"]) == 32, "wrong H107 window")
    bins = []
    for old, panels in zip(row["net"]["bins"], observed["panels"], strict=True):
        require(len(panels) == 116 and panels[:29] == list(map(list, zip(old["motor_arrivals"], old["motor"]))),
                "H107 identity control")
        counts, fired = zip(*panels[87:], strict=True)
        bins.append(dict(old, motor_arrivals=list(counts), motor=list(fired)))
    panel = terminal_panels.panel(observed["panels"], 3)
    return dict(row["net"], bins=bins, keys=panel["sent"], motor=panel["spikes"]), panel


def verify(root, tmp, dims):
    h105 = root.parent/"H105"
    h107 = root.parent/"setup-H107"
    train = h105/"train"
    meta = read(train/"meta.json")
    audit = read(train/"audit.json")
    reference = read(h107/"results.json")
    require(audit["replayed"] and audit["manifest_sha256"] == journal.fingerprint(train/"meta.json")
            and meta["hashes"]["journal.jsonl"] == journal.fingerprint(train/"journal.jsonl")
            and reference["contacts"] == CONTACTS and reference["state"] == meta["runs"][1]["after"]
            and meta["runs"][0]["before"] == journal.fingerprint(h105/"start.nvm"), "reference archive")
    observed = hundred_audit.lines(h107/"observed.jsonl")
    with (train/"journal.jsonl").open() as f:
        rows = list(map(json.loads, islice(f, 192)))
    require(len(rows) == len(observed) == 192, "expected all 192 free windows")
    screen = tmp/"input.ppm"
    previous, echo, peak = tmp/"start.nvm", [], 0
    records, states = [], []
    for part in range(2):
        target = tmp/f"part{part}.nvm"
        guard = hundred.budget(tmp, N, dims, peak)
        with hundred.process(tmp/"balanced", N, previous, target, expected_tick=48+3072*part) as (info, query):
            for i in range(96*part, 96*(part+1)):
                row = rows[i]
                require(row["i"] == i and row["arm"] == "free" and row["executed"] == echo
                        and row["sent"] == row["net"]["keys"], "recorded feedback")
                journal.restore_frame(train, row["sensor"], screen)
                wanted, panel = expected(row, observed[i])
                require(hundred_audit.exact(query(screen, echo), wanted), f"panel or core mismatch at {i}")
                records.append(panel)
                echo = row["sent"]
        peak = max(peak, info["peak"])
        require(peak < guard["reserve"], "unexpected memory use")
        original = train/f"states/free-{part}.nvm"
        require(journal.fingerprint(original) == meta["runs"][part]["after"], "original checkpoint")
        equivalent(original, target)
        previous = target
        states.append(journal.fingerprint(target))
        print(f"Verified H107 table 3 and core through window {len(records)}", flush=True)
    summary = terminal_panels.summary(records)
    require(summary == reference["panels"][3], "different H107 choices")
    # One independent frozen continuation from the same start, without advancing the experiment.
    journal.restore_frame(train, rows[0]["sensor"], screen)
    held = tmp/"held.nvm"
    hundred.budget(tmp, N, dims, peak)
    with hundred.process(tmp/"hold", N, tmp/"start.nvm", held, expected_tick=48) as (_, query):
        first = query(screen, [])
        require(all(b["increase"] == b["decrease"] == b["movement"] == 0 for b in first["bins"]),
                "held weights reported changes")
    require(np.array_equal(state(tmp/"start.nvm")[2][:, 6:10], state(held)[2][:, 6:10]), "weights moved")
    return dict(windows=len(records), ticks=32*len(records), ports=len(PORTS), panel=summary,
                core_bytes_per_checkpoint=44*N, balanced_states=states, peak=peak, held_ticks=32,
                observed=journal.fingerprint(h107/"observed.jsonl"), journal=meta["hashes"]["journal.jsonl"])


def build(root):
    os.umask(0o077)
    memory_limit(100_000_000)
    root.mkdir(exist_ok=True, parents=True)
    names = (*PROGRAMS, "start.nvm")
    require(not any((root/k).exists() for k in (*names, "study.json")), "existing H108 build")
    files = generate(root)
    parent = root.parent/"H105/start.nvm"
    digest = journal.fingerprint(parent)
    require(digest == read(parent.parent/"study.json")["artifacts"]["start.nvm"], "H105 start")
    with TemporaryDirectory(dir=root.parent) as work:
        tmp = Path(work)
        compile_models(tmp, files)
        dims = hundred.sizes(tmp/"balanced")
        require(dims == hundred.sizes(tmp/"hold"), "inconsistent layouts")
        hundred.budget(tmp, N, dims, 0)
        subprocess.run([tmp/"balanced", "--extend", parent, tmp/"start.nvm"], check=True)
        equivalent(parent, tmp/"start.nvm", migration=True)
        result = verify(root, tmp, dims)
        for name in names:
            os.link(tmp/name, root/name)
        journal.store(root/"study.json", dict(study="H108", magic=MAGIC, dims=dims, parent=digest,
                      contacts=CONTACTS, table=3, builder=journal.fingerprint(Path(__file__)),
                      artifacts={k: journal.fingerprint(root/k) for k in names},
                      sources=hashes(files), verification=result))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    build(cli.parse_args().root.resolve())
