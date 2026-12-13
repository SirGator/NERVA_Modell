"""H176. Extend only the finite history limit in a private H174 build."""
import argparse
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

from observatory import journal
from .audit import require
from . import correction_build, correction_study, hundred, long_build, passive_network, terminal_audit as k
from .hundred_controls import change
from .long_audit import checked_lines

LIMIT = 288
NAMES = ("balanced","hold","signed")


def extend(files):
    require(4096*LIMIT**3*255**2*1024 < 2**63,"CheckPanelLimit.lean")
    key = "hundred/dendrite.rs"
    return dict(files,**{key:change(files[key],"const LIMIT: i64 = 256;",f"const LIMIT: i64 = {LIMIT};")})


def generate(directory):
    linear = passive_network.generate(directory/"H159")
    signed = correction_build.generate(directory)
    require(long_build.hashes(signed) == k.read(directory/"H174/build.json")["files"],"old reader source")
    return dict(linear=extend(linear),signed=extend(signed))


def spec(root):
    parent = correction_study.verify(root.parent/"H174")
    return dict(limit=LIMIT,source=journal.fingerprint(Path(__file__)),
                reference=parent["artifacts"],
                sources={label:long_build.hashes(files) for label,files in generate(root.parent).items()},
                **{name:journal.fingerprint(root/name) for name in NAMES})


def compare(root):
    """Check all three executables against complete recordings within the old limit."""
    old = root.parent/"H174"
    results = {}
    with TemporaryDirectory(dir=root.parent) as wd:
        tmp = Path(wd)
        for phase in ("train","tests"):
            folder = old/phase
            meta = k.read(folder/"meta.json")
            audit = k.read(folder/"audit.json")
            require(audit["replayed"] and audit["manifest_sha256"] == journal.fingerprint(folder/"meta.json"),
                    "H174 archive")
            rows = checked_lines(folder/"journal.jsonl",meta["hashes"]["journal.jsonl"])
            for run in meta["runs"]:
                program = run["binary"]
                if program in results:
                    continue
                binary = root/program
                start = old/run["old"]
                dest = tmp/(program+".nvm")
                require(journal.fingerprint(start) == run["before"] and
                        hundred.sizes(binary) == hundred.sizes(old/program), "reference start")
                guard = hundred.budget(tmp,k.N,hundred.sizes(binary),0)
                with hundred.process(binary,k.N,start,dest,expected_tick=run["tick"]) as (info,query):
                    first = run["first"]
                    for r in rows[first:first+run["count"]]:
                        path = tmp/"sensor.ppm"
                        journal.restore_frame(folder,r["sensor"],path)
                        require(k.h.exact(query(path,r["executed"]),r["net"]), "reference response")
                require(info["peak"] < guard["reserve"] and journal.fingerprint(dest) == run["after"] ==
                        journal.fingerprint(old/run["save"]), "reference endpoint")
                results[program] = dict(after=run["after"],count=run["count"],save=run["save"])
                print(program,results[program],flush=True)
    require(set(results) == set(NAMES),"all readers")
    return results


def build(root):
    require(not any((root/name).exists() for name in (*NAMES,"build.json")),"existing build")
    for mode,files in generate(root.parent).items():
        with TemporaryDirectory(dir=root.parent) as wd:
            tmp = Path(wd)
            long_build.compile_models(tmp,files)
            if mode=="linear":
                for name in ("balanced","hold"):
                    shutil.copy2(tmp/name,root/name)
            else:
                shutil.copy2(tmp/"hold",root/"signed")
    journal.store(root/"build.json",dict(spec(root),replays=compare(root)))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    build(cli.parse_args().archive.resolve())
