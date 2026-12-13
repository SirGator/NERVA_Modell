"""H273. Independently validate regional states, retinal locations and the entire desktop run."""
import argparse
from functools import partial
import os
from pathlib import Path
from .audit import require
from . import bridge_study as lab, bridge_check as check, wording_audit as old
from .hundred_controls import memory_limit


def audit(root):
    require(root.name=="H273" and lab.PAIRS[root.name]==old.PAIRS and lab.CASES[root.name]==old.PLAN,
            "changed wording")
    limits=lab.lab.build.header(root/"course.nvm")["binding"]["margins"]
    require(limits==lab.k.read(root/"gate.json")["limits"],"changed margins")
    folder=root/"tests"
    rows=old.old.history.checked_lines(folder/"journal.jsonl",lab.k.read(folder/"meta.json")["hashes"]["journal.jsonl"])
    learned,table=check.signals(lab.program(),root,folder,rows,["joined"])
    optics=check.Optics(root,learned,table["joined"],"joined")
    old.audit_study(root,root.name,lab,old.PLAN,partial(lab.gestures,root.name),old.assess,Path(__file__),
        readout=partial(check.Readout,margins=old.prior.widths(limits),optics=optics),
        additional=(old.edge,old.prior,lab.lab.old,lab.lab.build,lab.build,lab.build.old,check,check.bridge))


if __name__=="__main__":
    os.umask(0o077)
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    memory_limit(100_000_000)
    audit(cli.parse_args().archive.resolve())
