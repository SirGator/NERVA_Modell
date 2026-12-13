"""H203. Reconstruct the provisional visual connections from the recorded pixels.

The exchanged final frame and the H199 contact rule are separate local checks.
Each uses the original stream of key copies, never an alternative motor choice.
"""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import struct

import numpy as np
from observatory import journal
from . import damped_contacts as damped, feedback_contacts as base, terminal_audit as k
from .audit import require
from .boundary_feedback import probes, test_contacts
from .local_pattern import D, K, patterns
from .long_audit import checked_lines
from .own_effect import local
from .provisional_contact import Provisional


class LiveContacts(Provisional):
    def __init__(self):
        super().__init__()
        self.copies = []


def observe(model, active, copied, learn=True):
    """Measure firing before learning. Count weight and mask changes separately."""
    response = local(model.on, active, copied)
    confirmed = None
    up = down = formed = removed = 0
    if learn and copied is not None:
        old, mask = model.w[copied].copy(), model.on[copied].copy()
        confirmed = model.step(active, copied)
        model.copies.append(k.PORTS[copied])
        up = int(np.count_nonzero(model.w[copied] > old))
        down = int(np.count_nonzero(model.w[copied] < old))
        formed = int(np.count_nonzero(model.on[copied] & ~mask))
        removed = int(np.count_nonzero(mask & ~model.on[copied]))
    return dict(active=active, **response, confirmed=confirmed, contacts=int(model.on.sum()),
                up=up, down=down, formed=formed, removed=removed)


def history(path, tick):
    """H131 has no local state. H203 stores a distinct Boolean for every contact."""
    with path.open("rb") as stream:
        magic, size = struct.unpack("<8sI", stream.read(12))
        require(magic == (b"NV120S01" if tick == base.local_build.START else b"NV203P01")
                and size <= 32*2**20, "checkpoint header")
        head = json.loads(stream.read(size))
    require("phase" not in head and head["tick"] == tick, "wrong origin")
    field, model = head.get("reentry"), LiveContacts()
    if tick == base.local_build.START:
        require(field is None, "nonempty parent")
        return model, None, [0]*K
    require(isinstance(field, dict) and "on" in field, "missing switches")
    w, on = np.asarray(field["weights"]), np.asarray(field["on"])
    require(w.shape == on.shape == (K,D) and w.dtype.kind == "i" and w.min() >= 0 and w.max() <= 4
            and on.dtype == np.bool_ and np.all((w == 1) | (on == (w >= 2))), "invalid contacts")
    model.w[:], model.on[:] = w, on
    image = np.asarray(field["last"])
    require(image.size == 800*1280 and image.dtype.kind == "i" and image.min() >= 0
            and image.max() <= 153, "raster")
    require(len(field["cells"]) == K, "population")
    for j, cell in enumerate(field["cells"]):
        require((cell["id"],cell["params"]["membrane_tau_us"],cell["threshold"],cell["last_update"]) ==
                (1_012_346+j,20000,1,(tick-31)*10000), "relay identity")
    return model, image.astype(np.int16).reshape(800,1280), [c["spike_count"] for c in field["cells"]]


class LivePathway(base.Pathway):
    def __init__(self, *, baseline=False):
        super().__init__()
        self.model = LiveContacts()
        self.baseline = damped.DampedPathway() if baseline else None

    def sample(self, grid, previous, learn=True):
        require(learn or self.baseline is None, "baseline is for the learning trajectory")
        require(len(previous) <= 1, "multiple key copies")
        active = patterns(self.last, grid)
        copied = k.PORTS.index(previous[0]) if previous else None
        conducting = self.model.on[:, active]
        self.used[:, active] |= conducting
        count = int(conducting.sum())
        self.hits += count
        result = observe(self.model, active, copied, learn)
        for cell in result["fired"]:
            self.spikes[cell] += 1
        self.events.append(dict(weights=base.digest(self.model.w), mask=base.digest(self.model.on),
                                active=len(active), patterns=base.identity(active), local=base.identity(result),
                                drive=result["drive"], used=count, confirmed=result["confirmed"],
                                fired=result["fired"], formed=result["formed"], removed=result["removed"],
                                up=result["up"], down=result["down"], contacts=result["contacts"]))
        if self.baseline is not None:
            comparison = self.baseline.sample(grid, previous)
            require(comparison["active"] == active and np.array_equal(self.baseline.model.w, self.model.w),
                    "different baseline inputs or weights")
            self.baseline.events[-1].update(mask=base.digest(self.baseline.model.w > 0),
                                            drive=comparison["drive"])
        self.last = grid
        return result

    def snapshot(self, examples):
        w, on = self.model.w, self.model.on
        result = test_contacts(on, examples, 1)
        result.update(weights=base.digest(w), mask=base.digest(on), used=int(self.used.sum()),
                      hits_with_repeats=self.hits, used_still_conducting=int(np.count_nonzero(self.used & on)),
                      spikes=self.spikes.copy(), copies=Counter(self.model.copies),
                      one_on=int(np.count_nonzero((w == 1) & on)), one_off=int(np.count_nonzero((w == 1) & ~on)),
                      per_port={key:dict(used=int(self.used[i].sum()), conducting=int(on[i].sum()),
                                         strengths=np.bincount(w[i], minlength=5).tolist())
                                for i, key in enumerate(k.PORTS)})
        return result


def check_state(path, tick, actual):
    model, grid, counts = history(path, tick)
    require(np.array_equal(model.w, actual.model.w) and np.array_equal(model.on, actual.model.on)
            and np.array_equal(grid, actual.last) and counts == actual.spikes, "checkpoint state mismatch")


def endpoint(actual, other, examples, checkpoint):
    require(actual.model.copies == other.model.copies == actual.baseline.model.copies,
            "key copy changed")
    a, b = actual.snapshot(examples), other.snapshot(examples)
    baseline = actual.baseline.snapshot(examples)
    return dict(original=a, alternative=b, comparison=base.compare(a, b),
                changed=int(np.count_nonzero(actual.model.w != other.model.w)),
                changed_mask=int(np.count_nonzero(actual.model.on != other.model.on)),
                checkpoint=checkpoint, baseline=baseline, baseline_comparison=base.compare(baseline, a))


def branch(root, parts, arm, rows, study, examples):
    actual, other = LivePathway(baseline=True), LivePathway()
    endpoints, boundaries, timeline = {}, [], []
    previous = study["parent"]["last_action"]
    before, prior = study["artifacts"]["start.nvm"], "start.nvm"
    for part, run in enumerate(parts):
        tick = base.local_build.START+part*68*32
        require(run["arm"] == arm and run["part"] == part and run["count"] == 68 and run["tick"] == tick
                and run["previous"] == previous and run["old"] == prior and run["before"] == before
                and run["binary"] == "coupled/balanced" and run["after"] == journal.fingerprint(root/run["save"]),
                "block identity")
        check_state(root/prior, tick, actual)
        for j in range(4):
            first = run["first"]+17*j
            block = rows[first:first+17]
            start = len(timeline)
            boundaries.append(damped.lesson(root/"train", arm, 4*part+j, block, actual, other,
                                            previous, examples, timeline))
            for row, event in zip(block, timeline[start:], strict=True):
                require(row["net"]["local"]["confirmed"] is event["confirmed"], "confirmation flag")
            previous = []
        check_state(root/run["save"], tick+68*32, actual)
        require(run["pending"] == previous, "block endpoint")
        endpoints[str(4*(part+1))] = endpoint(actual, other, examples, run["after"])
        prior, before = run["save"], run["after"]
    fields = ("weights","patterns","mask","drive","fired","used","contacts")
    return dict(endpoints=endpoints, boundaries=boundaries, timeline=timeline, alternative=other.events,
                copies=actual.model.copies, divergence=base.first_equalities(
                    actual.events, other.events, fields+("local","confirmed")),
                baseline=actual.baseline.events, baseline_divergence=base.first_equalities(
                    actual.baseline.events, actual.events, fields))


def measure(root):
    from . import live_provisional as lab
    folder = root/"train"
    study = lab.verify(root)
    meta = k.read(folder/"meta.json")
    require(study["study"] == meta["protocol"] == "H203" and meta["role"] == "train" and meta["completed"]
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
             "weights","mask","confirmed","drive","fired","contacts","used"))
    comparisons = {}
    for step in ("4","8"):
        left, right = a["endpoints"][step], b["endpoints"][step]
        comparisons[step] = {f"view_{v}_to_reset_{r}":base.compare(left[v],right[r])
                             for v in ("original","alternative") for r in ("original","alternative")}
    return dict(protocol="H203", source=journal.fingerprint(Path(__file__)), study=meta["study"],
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
        for n, result in record["endpoints"].items():
            print(arm, n, [(e["hits"], e["contacts"], e["used"]) for e in
                           (result["original"], result["alternative"], result["baseline"])])
    print(journal.fingerprint(args.output))
