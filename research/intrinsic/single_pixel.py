"""H213. A one-pixel challenge to local learning, strictly offline.

At every cancelled letter we branch afresh from the observed state.
Only the aggregate of three attenuated colour channels reaches patterns().
The rendered movie, archived rasters and actual motor stream never change.
"""
import argparse
from copy import deepcopy
import os
from pathlib import Path

import numpy as np
from observatory import journal
from .audit import require
from . import gated_contacts as original
from .boundary_feedback import probes
from .evidence_replay import Guarded, field
from .feedback_contacts import digest
from .local_pattern import patterns
from .own_effect import local
from .sequence_origin import archive, raster
from .terminal_audit import PORTS


class AboveNine(Guarded):
    """Diagnostic only. The copy still reaches the local readout."""
    def step(self, active, copied):
        if len(active) <= 9:
            return None
        return super().step(active, copied)


def regions(n):
    require(n >= 3, "raster too small")
    return (slice(0,1), slice(1,n-1), slice(n-1,n))


def single(grid, y, x, direction):
    """Verify one representative in the original encoder, including padding."""
    height,width = grid.shape
    require(direction in (-1,1) and 0 <= int(grid[y,x])+72*direction <= 153, "infeasible pixel")
    other = grid.copy()
    other[y,x] += 71*direction
    require(patterns(grid,other) == [], "changed below threshold")
    other[y,x] += direction
    result = patterns(grid,other)
    # The affected centres are the offsets that remain inside the image.
    expected = [(512 if direction < 0 else 0)+(1 << j) for j in range(9)
                if 0 <= y+1-j//3 < height and 0 <= x+1-j%3 < width]
    require(result == expected, "single-pixel receptive fields")
    return result


def classes(grid):
    require(grid.dtype == np.int16 and grid.min() >= 0 and grid.max() <= 153, "sensor sum")
    height,width = grid.shape
    for direction in (1,-1):
        possible = grid <= 81 if direction == 1 else grid >= 72
        total = 0
        for ys in regions(height):
            for xs in regions(width):
                area = possible[ys,xs]
                count = int(area.sum())
                if not count:
                    continue
                total += count
                dy,dx = divmod(int(area.argmax()),area.shape[1])
                y,x = ys.start+dy,xs.start+dx
                active = single(grid,y,x,direction)
                yield dict(direction=direction, count=count, y=y, x=x, active=active)
        require(total == int(possible.sum()), "incomplete partition")


def probe(model, port, target):
    value = local(model.on,target,None)
    return dict(correct=value["fired"] == [port], fired=value["fired"],
                drive=value["drive"][port], contacts=int(model.on[port].sum()))


def change(model, port, active, target):
    """Use one changed observation, then only genuine copies of the original glyph."""
    other = deepcopy(model)
    other.step(active,port)
    after = probe(other,port,target)
    repair = []
    if not after["correct"]:
        for _ in range(4):
            other.step(target,port)
            repair.append(probe(other,port,target))
            if repair[-1]["correct"]:
                break
    return dict(after=after, repair=repair)


def challenge(model, port, target, grid):
    before = probe(model,port,target)
    protected = AboveNine()
    protected.w[:] = model.w
    protected.on[:] = model.on
    results = []
    for case in classes(grid):
        active = case["active"]
        protected.step(active,port)
        require(np.array_equal(protected.w,model.w) and np.array_equal(protected.on,model.on),
                "protected state changed")
        result = change(model,port,active,target)
        results.append(dict(**case, **result, overlap=len(set(active).intersection(target))))
    return dict(before=before, cases=results, loss_classes=sum(not c["after"]["correct"]
                for c in results) if before["correct"] else 0,
                weights=np.bincount(model.w[port],minlength=5).tolist())


def weak_signal():
    """A repeatable single bright pixel caused by a key is equally small."""
    active = single(np.zeros((5,5),np.int16),2,2,1)
    records = {}
    for model in (Guarded(),AboveNine()):
        counts = []
        for _ in range(4):
            model.step(active,0)
            counts.append(probe(model,0,active))
        records[type(model).__name__] = counts
    return records


def measure(root):
    # Rebuild the entire H211 audit, including H136 probes, key timing and
    # every checkpoint, before reconstructing pre-copy states independently.
    reference = original.measure(root)
    stamp = root.parent/"setup-H211/contacts.json"
    require(journal.compact(reference) == stamp.read_text(), "different H211 calculation")
    _,_,rows = archive(root,"train")
    examples,signature = probes(root.parent/"H136")
    require(signature == reference["reference"], "changed glyph references")
    events,counts = [],{}
    for arm,record in reference["arms"].items():
        model = field(root/"start.nvm",original.ref.START).model
        stream = [r for r in rows if r["arm"] == arm]
        cancelled = {e["index"]:e for e in record["effects"] if e["cancelled"]}
        copied = []
        for row,entry in zip(stream,record["timeline"],strict=True):
            i = row["i"]
            active = row["net"]["local"]["active"]
            if row["executed"]:
                key, = row["executed"]
                port = PORTS.index(key)
                copied.append(len(active))
                if i in cancelled:
                    event = cancelled[i]
                    require(event["key"] == key and not active and event["immediate_matched"]
                            and row["sensor"] == rows[i-1]["sensor"] and event["before"] == event["after"],
                            "different background")
                    result = challenge(model,port,examples[key],raster(root/"train",row))
                    require(result["before"]["correct"] == event["before"], "original recognition")
                    events.append(dict(i=i,key=key,**result))
                model.step(active,port)
            require(digest(model.w) == entry["weights"] and digest(model.on) == entry["mask"],
                    "baseline drift")
        nonempty = [n for n in copied if n]
        counts[arm] = dict(copies=len(copied), nonempty=len(nonempty), min_nonempty=min(nonempty),
                           removed=sum(n <= 9 for n in nonempty))
    require(len(events)==22 and sum(e["before"]["correct"] for e in events)==16, "cancelled letters")
    return dict(protocol="H213", source=journal.fingerprint(Path(__file__)),
                plan=journal.fingerprint(Path(__file__).with_name("H213.md")),
                reference=journal.fingerprint(stamp), copies=counts, weak=weak_signal(), events=events)


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("output",type=Path)
    args = cli.parse_args()
    root,output = args.archive.resolve(),args.output.resolve()
    require(not args.output.is_symlink() and not output.exists() and
            not output.is_relative_to(root), "preserve archive and results")
    result = measure(root)
    output.parent.mkdir(exist_ok=True, parents=True)
    with output.open("x") as stream:
        stream.write(journal.compact(result))
    print(result["copies"])
    for e in result["events"]:
        print(e["i"], e["key"], e["before"]["correct"], e["loss_classes"], len(e["cases"]))
    print(journal.fingerprint(output))
