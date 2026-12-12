"""Re-run E9b and E9c with a separate candidate binary against audited RGB recordings."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from observatory import journal
from . import field_audit as field, marker_audit as marker
from .audit import require
from .mixed_score import NAMES
from .transfer_audit import archive, restore


def check(root,name,binary,original):
    outgoing = field.projection(field.WIDTH,field.WIRING)
    fixed = field.fixed_edges(outgoing)
    result = {}
    for experiment,audit in (("field",field),("marker",marker)):
        folder = root/experiment/name
        meta,rows = archive(folder,original)
        table = audit.schedule(meta,rows)
        report = json.loads((folder.parent/f"audit-{name[:4]}.json").read_text())
        require(report["journal"]==meta["hashes"]["journal.jsonl"] and report["binary"]==original,
                "reference audit mismatch")
        with TemporaryDirectory() as temp:
            work = Path(temp)
            extra = [dict(i=r["i"],before=r["stimulus"],after=r["demonstration"],answer=r["answer"])
                     for r in rows]
            images = restore(folder,rows+extra,work/"frames")
            if experiment=="field":
                texts = report["pixels"]["displays"]
                visual = field.pixels(meta,rows,images,texts,outgoing)
                states = field.replay(folder,work,binary,meta,rows,images,texts,table,fixed)
                parent,reference = states["x0"],texts
                history = field.Plasticity()
                for r in rows[:68]:
                    history.advance(r["net"])
            else:
                require(meta["parent_journal"]==result["field"]["journal"]
                        and journal.fingerprint(folder/"x0.nvm")==parent["sha256"]
                        and meta["checkpoints"]["x0"]==parent["sha256"],"different x0")
                visual = marker.pixels(meta,rows,images,reference,outgoing)
                states = marker.replay(folder,work,binary,meta,rows,images,visual["displays"],
                                       table,fixed,parent,history)
            require(states==report["checkpoints"] and visual==report["pixels"],"reference mismatch")
        result[experiment] = dict(journal=report["journal"],windows=len(rows),checkpoints=meta["checkpoints"])
    return result


def compare(root,binary):
    original,candidate = (journal.fingerprint(p) for p in (root/"echo-field",binary))
    with ThreadPoolExecutor(max_workers=2) as pool:
        guests = dict(zip(NAMES,pool.map(lambda name:check(root,name,binary,original),NAMES),strict=True))
    require(journal.fingerprint(binary)==candidate,"candidate changed during replay")
    return dict(original=original,candidate=candidate,guests=guests)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path,help="private 09 archive")
    parser.add_argument("binary",type=Path,help="new Echo executable")
    args = parser.parse_args()
    print(journal.compact(compare(args.root.resolve(),args.binary.resolve())))
