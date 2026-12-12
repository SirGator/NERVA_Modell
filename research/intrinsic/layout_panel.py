"""H152. Post hoc counterfactual for the Xfce button. No guest or archive edits."""
import argparse
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from observatory import journal
from .audit import require
from . import layout_audit as audit
from .hundred import budget, process
from .long_audit import checked_lines
from .terminal_audit import N, read


def measure(root):
    study = audit.lab.verify(root)
    folder = root/"tests"
    meta,record = (read(folder/f) for f in ("meta.json","audit.json"))
    require(meta.get("completed") and meta["study"]==journal.fingerprint(root/"study.json")
            and record["replayed"] and record["manifest_sha256"]==journal.fingerprint(folder/"meta.json"),
            "source archive")
    rows = checked_lines(folder/"journal.jsonl",meta["hashes"]["journal.jsonl"])
    require(audit.panel_check(folder,rows)==record["screens"]["panel"], "changed panel")
    i = audit.PANEL
    entry = meta["runs"][i]
    start,exe = root/"start.nvm",root/"hold"
    require(journal.fingerprint(start)==entry["before"]==study["parent"]["sha256"]
            and journal.fingerprint(exe)==study["artifacts"]["hold"],"model or history")
    guard = budget(folder,N,study["dims"],0)
    steps = []
    with TemporaryDirectory() as work:
        path,dest = Path(work)/"input.ppm",Path(work)/"end.nvm"
        with process(exe,N,start,dest,expected_tick=entry["tick"]) as (info,query):
            for j in range(6):
                ref,r = (rows[6*t+j] for t in (i%12,i))
                image = audit.sensor(folder,r).copy()
                image[:80] = audit.sensor(folder,ref)[:80]
                path.write_bytes(b"P6\n1280 800\n255\n"+image.tobytes())
                observed = r["net"]
                net = query(path,r["executed"])
                same = net["keys"]==observed["keys"]
                steps.append(dict(slot=j,original=observed["keys"],replacement=net["keys"],
                                  identical=audit.exact(net,observed),
                                  current=net["dendritic"]["current"]==observed["dendritic"]["current"],
                                  fields=[k for k in observed if k!="bins" and net[k]!=observed[k]],
                                  tick_changes=not audit.exact({"bins":net["bins"]},
                                                               {"bins":observed["bins"]})))
                if not same and j>=2:
                    break  # No longer the same motor history after this window.
        require(info["peak"]<guard["reserve"],"memory")
        return dict(trial=i,source=record["manifest_sha256"],steps=steps,
                    end=journal.fingerprint(dest),identical_end=journal.fingerprint(dest)==entry["after"])


if __name__=="__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("output",type=Path)
    args = cli.parse_args()
    require(not args.output.exists() and not args.output.resolve().is_relative_to(args.archive.resolve()),
            "preserve archive")
    result = measure(args.archive.resolve())
    journal.store(args.output,result)
    print(result)
