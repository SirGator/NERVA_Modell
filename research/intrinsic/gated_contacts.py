"""H211. Audit H210 learning in the two H209 interference conditions.

The immediate-image control applies the gate to the replacement features.
The ungated control uses H209 on the observed features. Both retain every
actual input for readout and every physical key copy for inhibition.
"""
import argparse
from copy import deepcopy
import os
from pathlib import Path

from observatory import journal
from . import evidence_replay as evidence, feedback_contacts as base
from . import interference_contacts as ref, live_contacts as live, terminal_audit as k
from .audit import require
from .boundary_feedback import after_grid, probes, test_contacts
from .local_pattern import patterns
from .sequence_origin import archive, raster


def controls(actual):
    """Begin both local counterfactuals at the identical H203 view8 state."""
    restored, ungated = deepcopy(actual), deepcopy(actual)
    ungated.model = live.LiveContacts()
    ungated.model.w[:] = actual.model.w
    ungated.model.on[:] = actual.model.on
    return restored, ungated


def step(actual, restored, ungated, grid, pending, immediate=None):
    last = actual.last
    obs = actual.sample(grid, pending)
    active = obs["active"]
    replacement = active if immediate is None else patterns(last, immediate)
    # Guarded.step sees replacement even if the original image stayed still.
    ref.intervention(restored, active, pending, replace=replacement)
    ref.intervention(ungated, active, pending)
    require((obs["confirmed"] is not None) == bool(pending and active), "learning gate")
    if not active or not pending:
        require(all(obs[key] == 0 for key in ("up","down","formed","removed")), "passive update")
    return obs, replacement


def endpoint(actual, restored, ungated, initial, examples, counts, checkpoint):
    result = ref.endpoint(actual, restored, ungated, initial, examples, counts, checkpoint)
    for old, new in (("skip_empty","ungated"), ("skip_comparison","ungated_comparison"),
                     ("skipped_weights","ungated_weights"), ("skipped_mask","ungated_mask")):
        result[new] = result.pop(old)
    return result


def branch(root, parts, arm, rows, audit, origin, examples):
    actual = evidence.field(root/"start.nvm", ref.START)
    restored, ungated = controls(actual)
    counts = actual.spikes.copy()
    initial = current = ref.snapshot(actual, examples, counts)
    timeline, effects, endpoints = [], [], {}
    pending, previous, prior = [], None, "start.nvm"
    for part, run in enumerate(parts):
        require(run["part"] == part and run["count"] == 68 and run["previous"] == pending
                and run["old"] == prior and run["before"] == origin
                and run["tick"] == ref.START+part*68*32 and run["binary"] == "coupled/balanced"
                and run["after"] == audit["endpoints"][run["save"]]["sha256"]
                == journal.fingerprint(root/run["save"]), "block identity")
        for j in range(68):
            idx = run["first"]+j
            row = rows[idx]
            ref.validate(row, arm, part*68+j, pending)
            require(row["i"] == idx, "journal index")
            immediate = after_grid(root/"train", previous) if previous and previous["perturb"] else None
            observed, replacement = step(actual, restored, ungated, raster(root/"train", row), pending, immediate)
            base.verify_response(row["net"], observed, pending)
            require(row["net"]["local"]["confirmed"] is observed["confirmed"], "confirmation flag")
            if row["slot"] >= 7:
                before = current
                if pending:
                    current = test_contacts(actual.model.on, examples, 1)
                event = ref.effect(previous, row, observed["active"], replacement, initial, before, current, examples)
                event.update({field:observed[field] for field in ("up","down","formed","removed","confirmed")})
                event.update(before_contacts=before["contacts"], after_contacts=current["contacts"])
                require(event["after_contacts"]-event["before_contacts"] == event["formed"]-event["removed"],
                        "conducting count")
                if event["empty"]:
                    require(before["letters"] == current["letters"], "empty input changed recognition")
                effects.append(event)
            timeline.append(dict(image=row["image"], sensor=row["sensor"], after=row["after"], copy=pending,
                                 network=base.neural_identity(row["net"]), proposal=row["net"]["keys"],
                                 sent=row["sent"], perturb=row["perturb"], **actual.events[-1]))
            pending, previous = row["sent"], row
        live.check_state(root/run["save"], run["tick"]+68*32, actual)
        require(run["pending"] == pending == [], "pending feedback")
        prior, origin = run["save"], run["after"]
        end = endpoint(actual, restored, ungated, initial, examples, counts, origin)
        require(end["original"]["letters"] == current["letters"], "missing copy probe")
        if arm == "clean":
            require(end["original"] == end["alternative"], "control intervention altered clean history")
        if not any(e["key"] and e["empty"] for e in effects):
            require(end["original"] == end["ungated"], "divergence without an empty copy")
        endpoints[str(4*(part+1))] = end
    require(len(effects) == 80 and sum(e["disturbed"] for e in effects) == 32*int(arm == "erase")
            and [e["key"] for e in effects if e["key"]] == actual.model.copies, "own action coverage")
    groups = dict(all=effects, scheduled=[e for e in effects if e["slot"] in ref.SLOTS],
                  unscheduled=[e for e in effects if e["slot"] not in ref.SLOTS],
                  disturbed=[e for e in effects if e["disturbed"]],
                  empty=[e for e in effects if e["empty"]], cancelled=[e for e in effects if e["cancelled"]])
    return dict(initial=initial, endpoints=endpoints, timeline=timeline, copies=actual.model.copies,
                effects=effects, totals={name:ref.totals(events) for name,events in groups.items()})


def measure(root):
    runs, audit, rows = archive(root, "train")
    require(root.name == "H211" and audit["windows"] == len(rows) == 272
            and sorted(r["first"] for r in runs) == [0,68,136,204], "training coverage")
    ref.check_interference(rows, audit["interference"])
    parent = root.parent/"H203"
    old = k.read(parent/"train/audit.json")
    origin = journal.fingerprint(root/"start.nvm")
    start = old["endpoints"][ref.PARENT]
    require(old["protocol"] == "H203" and old["role"] == "train" and old["replayed"]
            and old["manifest_sha256"] == journal.fingerprint(parent/"train/meta.json")
            and start["sha256"] == origin == journal.fingerprint(parent/ref.PARENT)
            and start["tick"] == ref.START and not start["last_action"], "H203 parent")
    examples, reference = probes(root.parent/"H136")
    arms = {}
    for arm in ref.ARMS:
        parts = sorted((r for r in runs if r["arm"] == arm), key=lambda r:r["part"])
        require(len(parts) == 2, "missing branch")
        arms[arm] = branch(root, parts, arm, rows, audit, origin, examples)
    a, b = (arms[key] for key in ref.ARMS)
    require(a["initial"] == b["initial"], "unequal origins")
    divergence = base.first_equalities(a["timeline"], b["timeline"],
            ("image","sensor","after","copy","proposal","sent","network","patterns","local",
             "weights","mask","confirmed","drive","fired","contacts","used"))
    for key in ("image","sensor","sent","executed","local"):
        first = divergence["copy" if key == "executed" else key]["first"]
        require(audit["first_change"][key] == (None if first is None else first["index"]),
                "first difference disagrees with training audit")
    comparisons = {step:base.compare(a["endpoints"][step]["original"], b["endpoints"][step]["original"])
                   for step in ("4","8")}
    return dict(protocol="H211", source=journal.fingerprint(Path(__file__)), parent=origin,
                plan=journal.fingerprint(Path(__file__).with_name("H211.md")),
                training=audit["manifest_sha256"], audit=journal.fingerprint(root/"train/audit.json"),
                reference=reference, ports=list(k.PORTS), arms=arms, comparisons=comparisons, divergence=divergence)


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
    content = journal.compact(result)
    args.output.parent.mkdir(exist_ok=True, parents=True)
    with args.output.open("x") as stream:
        stream.write(content)
    for arm, record in result["arms"].items():
        for epoch, end in record["endpoints"].items():
            print(arm, epoch, [(end[rule]["hits"], end[rule]["contacts"], end[rule]["used"])
                               for rule in ("original","alternative","ungated")])
    print(journal.fingerprint(args.output))
