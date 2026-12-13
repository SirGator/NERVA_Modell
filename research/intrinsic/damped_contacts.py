"""H199. Repeat the H197 contact audit with local efference-copy inhibition.

The copied cell receives a drive penalty before firing. The frozen key stream
and the plastic update are identical in the original and exchanged-image paths.
"""
import argparse
import os
from pathlib import Path

import numpy as np
from observatory import journal
from . import damped_feedback as lab, feedback_contacts as base, terminal_audit as k
from .audit import require
from .boundary_feedback import RecordedContacts, after_grid, probes
from .local_check import history
from .long_audit import checked_lines
from .sequence_origin import raster


class DampedContacts(RecordedContacts):
    def advance(self, active, copied, learn=True):
        # The parent computes drive from the old weights, then learns. Only
        # this returned drive enters the firing decision in local_pattern.observe.
        drive = super().advance(active, copied, learn)
        if copied is not None:
            drive[copied] -= 128
        return drive


class DampedPathway(base.Pathway):
    def __init__(self):
        super().__init__()
        self.model = DampedContacts()


def lesson(folder, arm, episode, block, actual, other, pending, examples, timeline):
    replacement = base.substitute(arm, block)
    for slot, row in enumerate(block):
        base.validate(row, arm, episode, slot, pending)
        require(row["trial"] == block[0]["trial"], "trial continuity")
        now = raster(folder, row)
        alt = now
        if slot == 16:
            alt = after_grid(folder, block[15]) if arm == "reset" else raster(folder, block[6])
        original = actual.sample(now, pending)
        changed = other.sample(alt, pending)
        base.verify_response(row["net"], original, pending)
        timeline.append(dict(image=row["image"], sensor=row["sensor"], after=row["after"], copy=pending,
                             network=base.neural_identity(row["net"]), proposal=row["net"]["keys"],
                             sent=row["sent"], **actual.events[-1]))
        pending = row["sent"]
    require(not pending, "closed feedback gate")
    key = block[15]["sent"]
    ref = examples.get(key[0]) if key else None
    return dict(episode=episode, task=row["task"], copy=key, index=row["i"],
                same_after=row["image"] == block[15]["after"], same_blank=row["image"] == block[6]["image"],
                changed_pixels=int(np.count_nonzero(alt != now)), raw=row["image"], alternative=replacement,
                active=len(original["active"]), swapped_active=len(changed["active"]),
                matches=original["active"] == ref if ref is not None else None,
                swapped_matches=changed["active"] == ref if ref is not None else None)


def branch(root, parts, arm, rows, study, examples):
    actual, other = DampedPathway(), DampedPathway()
    endpoints, boundaries, timeline = {}, [], []
    previous = study["parent"]["last_action"]
    before, prior = study["artifacts"]["start.nvm"], "start.nvm"
    for part, run in enumerate(parts):
        tick = base.local_build.START+part*68*32
        require(run["arm"] == arm and run["part"] == part and run["count"] == 68 and run["tick"] == tick
                and run["previous"] == previous and run["old"] == prior and run["before"] == before
                and run["binary"] == "coupled/balanced" and run["after"] == journal.fingerprint(root/run["save"]),
                "block identity")
        start, last, counts = history(root/prior, tick)
        require(np.array_equal(start.w, actual.model.w) and np.array_equal(last, actual.last)
                and counts == actual.spikes, "block start")
        for j in range(4):
            first = run["first"]+17*j
            boundaries.append(lesson(root/"train", arm, 4*part+j, rows[first:first+17],
                                     actual, other, previous, examples, timeline))
            previous = []
        end, grid, counts = history(root/run["save"], tick+68*32)
        require(run["pending"] == previous and np.array_equal(actual.model.w, end.w)
                and np.array_equal(actual.last, grid) and counts == actual.spikes, "block endpoint")
        require(actual.model.copies == other.model.copies, "key copy changed")
        # The H136 probes are external demonstrations, with no pending self copy.
        a, b = actual.snapshot(examples), other.snapshot(examples)
        endpoints[str(4*(part+1))] = dict(original=a, alternative=b, comparison=base.compare(a, b),
                                          changed=int(np.count_nonzero(actual.model.w != other.model.w)),
                                          checkpoint=run["after"])
        prior, before = run["save"], run["after"]
    return dict(endpoints=endpoints, boundaries=boundaries, timeline=timeline, alternative=other.events,
                copies=actual.model.copies, divergence=base.first_equalities(
                    actual.events, other.events, ("weights","patterns","local","fired","used")))


def measure(root):
    folder = root/"train"
    study = lab.verify(root)
    meta = k.read(folder/"meta.json")
    require(study["study"] == meta["protocol"] == "H199" and meta["role"] == "train" and meta["completed"]
            and meta["study"] == journal.fingerprint(root/"study.json") and len(meta["runs"]) == 4,
            "training identity")
    rows = checked_lines(folder/"journal.jsonl", meta["hashes"]["journal.jsonl"])
    require(len(rows) == 272 and sorted(r["first"] for r in meta["runs"]) == list(range(0,272,68)),
            "training extent")
    examples, reference = probes(root.parent/"H136")
    arms = {}
    for arm in base.ARMS:
        parts = sorted((r for r in meta["runs"] if r["arm"] == arm), key=lambda r:r["part"])
        require(len(parts) == 2, "missing branch")
        arms[arm] = branch(root, parts, arm, rows, study, examples)
    a, b = (arms[key] for key in base.ARMS)
    divergence = base.first_equalities(a["timeline"], b["timeline"],
            ("image","sensor","after","copy","proposal","sent","network","patterns","local",
             "weights","fired","contacts","used"))
    comparisons = {}
    for step in ("4","8"):
        left, right = a["endpoints"][step], b["endpoints"][step]
        comparisons[step] = {f"view_{v}_to_reset_{r}":base.compare(left[v],right[r])
                             for v in ("original","alternative") for r in ("original","alternative")}
    return dict(protocol="H199", source=journal.fingerprint(Path(__file__)), study=meta["study"],
                training=journal.fingerprint(folder/"meta.json"), reference=reference, ports=list(k.PORTS),
                arms=arms, comparisons=comparisons, divergence=divergence)


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    root = args.archive.resolve()
    require(not args.output.exists() and not args.output.is_symlink() and
            not args.output.resolve().is_relative_to(root), "preserve archive and results")
    data = measure(root)
    content = journal.compact(data)
    args.output.parent.mkdir(exist_ok=True, parents=True)
    with args.output.open("x") as stream:
        stream.write(content)
    for arm, record in data["arms"].items():
        for n, endpoint in record["endpoints"].items():
            print(arm, n, [(e["hits"], e["contacts"], e["used"]) for e in
                           (endpoint["original"], endpoint["alternative"])])
    print(journal.fingerprint(args.output))
