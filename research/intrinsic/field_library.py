"""H229. Offline library substitution on the complete H227 trajectory.

python -B -m intrinsic.field_library "$INTR/H227" "$INTR/setup-H229" --nerva <revision>
Run in a swap-free 8 GiB cgroup. The supplied revision is a provenance
label. The actual Rust inputs are fingerprinted independently of Git.
"""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory

from observatory import journal
from . import field_build, terminal_audit as k
from .audit import require
from .hundred_controls import ROOT, change, memory_limit
from .long_build import hashes
from .sequence_origin import archive

FIELD = "hundred/reentry.rs"
LIBRARY = (ROOT/"../../NERVA").resolve()
UPDATE = r"""    fn update(&mut self, old: &[u64], now: &mut [u64], copy: bool, optical: bool) -> Value {
        use nerva::learning::{SensoryTrace, SensoryTransition};
        assert_eq!(old.len(), now.len());
        let transition = SensoryTransition {
            motor_copy: copy,
            predicted_quiet: self.quiet,
            sensory_change: optical,
        };
        let mut saved = std::mem::take(&mut self.marks).into_iter().peekable();
        let (mut changed, mut active, mut mature) = (0usize, 0usize, 0usize);
        for (i, (&previous_raw, value)) in old.iter().zip(now.iter_mut()).enumerate() {
            let raw = *value;
            let mut trace = if saved.peek().is_some_and(|(key, _)| *key == i) {
                let (_, (origin, count, on)) = saved.next().unwrap();
                SensoryTrace::from_parts(origin, count, on).expect("valid sensory trace")
            } else if previous_raw != raw {
                SensoryTrace::default()
            } else {
                continue;
            };
            changed += usize::from(previous_raw != raw);
            *value = trace.advance(previous_raw, raw, transition);
            if let Some(parts) = trace.parts() {
                mature += usize::from(parts.1 == 2);
                active += usize::from(parts.2);
                self.marks.insert(i, parts);
            }
        }
        assert!(saved.next().is_none(), "trace index beyond frame");
        json!({"active":active, "marked":self.marks.len(), "mature":mature,
               "changed":changed, "surprise":transition.is_surprise(),
               "stable":transition.is_confirmation()})
    }
"""


def substitute(files):
    """Replace exactly one complete method. Preserve the checkpoint format and test suite."""
    original = field_build.TRACE
    start = original.index("    fn update(")
    end = original.index("\n    pub fn projection(", start)
    require(files[FIELD].count(original) == 1, "different H227 field implementation")
    result = dict(files)
    result[FIELD] = change(files[FIELD], original[start:end], UPDATE)
    return result


def library_hashes():
    paths = [LIBRARY/"Cargo.toml", *sorted((LIBRARY/"src").rglob("*.rs"))]
    return {str(p.relative_to(LIBRARY)):journal.fingerprint(p) for p in paths}


def test_names(log):
    names = re.findall(r"^test (\S+)(?: - should panic)? \.\.\. ok$", log, re.M)
    require(len(names) == len(set(names)) == 19 and
            "reentry::confirmation_before_pooling" in names and
            "test result: ok. 19 passed; 0 failed; 0 ignored;" in log, "incomplete observer tests")
    return sorted(names)


def compile_observer(work, files):
    dest = work/"examples"
    (dest/"hundred").mkdir(parents=True)
    for name, text in files.items():
        (dest/name).write_text(text)
    shutil.copyfile(ROOT/"Cargo.lock", work/"Cargo.lock")
    manifest = (ROOT/"Cargo.toml").read_text()
    for path in ("../../NERVA", "../Modell", "../nerva-qemu"):
        manifest = change(manifest, json.dumps(path), json.dumps(str((ROOT/path).resolve()), ensure_ascii=False))
    (work/"Cargo.toml").write_text(manifest)
    env = dict(os.environ, CARGO_TARGET_DIR=str(work/"target"), CARGO_TERM_COLOR="never")
    for action in ("test", "build"):
        cmd = ["cargo", action, "--offline", "--release", "--locked", "-j2", "--example", "field"]
        if action == "test":
            cmd.extend(["--", "--test-threads=2"])
        print(" ".join(cmd), flush=True)
        log = work/(action+".log")
        with log.open("x") as stream:
            run = subprocess.run(cmd, env=env, cwd=work, stdout=stream, stderr=subprocess.STDOUT)
        output = log.read_text()
        print(output, flush=True)
        run.check_returncode()
        if action == "test":
            names = test_names(output)
    shutil.copy2(work/"target/release/examples/field", work/"field")
    return names


def check_run(j, run, batch, start, end):
    save = f"tests/states/keep-{j}.nvm"
    require((run["first"], run["count"], run["arm"], run["part"], run["old"], run["binary"],
             run["save"], run["previous"]) == (17*j, 17, "keep", j, "course.nvm", "field", save, [])
            and run["tick"] == start["tick"] == 30768 and run["before"] == start["sha256"]
            and run["after"] == end["sha256"] and end["tick"] == run["tick"]+17*k.TICKS
            and len(batch) == 17, "different H227 episode or checkpoint")
    pending = []
    for slot, r in enumerate(batch):
        expected = 10000*(run["tick"]+slot*k.TICKS)
        require((r["i"], r["trial"], r["slot"], r["arm"], r["executed"]) ==
                (17*j+slot, j, slot, "keep", pending) and r["net"]["start"] == expected+1
                and r["net"]["end"] == expected+10000*k.TICKS
                and r["sent"] == (r["net"]["keys"] if slot else []), "changed input order, copy or clock")
        pending = r["sent"]
    require(pending == run["pending"] == end["last_action"], "pending motor copy")


def replay(root, work, study):
    runs, audit, rows = archive(root, "tests")
    require(len(rows) == audit["windows"] == 136 and len(runs) == audit["trials"] == 8
            and len(audit["endpoints"]) == 8 and audit["matched_h223"] == 72, "incomplete H227 archive")
    (work/"tests/states").mkdir(parents=True)
    (work/"tests/frames").mkdir()
    shutil.copyfile(root/"course.nvm", work/"course.nvm")
    endpoints = {}
    for j, run in enumerate(runs):
        save = f"tests/states/keep-{j}.nvm"
        end = audit["endpoints"][save]
        check_run(j, run, rows[j*17:(j+1)*17], study["parent"], end)
        shutil.copyfile(root/save, work/save)
        require(journal.fingerprint(work/save) == end["sha256"], "stored endpoint hash")
        endpoints[save] = end["sha256"]
    sensors = sorted({r["sensor"] for r in rows})
    for key in sensors:
        require(re.fullmatch(r"[a-f0-9]{64}", key), "sensor name")
        name = f"tests/frames/{key}.png"
        shutil.copyfile(root/name, work/name)
    binary = journal.fingerprint(work/"field")
    changed = dict(study, artifacts=dict(study["artifacts"], field=binary))
    require(binary != study["artifacts"]["field"], "original observer reused")
    # replay checks every field except elapsed microseconds, then compares
    # every byte count and SHA-256 against the saved checkpoint for that run.
    peak = k.replay(work, "tests", changed, dict(runs=runs), rows)
    return dict(observer=binary, windows=len(rows), images=len(sensors), trials=len(runs),
                endpoints=endpoints, peak=peak, replayed=True)


def run(root, out, revision):
    require(root.name == "H227" and out == root.parent/"setup-H229"
            and re.fullmatch(r"[0-9a-f]{40}", revision), "archive, output or revision")
    out.mkdir(exist_ok=True)
    outputs = ("field-library", "test.log", "build.log", "results.json")
    require(all(not os.path.lexists(out/name) for name in outputs), "preserve earlier results")
    files, expected = field_build.source(root)
    study = k.read(root/"study.json")
    require(all(study[k] == v for k,v in expected.items()) and
            study["artifacts"] == {p:journal.fingerprint(root/p) for p in ("field", "course.nvm")} and
            study["artifacts"]["course.nvm"] == study["parent"]["sha256"], "H227 sources or artifacts")
    changed = substitute(files)
    library = library_hashes()
    with TemporaryDirectory(dir=out) as name:
        work = Path(name)
        k.hundred.budget(work, k.N, study["dims"], 0)
        tests = compile_observer(work, changed)
        require(library == library_hashes(), "library changed during build")
        results = replay(root, work, study)
        results.update(protocol="H229", source=journal.fingerprint(Path(__file__)),
                       study=journal.fingerprint(root/"study.json"), audit=journal.fingerprint(root/"tests/audit.json"),
                       reference=study["artifacts"]["field"], native=hashes(changed), nerva=revision,
                       library=library, tests=tests, lock=journal.fingerprint(work/"Cargo.lock"),
                       tools={cmd:subprocess.check_output([cmd,"--version"], text=True).strip()
                              for cmd in ("cargo","rustc")})
        for dest, src in zip(outputs[:3], ("field", "test.log", "build.log"), strict=True):
            os.link(work/src, out/dest)
        with (out/"results.json").open("x") as f:
            f.write(journal.compact(results))
    print("verified", results["windows"], results["trials"], results["peak"],
          journal.fingerprint(out/"results.json"), flush=True)


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("output", type=Path)
    cli.add_argument("--nerva", required=True, help="NERVA revision label")
    args = cli.parse_args()
    memory_limit(100_000_000)
    run(args.archive.resolve(), args.output.resolve(), args.nerva)
