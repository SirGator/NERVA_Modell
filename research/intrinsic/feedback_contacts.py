"""H197. Independent Python reconstruction of the visual contacts in both H135 continuations.

The two counterfactuals change only the image at feedback slot 16 and keep
the recorded key sequence. Their local outputs never change the next key.
"""
import argparse
from collections import Counter
from functools import lru_cache
from hashlib import sha256
import os
from pathlib import Path

import numpy as np
from observatory import journal
from . import boundary_feedback as probe, local_build, terminal_audit as k
from .audit import require
from .local_check import history
from .local_pattern import observe, patterns
from .long_audit import checked_lines
from .terminal_study import demonstration

ARMS = ("view", "reset")
TASKS = (8, 9, 9, 8)*2
FOCUS = "lspwd"


def digest(weights):
    return sha256(weights.astype("<i2", copy=False).tobytes()).hexdigest()


def identity(data):
    return sha256(journal.compact(data).encode()).hexdigest()


def neural_identity(net):
    """Same timing exclusion as the original H135 replay."""
    return identity(dict(net, bins=[{k:v for k, v in tick.items() if k != "us"} for tick in net["bins"]]))


class Pathway:
    def __init__(self):
        self.model = probe.RecordedContacts()
        self.last = None
        self.spikes = [0]*len(k.PORTS)
        self.used = np.zeros_like(self.model.w, dtype=bool)
        self.hits = 0
        self.events = []

    def sample(self, grid, previous):
        """A contact counts as used if it was already conducting on this arrival."""
        active = patterns(self.last, grid)
        copied = k.PORTS.index(previous[0]) if previous else None
        before = self.model.w[:, active] > 0
        self.used[:, active] |= before
        count = int(before.sum())
        self.hits += count
        result = observe(self.model, active, copied)
        for cell in result["fired"]:
            self.spikes[cell] += 1
        self.events.append(dict(weights=digest(self.model.w), active=len(active), patterns=identity(active),
                                local=identity(result), used=count,
                                fired=result["fired"], formed=result["formed"], removed=result["removed"],
                                up=result["up"], down=result["down"], contacts=result["contacts"]))
        self.last = grid
        return result

    def snapshot(self, examples):
        w = self.model.w
        result = probe.test_contacts(w, examples, 1)
        result.update(weights=digest(w), used=int(self.used.sum()), hits_with_repeats=self.hits,
                      used_still_conducting=int(np.count_nonzero(self.used & (w > 0))),
                      spikes=self.spikes.copy(), copies=Counter(self.model.copies),
                      per_port={key:dict(used=int(self.used[i].sum()), strengths=np.bincount(w[i], minlength=5).tolist())
                                for i, key in enumerate(k.PORTS)})
        return result


def verify_response(net, obs, previous):
    require(net["local"] == dict(obs, coupled=True) and len(net["bins"]) == 32, "local response")
    for sub, tick in enumerate(net["bins"]):
        require(tick["copy"] == [sub == 0 and previous == [key] for key in k.PORTS]
                and tick["relay"] == [int(1 <= sub <= 8 and i in obs["fired"]) for i in range(len(k.PORTS))],
                "motor copy or relay")


def validate(row, arm, episode, slot, previous):
    role = "observe" if slot < 6 else "own" if slot < 16 else "feedback"
    task = TASKS[episode]
    sent = row["net"]["keys"] if role == "own" else []
    external = demonstration(task % 2, slot) if role == "observe" else []
    require((row["arm"], row["episode"], row["slot"], row["task"], row["role"]) ==
            (arm, episode, slot, task, role) and row["executed"] == previous and row["sent"] == sent
            and row["external"] == external and len(sent) <= 1 and set(sent) <= set(k.PORTS),
            "task or feedback timing")


def substitute(arm, episode):
    require(arm in ARMS and len(episode) == 17, "trial")
    # In either case the original slot-15 copy is delivered exactly once.
    return episode[6]["image"] if arm == "view" else episode[15]["after"]


def first_equalities(left, right, fields):
    """Zero-based indices in arm order, even when acquisition order differs."""
    require(len(left) == len(right), "unpaired histories")
    result = {}
    for key in fields:
        indices = [i for i, (a, b) in enumerate(zip(left, right, strict=True)) if a[key] != b[key]]
        first = None
        if indices:
            i = indices[0]
            first = dict(index=i, episode=i//17, slot=i%17, left=left[i][key], right=right[i][key])
        result[key] = dict(different=len(indices), first=first)
    return result


def compare(a, b):
    return dict(**probe.compare(a, b), focus={key:dict(left=a["letters"][key], right=b["letters"][key])
                                            for key in FOCUS})


def branch(root, parts, arm, rows, old, examples):
    actual, other = Pathway(), Pathway()
    folder = root/"train"
    endpoints, boundaries, timeline = {}, [], []
    pending = old["parent"]["last_action"]
    before = old["artifacts"]["start.nvm"]
    prior = "start.nvm"

    @lru_cache(maxsize=32)
    def frame(raw, expected=None):
        rgb = k.pixels(folder, raw).translate(k.ATTENUATE)
        if expected is not None:
            require(rgb == k.pixels(folder, expected), "attenuation mismatch")
        return np.frombuffer(rgb, np.uint8).reshape(800, 1280, 3).sum(2, dtype=np.int16)

    for part, run in enumerate(parts):
        tick = local_build.START+part*68*32
        require(run["arm"] == arm and run["part"] == part and run["count"] == 68 and run["tick"] == tick
                and run["previous"] == pending and run["old"] == prior and run["before"] == before
                and run["after"] == journal.fingerprint(root/run["save"]), "block identity")
        start, last, counts = history(root/prior, tick)
        require(np.array_equal(start.w, actual.model.w) and np.array_equal(last, actual.last)
                and counts == actual.spikes, "block start")
        for j in range(4):
            ep = 4*part+j
            first = run["first"]+17*j
            block = rows[first:first+17]
            replacement = substitute(arm, block)
            for slot, r in enumerate(block):
                validate(r, arm, ep, slot, pending)
                require(r["trial"] == block[0]["trial"], "trial continuity")
                now = frame(r["image"], r["sensor"])
                alt = frame(replacement) if slot == 16 else now
                original = actual.sample(now, pending)
                changed = other.sample(alt, pending)
                verify_response(r["net"], original, pending)
                if slot == 16:
                    prior_key = block[15]["sent"]
                    ref = examples.get(prior_key[0]) if prior_key else None
                    boundaries.append(dict(episode=ep, task=r["task"], copy=prior_key, index=r["i"],
                            same_after=r["image"] == block[15]["after"], same_blank=r["image"] == block[6]["image"],
                            changed_pixels=int(np.count_nonzero(alt != now)), raw=r["image"], alternative=replacement,
                            active=len(original["active"]), swapped_active=len(changed["active"]),
                            matches=original["active"] == ref if ref is not None else None,
                            swapped_matches=changed["active"] == ref if ref is not None else None))
                timeline.append(dict(image=r["image"], sensor=r["sensor"], after=r["after"], copy=pending,
                                     network=neural_identity(r["net"]),
                                     proposal=r["net"]["keys"], sent=r["sent"], **actual.events[-1]))
                pending = r["sent"]
        end, grid, counts = history(root/run["save"], tick+68*32)
        require(not pending and run["pending"] == pending and np.array_equal(actual.model.w, end.w)
                and np.array_equal(actual.last, grid) and counts == actual.spikes, "block endpoint")
        require(actual.model.copies == other.model.copies, "key copy changed")
        a, b = actual.snapshot(examples), other.snapshot(examples)
        endpoints[str(4*(part+1))] = dict(original=a, alternative=b, comparison=compare(a, b),
                                          changed=int(np.count_nonzero(actual.model.w != other.model.w)),
                                          checkpoint=run["after"])
        prior, before = run["save"], run["after"]
    return dict(endpoints=endpoints, boundaries=boundaries, timeline=timeline, alternative=other.events,
                copies=actual.model.copies,
                divergence=first_equalities(actual.events, other.events, ("weights","patterns","local","fired","used")))


def measure(root):
    folder = root/"train"
    old = k.read(root.parent/"H135/study.json")
    meta = k.read(folder/"meta.json")
    require(meta["protocol"] == "H197" and meta["role"] == "train" and meta["completed"]
            and meta["study"] == journal.fingerprint(root/"study.json") and len(meta["runs"]) == 4
            and journal.fingerprint(root/"start.nvm") == old["artifacts"]["start.nvm"], "training identity")
    rows = checked_lines(folder/"journal.jsonl", meta["hashes"]["journal.jsonl"])
    require(len(rows) == 272 and sorted(r["first"] for r in meta["runs"]) == list(range(0,272,68)),
            "training extent")
    for run in meta["runs"]:
        require(journal.fingerprint(root/run["binary"]) == old["artifacts"]["coupled/balanced"],
                "different H135 program")
    examples, reference = probe.probes(root.parent/"H136")
    arms = {}
    for arm in ARMS:
        parts = sorted((r for r in meta["runs"] if r["arm"] == arm), key=lambda r:r["part"])
        require(len(parts) == 2, "missing branch")
        arms[arm] = branch(root, parts, arm, rows, old, examples)
    a, b = (arms[key] for key in ARMS)
    divergence = first_equalities(a["timeline"], b["timeline"],
            ("image","sensor","after","copy","proposal","sent","network","patterns","local",
             "weights","fired","contacts","used"))
    comparisons = {}
    for step in ("4","8"):
        left, right = a["endpoints"][step], b["endpoints"][step]
        comparisons[step] = {f"view_{v}_to_reset_{r}":compare(left[v],right[r])
                             for v in ("original","alternative") for r in ("original","alternative")}
    return dict(protocol="H197", source=journal.fingerprint(Path(__file__)), study=meta["study"],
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
    result = measure(root)
    data = journal.compact(result)
    args.output.parent.mkdir(exist_ok=True, parents=True)
    with args.output.open("x") as stream:
        stream.write(data)
    for arm, record in result["arms"].items():
        for n, endpoint in record["endpoints"].items():
            print(arm, n, [(e["hits"], e["contacts"], e["used"]) for e in
                           (endpoint["original"], endpoint["alternative"])])
    print(journal.fingerprint(args.output))
