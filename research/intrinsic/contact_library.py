"""H233. Substitute a single library contact, relearn and replay H231 exactly."""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

from observatory import journal
from . import field_library as lib, successor_build as build, terminal_audit as k
from .audit import require
from .hundred_audit import exact
from .hundred_controls import change, memory_limit
from .long_build import hashes
from .sequence_origin import archive

BASE = "947480fc19313ca9f2a15362d835542d30ba1688"
LIBRARY = "b4f8fff1225ca80003b0cdf8163cae77b7f1d20e"


def substitute(files):
    """Preserve the complete projection, observation timing and serialized counts."""
    original = build.TEMPORAL
    unit = change(original, "weights: [[u8; P+1]; P]", "weights: [[nerva::learning::SuccessorContact; P+1]; P]")
    unit = change(unit, """                        if event && *n < 2 {
                            *n += 1;
                            changes += 1;
                        }""", """                        changes += usize::from(n.update(self.previous[i], event));""")
    unit = change(unit, "*active |= n == 2;", "*active |= n.confirmed();")
    unit = change(unit, "filter(|&&w| w == 2)", "filter(|w| w.confirmed())")
    unit = change(unit, "assert_eq!(unit.weights[6][4],", "assert_eq!(unit.weights[6][4].count(),")
    result = dict(files)
    result[lib.FIELD] = change(files[lib.FIELD], original, unit)
    return result


def git_hashes(commit):
    def git(*args):
        return subprocess.check_output(["git", "-C", lib.LIBRARY, *args])
    paths = git("ls-tree", "-r", "--name-only", commit, "--", "Cargo.toml", "src").decode().splitlines()
    return {p:hashlib.sha256(git("show",commit+":"+p)).hexdigest()
            for p in paths if p=="Cargo.toml" or p.endswith(".rs")}


def sources(root):
    # H231 pins the earlier library sources. Validate both versions independently.
    files,ref = build.source(root)
    baseline = k.read(root/"study.json")
    current = ref.pop("library")
    require(current==git_hashes(LIBRARY) and baseline["library"]==git_hashes(BASE)
            and all(baseline[key]==value for key,value in ref.items()),"library or original observer")
    require(baseline["artifacts"]=={p:journal.fingerprint(root/p)
            for p in (*build.PROGRAMS,"start.nvm","course.nvm")} and
            baseline["course"]==journal.fingerprint(root/"course.json")
            and k.read(root/"course.json")["trace"]==journal.fingerprint(root/"course.jsonl"),
            "original binaries or lesson")
    return substitute(files),baseline,current


def replay(root,work,baseline):
    runs,audit,rows = archive(root,"tests")
    require(audit["windows"]==len(rows)==136 and len(runs)==audit["trials"]==8
            and len(audit["endpoints"])==8,"H231 coverage")
    (work/"tests/states").mkdir(parents=True)
    (work/"tests/frames").mkdir()
    for j,run in enumerate(runs):
        save = f"tests/states/keep-{j}.nvm"
        require(run["binary"]=="successor","observer")
        lib.check_run(j,dict(run,binary="field"),rows[17*j:17*(j+1)],baseline["parent"],audit["endpoints"][save])
        shutil.copyfile(root/save,work/save)
    sensors = {r["sensor"] for r in rows}
    for key in sensors:
        require(len(key)==64 and all(c in "0123456789abcdef" for c in key),"input hash")
        name = f"tests/frames/{key}.png"
        shutil.copyfile(root/name,work/name)
    artifacts = {p:journal.fingerprint(work/p) for p in build.PROGRAMS}
    require(all(v!=baseline["artifacts"][p] for p,v in artifacts.items()),"original binary reused")
    peak = k.replay(work,"tests",dict(baseline,artifacts=artifacts),dict(runs=runs),rows)
    return dict(observers=artifacts,windows=len(rows),sensors=len(sensors),peak=peak,
                endpoints={r["save"]:r["after"] for r in runs},replayed=True)


def run(root,out):
    require(root.name=="H231" and out==root.parent/"setup-H233","archive or destination")
    out.mkdir(exist_ok=True)
    require(not any(os.path.lexists(out/p) for p in (*build.PROGRAMS,"results.json")),"preserve outputs")
    files,baseline,current = sources(root)
    with TemporaryDirectory(dir=root.parent) as temp:
        work = Path(temp)
        k.hundred.budget(work,k.N,baseline["dims"],0)
        build.compile_all(work,files)
        require(current==lib.library_hashes(),"library changed during build")
        shutil.copyfile(root/"start.nvm",work/"start.nvm")
        endpoint = build.course(work,baseline)
        require(endpoint==baseline["parent"] and endpoint["sha256"]==journal.fingerprint(root/"course.nvm"),
                "learned checkpoint differs")
        records = k.h.lines(work/"course.jsonl")
        originals = k.h.lines(root/"course.jsonl")
        require(len(records)==48 and all(a["sensor"]==b["sensor"] and a["i"]==b["i"]
                and exact(a["net"],b["net"]) for a,b in zip(records,originals,strict=True)),
                "different teacher trajectory")
        report = replay(root,work,baseline)
        report.update(protocol="H233",library=current,nerva=LIBRARY,base=BASE,native=hashes(files),
                      source=journal.fingerprint(Path(__file__)),study=journal.fingerprint(root/"study.json"),
                      plan=journal.fingerprint(Path(__file__).with_name("H233.md")),
                      reference=journal.fingerprint(root/"tests/audit.json"),
                      lesson=k.read(work/"course.json"),samples=len(records))
        for p in build.PROGRAMS:
            os.link(work/p,out/p)
        with (out/"results.json").open("x") as f:
            f.write(journal.compact(report))
    print("verified",len(records),report["windows"],report["peak"],journal.fingerprint(out/"results.json"))


if __name__=="__main__":
    os.umask(0o077)
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("output",type=Path)
    args=cli.parse_args()
    memory_limit(100_000_000)
    run(args.archive.resolve(),args.output.resolve())
