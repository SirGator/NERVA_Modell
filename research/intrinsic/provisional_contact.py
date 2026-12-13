"""H201. Provisional conduction before the first local weight confirmation.

Replay actual sensor changes and key copies, never the alternative responses.
The evaluation uses all H200 controls and the same frozen H136 tests.
"""
import argparse
import os
from pathlib import Path

import numpy as np
from observatory import journal
from . import contact_hysteresis as h
from .audit import require


class Provisional(h.Hysteresis):
    def step(self, active, copied):
        """Return the pre-update gate for auditing only, or None without a copy."""
        if copied is None:
            return None
        gate = bool(np.any(self.w[copied] >= 2))
        super().step(active, copied)
        if not gate:
            self.on[copied] = self.w[copied] > 0
        return gate


def extend_endpoint(target, model, examples, gates):
    require(h.base.digest(model.w) == target["weights"], "different plastic update")
    outcomes = target["outcomes"]
    result = h.probe.test_contacts(model.on, examples, 1)
    result["focus"] = {key:result["letters"][key]["fired"] for key in h.base.FOCUS}
    outcomes["provisional"] = result
    target["comparison"]["provisional"] = h.probe.compare(outcomes["base"], result)
    target["vs_hysteresis"] = h.probe.compare(outcomes["hysteresis"], result)
    target["provisional_state"] = dict(mask=h.base.digest(model.on),
                                      confirmed=gates.count(True), provisional=gates.count(False),
                                      one_on=int(np.count_nonzero((model.w == 1) & model.on)),
                                      one_off=int(np.count_nonzero((model.w == 1) & ~model.on)))


def recording(directory, name, source, examples, digest, expected):
    # First re-read the pixels and reproduce every H200 control, including
    # damping, the recorded local outputs and the H197/H199 endpoint probes.
    result = h.recording(directory, name, source, examples, digest)
    require(result == expected, "different H200 recording")
    _, audit, rows = h.archive(directory/name, "train")
    ref = directory/f"setup-{name}/contacts.json"
    original = h.k.read(ref)
    require(audit["manifest_sha256"] == result["training"]
            and journal.fingerprint(ref) == result["reference"], "archive changed")
    for arm, branch in result["arms"].items():
        model, gates, copies = Provisional(), [], []
        timeline = original["arms"][arm]["timeline"]
        pending = ["r"]
        selected = [row for row in rows if row["arm"] == arm]
        for i, (row, event) in enumerate(zip(selected, timeline, strict=True)):
            h.base.validate(row, arm, i//17, i%17, pending)
            fields = row["net"]["local"]["active"]
            require(event["copy"] == pending and event["patterns"] == h.base.identity(fields),
                    "copy or visual input changed")
            copied = h.k.PORTS.index(pending[0]) if pending else None
            gates.append(model.step(fields, copied))
            copies.extend(pending)
            require(h.base.digest(model.w) == event["weights"], "window weights")
            pending = row["sent"]
            if (i+1) % 68 == 0:
                checkpoint = str((i+1)//17)
                target = branch["endpoints"][checkpoint]
                extend_endpoint(target, model, examples, gates)
                print(name, arm, checkpoint, "provisional", target["outcomes"]["provisional"]["hits"],
                      flush=True)
        require(not pending and copies == branch["copies"] and len(gates) == branch["windows"] == 136,
                "training history incomplete")
        branch["gates"] = gates
    return result


def pair(a, b):
    x, y = np.zeros((2, h.D), bool)
    x[a], y[b] = True, True
    records = {}
    for course in h.COURSES:
        model = Provisional(1)
        for i, token in enumerate(course, 1):
            model.step(a if token == "A" else b, 0)
            drive = [h.positive.local_response(model.on[0], image) for image in (x, y)]
            require(records.setdefault(course[:i], drive) == drive, "inconsistent prefix")
    return records


def counts(responses):
    states = [int(a >= 8) + 2*int(b >= 8) for a, b in responses]
    return dict(neither=states.count(0), only_a=states.count(1), only_b=states.count(2), both=states.count(3))


def paired(examples, reference, expected):
    result = h.paired(examples, reference)
    require(result == expected, "different H200 synthetic controls")
    records = result["records"]
    shared, single = {}, {}
    for key, record in records.items():
        a, b = key
        shared[key] = len(set(examples[a]) & set(examples[b]))
        new = pair(examples[a], examples[b])
        require(new.keys() == record.keys(), "synthetic sequences")
        for seq, drive in new.items():
            record[seq]["provisional"] = drive
        require(single.setdefault(a, new["A"][0]) == new["A"][0], "single observation consistency")
    result["single"]["provisional"] = dict(drives=single, hits=sum(d >= 8 for d in single.values()))
    for seq, totals in result["totals"].items():
        totals["provisional"] = counts(record[seq]["provisional"] for record in records.values())
    result["shared"] = shared
    result["abab"] = {}
    for group, overlap in (("disjoint", False), ("overlap", True)):
        items = [record["ABAB"] for key, record in records.items() if bool(shared[key]) == overlap]
        result["abab"][group] = dict(pairs=len(items), **{
            rule:counts(item[rule] for item in items) for rule in (*h.RULES, "provisional")})
    return result


def one_feature(shared):
    """Same C in both trials. The extra feature is present only on A, A and B."""
    model = Provisional(1)
    steps = []
    for token in "AABC":
        fields = ["ABC".index(token)]
        if shared and token != "C":
            fields.append(3)
        gate = model.step(fields, 0)
        steps.append(dict(token=token, active=fields, gate=gate, weights=model.w[0,:4].tolist(),
                          on=model.on[0,:4].tolist()))
    return dict(steps=steps, c_on=bool(model.on[0,2]))


def measure(directory):
    ref = directory/"setup-H200/results.json"
    old = h.k.read(ref)
    examples, digest = h.probe.probes(directory/"H136")
    earlier = directory/"setup-H195/positive.json"
    require(old["protocol"] == "H200" and old["source"] == journal.fingerprint(Path(h.__file__))
            and old["plan"] == journal.fingerprint(Path(h.__file__).with_name("H200.md"))
            and old["H136"] == digest and old["H195"] == journal.fingerprint(earlier), "H200 provenance")
    recordings = {name:recording(directory, name, source, examples, digest, old["recordings"][name])
                  for name, source in (("H197", h.base), ("H199", h.damped_contacts))}
    return dict(protocol="H201", source=journal.fingerprint(Path(__file__)),
                plan=journal.fingerprint(Path(__file__).with_name("H201.md")),
                H200=journal.fingerprint(ref), H136=digest, H195=old["H195"], recordings=recordings,
                paired=paired(examples, h.k.read(earlier)["paired"]["records"], old["paired"]),
                one_feature=dict(disjoint=one_feature(False), shared=one_feature(True)))


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    root, output = args.archive.resolve(), args.output.resolve()
    require(not output.exists() and not args.output.is_symlink() and
            (not output.is_relative_to(root) or output.parent == root/"setup-H201"), "preserve archives")
    data = journal.compact(measure(root))
    output.parent.mkdir(exist_ok=True, parents=True)
    with output.open("x") as stream:
        stream.write(data)
    print(journal.fingerprint(output))
