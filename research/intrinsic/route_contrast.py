"""H122. Offline comparison of one physical copy, its absence and spatial rotation."""
import argparse
from contextlib import contextmanager
import os
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

from observatory import journal
from .audit import require
from .hundred import process, sizes, budget
from .hundred_audit import exact
from .hundred_controls import change, memory_limit
from .long_audit import checked_lines
from .route_build import PROFILES, compile_models, generate, hashes
from .terminal_audit import N, PORTS, read

MODES = ("reference", "omit", "rotate")
VARIABLE = "NERVA_OFFLINE_COPY"


def instrument(root, profile, study):
    files = generate(root, profile)
    require(hashes(files) == study["records"][profile]["sources"], "H120 sources")
    name = "hold.rs"
    src = change(files[name], "struct Network {", """struct Network {
    after_preview: u32,
    mode: String,
    used: bool,""")
    src = change(src, "            kernel: Kernel::new()?,", """            kernel: Kernel::new()?,
            after_preview: h.tick + STEPS,
            mode: std::env::var("NERVA_OFFLINE_COPY")?,
            used: false,""")
    # Read h.tick before moving h into the network.
    src = change(src, "            h,\n            kernel: Kernel::new()?,", "            kernel: Kernel::new()?,")
    src = change(src, "            used: false,", "            used: false,\n            h,")
    src = change(src, "            let batch = Batch {", """            let mut delivery = copied;
            if tick > self.after_preview && !self.used {
                if let Some(port) = copied.iter().position(|&x| x) {
                    self.used = true;
                    match self.mode.as_str() {
                        "reference" => (),
                        "omit" => delivery.fill(false),
                        "rotate" => {
                            delivery[port] = false;
                            delivery[(port + 1) % P] = true;
                        }
                        _ => return Err("unsupported offline variant".into()),
                    }
                }
            }
            let batch = Batch {""")
    src = change(src, "                copy: copied,", "                copy: delivery,")
    files[name] = change(src, '"copy":copied,', '"delivery":delivery,"copy":copied,')
    return files


def build(root, dest):
    memory_limit(100_000_000)
    require(not dest.exists(), "preserve program directory")
    study = read(root/"study.json")
    records = {}
    with TemporaryDirectory(dir=dest.parent) as work:
        for p in PROFILES:
            tmp, files = Path(work)/p, instrument(root, p, study)
            compile_models(tmp, files)
            require(sizes(tmp/"hold") == study["dims"], "changed dimensions")
            records[p] = dict(sources=hashes(files), program=journal.fingerprint(tmp/"hold"))
        dest.mkdir()
        for p in PROFILES:
            shutil.copy2(Path(work)/p/"hold", dest/p)
    journal.store(dest/"study.json", dict(records=records, parent=journal.fingerprint(root/"study.json"),
                  plan=journal.fingerprint(Path(__file__).with_name("H122.md")),
                  script=journal.fingerprint(Path(__file__))))


@contextmanager
def mode(name):
    require(name in MODES and VARIABLE not in os.environ, "ambiguous test branch")
    os.environ[VARIABLE] = name
    try:
        yield
    finally:
        del os.environ[VARIABLE]


def trial(root, run, rows, binary, variant, tmp, peak):
    initial = root/run["old"]
    require(journal.fingerprint(initial) == run["before"] and len(rows) == run["count"] == 9
            and rows[0]["role"] == "preview" and not rows[0]["sent"], "unexpected preview")
    end = tmp/"after.nvm"
    guard = budget(root, N, sizes(binary), peak)
    first = next((i for i in range(1, 9) if rows[i]["executed"]), None)
    if first is not None:
        require(first >= 2 and rows[first-1]["sent"] == rows[first]["executed"], "absent own feedback")
    result = dict(arm=run["arm"], part=run["part"], variant=variant, task=rows[1]["task"], first=run["first"],
                  source=None if first is None else rows[first]["executed"][0],
                  own_window=None if first is None else first-1, change=None, outputs=[], onset={})
    with mode(variant), process(binary, N, initial, end, expected_tick=run["tick"]) as (info, query):
        for slot, r in enumerate(rows):
            require(r["slot"] == slot and r["i"] == run["first"]+slot, "wrong window")
            path = tmp/"input.ppm"
            journal.restore_frame(root/"tests", r["sensor"], path)
            a, b = r["net"], query(path, r["executed"])
            require(a["visual_trace"] == b["visual_trace"], "different retina")
            for t, (ref, alt) in enumerate(zip(a["bins"], b["bins"], strict=True)):
                original = ref["copy"]
                require(original == alt["copy"] == [t == 0 and r["executed"] == [k] for k in PORTS],
                        "different copy neuron")
                delivered = original
                if slot == first and not t and variant != "reference":
                    delivered = ([False]*len(PORTS) if variant == "omit" else original[-1:]+original[:-1])
                require(alt.pop("delivery") == delivered, "wrong projection")
                for field in ("signature", "core", "motor_arrivals", "motor"):
                    if ref[field] != alt[field]:
                        require(first is not None and slot >= first, "premature response")
                        result["onset"].setdefault(field, (slot-first)*32+t)
            if variant == "reference" or first is None or slot < first:
                require(exact(a, b), "different reference history")
            if not slot:
                continue
            result["outputs"].append([a["keys"], b["keys"]])
            if a["keys"] != b["keys"]:
                require("motor_arrivals" in result["onset"], "decision without altered arrivals")
                result["change"] = slot-first
                break
    require(info["peak"] < guard["reserve"], "resources")
    result["after"] = journal.fingerprint(end)
    if variant == "reference" or first is None:
        require(result["after"] == run["after"], "end state")
    end.unlink()
    return result, info["peak"]


def measure(root, programs, dest):
    study = read(programs/"study.json")
    folder = root/"tests"
    meta, audit = read(folder/"meta.json"), read(folder/"audit-quick.json")
    require(meta["protocol"] == "H120" and audit["manifest_sha256"] == journal.fingerprint(folder/"meta.json")
            and study["parent"] == meta["study"] == journal.fingerprint(root/"study.json")
            and study["plan"] == journal.fingerprint(Path(__file__).with_name("H122.md"))
            and study["script"] == journal.fingerprint(Path(__file__)) and not dest.exists(), "provenance")
    rows = checked_lines(folder/"journal.jsonl", meta["hashes"]["journal.jsonl"])
    results, peak = [], 0
    with TemporaryDirectory() as work:
        for run in meta["runs"]:
            profile, kind = run["binary"].split("/")
            exe = programs/profile
            require(kind == "hold" and journal.fingerprint(exe) == study["records"][profile]["program"],
                    "wrong test program")
            i = run["first"]
            for variant in MODES:
                r, rss = trial(root, run, rows[i:i+9], exe, variant, Path(work), peak)
                peak = max(peak, rss)
                results.append(r)
                print(r["arm"], r["part"], r["source"], variant, r["onset"], r["change"], flush=True)
    require(len(results) == 126, "incomplete contrasts")
    journal.store(dest, dict(manifest=audit["manifest_sha256"], programs=journal.fingerprint(programs/"study.json"),
                             results=results, peak=peak))


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("programs", type=Path)
    cli.add_argument("dest", type=Path, nargs="?")
    args = cli.parse_args()
    require(not args.programs.resolve().is_relative_to(args.archive.resolve()), "private programs only")
    if args.dest is None:
        build(args.archive.resolve(), args.programs.resolve())
    else:
        require(not args.dest.resolve().is_relative_to(args.archive.resolve()), "preserve archive")
        measure(args.archive.resolve(), args.programs.resolve(), args.dest.resolve())
