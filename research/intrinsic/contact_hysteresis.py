"""H200. Replay fixed visual experience and key copies at isolated local contacts.

The switch learns no task labels. Probes read frozen conduction with no pending
copy. No response from either alternative can change a future observation.
"""
import argparse
from itertools import permutations
import os
from pathlib import Path

import numpy as np
from observatory import journal
from . import boundary_feedback as probe, damped_contacts, feedback_contacts as base
from . import positive_contact as positive, terminal_audit as k
from .audit import require
from .local_pattern import D, K
from .sequence_origin import archive, raster

RULES = ("base", "positive", "hysteresis")
COURSES = ("AABBBB", "ABAB", "AABABA")


class Hysteresis:
    """Only the copied port updates. A weight of one retains its prior state."""
    def __init__(self, ports=K):
        self.w = np.zeros((ports, D), np.int16)
        self.on = np.zeros_like(self.w, dtype=bool)

    def step(self, active, copied):
        if copied is None:
            return
        x = np.zeros(D, bool)
        x[active] = True
        w, on = self.w[copied], self.on[copied]
        w[:] = np.clip(w + np.where(x, 1, -1), 0, 4)
        on[:] = (w >= 2) | ((w == 1) & on)


def endpoint(control, reinforced, switch, examples, expected):
    observed = control.snapshot(examples)
    require(observed == expected, "baseline contact history or probe")
    outcomes = dict(base=probe.test_contacts(control.model.w, examples, 1),
                    positive=probe.test_contacts(reinforced.w, examples, 1),
                    hysteresis=probe.test_contacts(switch.on, examples, 1))
    require(all(observed[key] == value for key, value in outcomes["base"].items()), "probe mismatch")
    for data in outcomes.values():
        data["focus"] = {key:data["letters"][key]["fired"] for key in base.FOCUS}
    return dict(outcomes=outcomes,
                comparison={rule:probe.compare(outcomes["base"], outcomes[rule]) for rule in RULES[1:]},
                copies=dict(observed["copies"]), weights=observed["weights"],
                positive_weights=base.digest(reinforced.w), switch_mask=base.digest(switch.on),
                one_on=int(np.count_nonzero((switch.w == 1) & switch.on)),
                one_off=int(np.count_nonzero((switch.w == 1) & ~switch.on)))


def branch(root, parts, arm, rows, audit, reference, examples):
    control = damped_contacts.DampedPathway() if root.name == "H199" else base.Pathway()
    reinforced, switch = positive.Positive(), Hysteresis()
    prior, pending = "start.nvm", ["r"]
    before = journal.fingerprint(root/prior)
    endpoints = {}
    require(len(parts) == 2 and len(reference["timeline"]) == 136, "training blocks")
    for part, run in enumerate(parts):
        step = str(4*(part+1))
        target = reference["endpoints"][step]
        require(run["part"] == part and run["count"] == 68 and run["previous"] == pending
                and run["old"] == prior and run["before"] == before
                and run["after"] == target["checkpoint"] == audit["endpoints"][run["save"]]["sha256"]
                == journal.fingerprint(root/run["save"]), "block continuity")
        for j in range(68):
            i = part*68+j
            row = rows[run["first"]+j]
            base.validate(row, arm, i//17, i%17, pending)
            obs = control.sample(raster(root/"train", row), pending)
            base.verify_response(row["net"], obs, pending)
            event = dict(image=row["image"], sensor=row["sensor"], after=row["after"], copy=pending,
                         network=base.neural_identity(row["net"]), proposal=row["net"]["keys"],
                         sent=row["sent"], **control.events[-1])
            require(event == reference["timeline"][i], "different recorded observation or weights")
            copied = k.PORTS.index(pending[0]) if pending else None
            reinforced.step(obs["active"], copied)
            switch.step(obs["active"], copied)
            require(np.array_equal(switch.w, control.model.w) and np.all(reinforced.w >= switch.w),
                    "unexpected weight trajectory")
            pending = row["sent"]
        require(not pending and run["pending"] == pending, "missing final feedback")
        endpoints[step] = endpoint(control, reinforced, switch, examples, target["original"])
        prior, before = run["save"], run["after"]
    require(control.model.copies == reference["copies"], "copy stream")
    return dict(windows=len(control.events), copies=control.model.copies, endpoints=endpoints)


def recording(directory, name, source, examples, digest):
    root = directory/name
    ref = directory/f"setup-{name}/contacts.json"
    saved = k.read(ref)
    runs, audit, rows = archive(root, "train")
    require(saved["protocol"] == name and saved["source"] == journal.fingerprint(Path(source.__file__))
            and saved["study"] == journal.fingerprint(root/"study.json")
            and saved["training"] == audit["manifest_sha256"] and saved["reference"] == digest
            and saved["ports"] == list(k.PORTS) and len(rows) == audit["windows"] == 272
            and sorted(r["first"] for r in runs) == [0,68,136,204], "training provenance")
    arms = {}
    for arm in base.ARMS:
        parts = sorted((r for r in runs if r["arm"] == arm), key=lambda r:r["part"])
        arms[arm] = branch(root, parts, arm, rows, audit, saved["arms"][arm], examples)
        for step, result in arms[arm]["endpoints"].items():
            print(name, arm, step, [result["outcomes"][rule]["hits"] for rule in RULES], flush=True)
    return dict(reference=journal.fingerprint(ref), training=saved["training"], arms=arms)


def pair(a, b):
    """A and B refer to recorded pattern sets presented to a single port."""
    x, y = np.zeros((2, D), bool)
    x[a], y[b] = True, True
    records = {}
    for course in COURSES:
        switch, reinforced = Hysteresis(1), positive.Positive(1)
        for t, token in enumerate(course, 1):
            fields = a if token == "A" else b
            switch.step(fields, 0)
            reinforced.step(fields, 0)
            # The switch and base use the same integer weights. Only the
            # conducting mask differs. Each probe leaves this history intact.
            response = {rule:[positive.local_response(mask, image) for image in (x, y)]
                        for rule, mask in zip(RULES, (switch.w[0], reinforced.w[0], switch.on[0]), strict=True)}
            require(records.setdefault(course[:t], response) == response, "unequal prefix")
    return records


def paired(examples, reference):
    records = {a+b:pair(examples[a], examples[b]) for a, b in permutations(examples, 2)}
    require(len(records) == 650 and records.keys() == reference.keys(), "ordered pairs")
    for key, record in records.items():
        for rule in ("base", "positive"):
            require([record["AA"+"B"*i][rule] for i in range(5)] == reference[key][rule],
                    "H195 response mismatch")
    totals = {}
    for seq in next(iter(records.values())):
        totals[seq] = {}
        for rule in RULES:
            responses = (item[seq][rule] for item in records.values())
            states = [int(a >= 8) + 2*int(b >= 8) for a, b in responses]
            totals[seq][rule] = dict(neither=states.count(0), only_a=states.count(1),
                                     only_b=states.count(2), both=states.count(3))
    # Each first pattern occurs 25 times, once for each possible second one.
    # Count it only once for the single-observation question.
    single = {}
    for rule in RULES:
        drives = {}
        for (a, _), record in records.items():
            v = record["A"][rule][0]
            require(drives.setdefault(a, v) == v, "future pattern affected first observation")
        single[rule] = dict(drives=drives, hits=sum(v >= 8 for v in drives.values()))
    return dict(records=records, totals=totals, single=single)


def measure(directory):
    examples, digest = probe.probes(directory/"H136")
    recordings = {name:recording(directory, name, source, examples, digest)
                  for name, source in (("H197", base), ("H199", damped_contacts))}
    ref = directory/"setup-H195/positive.json"
    old = k.read(ref)
    require(old["protocol"] == "H195" and old["source"] == journal.fingerprint(Path(positive.__file__)),
            "H195 provenance")
    return dict(protocol="H200", source=journal.fingerprint(Path(__file__)),
                plan=journal.fingerprint(Path(__file__).with_name("H200.md")),
                H136=digest, H195=journal.fingerprint(ref), recordings=recordings,
                paired=paired(examples, old["paired"]["records"]))


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    root, output = args.archive.resolve(), args.output.resolve()
    require(not output.exists() and not args.output.is_symlink() and
            (not output.is_relative_to(root) or output.parent == root/"setup-H200"), "preserve archives")
    data = journal.compact(measure(root))
    output.parent.mkdir(exist_ok=True, parents=True)
    with output.open("x") as stream:
        stream.write(data)
    print(journal.fingerprint(output))
