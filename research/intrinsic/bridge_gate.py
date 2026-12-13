"""H273. Limit competing evidence in the same field without a clock or instruction signal."""
import argparse
import os
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
from observatory import journal
from .audit import require
from . import bridge_build as old
from .hundred import budget, sizes
from .hundred_controls import change, memory_limit
from .long_build import hashes

SHA=journal.fingerprint
PROGRAMS=old.PROGRAMS
FILES=(*PROGRAMS,"course.nvm","retina.json")


def source(root,program):
    parent=root.parent/"H272"
    require(root.name=="H273","invalid archive")
    v=old.verify(parent,program)
    files,meta=old.source(parent)
    field=old.base.old.base.FIELD
    files[field]=change(files[field],"!available && strong.next().is_none()",
        """!available && strong.next().is_none() &&
            active.iter().zip(links).enumerate().all(|(j,(v,bank))|
                j==*index || 4*(*v)<=bank.len())""")
    files[field]=change(files[field],"strong.next().filter(|_|","strong.next().filter(|index|")
    return files,dict(meta,study=root.name,reference=SHA(parent/"study.json"),
               native=hashes(files),training=v["training"],
               gate={f:SHA(Path(__file__).with_name(f)) for f in ("bridge_gate.py","H273.md")})


def build(root,program):
    require(not any((root/p).exists() for p in (*FILES,"gate.json")),"preserve bridge")
    budget(root,old.base.k.N,old.base.k.read(root.parent/"H272/study.json")["dims"],0)
    files,info=source(root,program)
    with TemporaryDirectory(dir=root.parent) as temp:
        tmp=Path(temp)
        old.BOOT.compile_all(tmp,files)
        for target in PROGRAMS.values():
            require(sizes(tmp/target)==info["dims"],"changed kernel")
        for arm,target in PROGRAMS.items():
            shutil.copy2(tmp/target,root/arm)
    for name in ("course.nvm","retina.json"):
        shutil.copy2(root.parent/"H272"/name,root/name)
    journal.store(root/"gate.json",dict(info,artifacts={p:SHA(root/p) for p in FILES}))


def verify(root,program):
    _,info=source(root,program)
    v=old.base.k.read(root/"gate.json")
    require(v==dict(info,artifacts={p:SHA(root/p) for p in FILES}) and
            v["artifacts"]["course.nvm"]==v["parent"]["sha256"] and
            v["artifacts"]["retina.json"]==SHA(root.parent/"H272/retina.json"),"gate provenance")
    return v


if __name__=="__main__":
    os.umask(0o077)
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("program",type=Path)
    memory_limit(100_000_000)
    args=cli.parse_args()
    build(args.archive.resolve(),args.program.resolve())
