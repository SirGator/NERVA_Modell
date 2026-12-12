"""H102 and H103. Exchange a single pre-reply caret through the first different action."""
import argparse
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from observatory import journal
from . import class_audit as audit, class_pixels as px, class_scale as c, hundred_audit as h
from .audit import require


def matched_pair(root):
    forks = [c.Fork(12, role) for role in ("correct", "demo")]
    entries = [px.branch(root/f.name, f, "H102") for f in forks]
    (a, x), (b, y) = entries
    require(all(a[k] == b[k] for k in ("checkpoint", "previous", "binary", "parent_hash")), "parent")
    first = next((i for i in range(len(x)) if x[i]["sent"] != y[i]["sent"]), None)
    visible = [r["visible"] for f, (m, batch) in zip(forks, entries)
               for r in px.replies(root/f.name, batch, m) if r["visible"] is not None]
    require(first is not None and visible and min(visible) <= first, "missing common horizon")
    prefix = [i for i in range(min(visible)) if x[i]["sensor"] != y[i]["sensor"]]
    require(len(prefix) == 1, "expected exactly one pre-reply difference")
    caret, = prefix
    guest = [px.view(root/f.name, batch[caret]) for f, (_, batch) in zip(forks, entries)]
    for i in range(2):
        delta = px.difference(guest[0][i], guest[1][i])
        require(delta["pixels"] == 86 and delta["box"] == [93, 673, 95, 716], "not the same cursor")
    return forks, entries, caret, first+1


def audit_cursor(root, binary):
    forks, entries, caret, stop = matched_pair(root)
    rows = [e[1] for e in entries]
    sha = journal.fingerprint(binary)
    dims = h.sizes(binary)
    out = []
    peak = 0
    with TemporaryDirectory() as work:
        paths = []
        for f, (meta, batch) in zip(forks, entries):
            require(meta["binary"] == sha, "model executable")
            tmp = Path(work)/f.name
            tmp.mkdir()
            paths.append(audit.sensor_images(root/f.name, batch[:stop], tmp, True))
        for i, f in enumerate(forks):
            meta, batch = entries[i]
            parent = Path(meta["parent"])
            require(journal.fingerprint(parent/"meta.json") == meta["parent_hash"], "parent identity")
            old, previous = c.guard_history(parent, c.read(parent/"meta.json"), f)
            require(journal.fingerprint(old) == c.read(parent/"audit.json")["states"][old.name], "checkpoint")
            mem = h.budget(root, f.cells, dims, peak)
            choices = []
            first = changed_readout = None
            with h.process(binary, f.cells, old, expected_tick=48) as (info, query):
                for j, r in enumerate(batch[:stop]):
                    require(previous == r["executed"], "unexpected recorded feedback")
                    source = 1-i if j == caret else i
                    net = query(paths[source][rows[source][j]["image"]], previous)
                    if j < caret:
                        require(h.exact(net, r["net"]), "unexpected difference before caret")
                    if changed_readout is None and not h.exact(net, r["net"]):
                        changed_readout = j+1
                    choices.append((net["keys"] or ["-"])[0])
                    if net["keys"] != r["sent"]:
                        first = j+1
                        break
                    previous = net["keys"]
            require(info["peak"] < mem["reserve"], "memory limit")
            peak = max(peak, info["peak"])
            out.append(dict(path=f.name, modified_window=caret+1, first_choice_change=first,
                            original="".join((r["sent"] or ["-"])[0] for r in batch[:len(choices)]),
                            swapped="".join(choices), first_recorded_difference=changed_readout, peak=info["peak"]))
    return out


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("binary", type=Path)
    args = parser.parse_args()
    print(json.dumps(audit_cursor(args.folder.resolve(), args.binary.resolve())))
