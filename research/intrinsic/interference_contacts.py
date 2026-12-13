"""H209. Verify continued visual learning and isolate altered copy feedback.

The two offline interventions change only the input to plasticity. Sensory
history, spike readout before learning and motor copies use the recorded stream.
"""
import argparse
from collections import Counter
from copy import deepcopy
import os
from pathlib import Path

import numpy as np
from observatory import journal
from . import feedback_contacts as base, live_contacts as live, terminal_audit as k
from .audit import require
from .boundary_feedback import after_grid, probes, test_contacts
from .local_pattern import patterns
from .sequence_origin import archive, raster

ARMS = ("clean", "erase")
SLOTS = (6,9,12,15)
START = base.local_build.START + 136*32
PARENT = "train/states/view-1.nvm"


def validate(row, arm, index, pending):
    episode, slot = divmod(index, 17)
    base.validate(row, arm, episode, slot, pending)
    expected = ["backspace"] if arm == "erase" and slot in SLOTS else []
    require(arm in ARMS and row["perturb"] == expected, "laboratory key schedule")


def check_interference(rows, records):
    indices = [i for i,row in enumerate(rows) if row["arm"] == "erase" and row["slot"] in SLOTS]
    require(len(indices) == len(records) == 32, "intervention count")
    for i, record in zip(indices, records, strict=True):
        row, nxt = rows[i:i+2]
        require(record["i"] == row["i"] == i and record["trial"] == row["trial"] == nxt["trial"]
                and record["slot"] == row["slot"] and record["episode"] == row["episode"]
                and row["perturb"] == ["backspace"] and record["own"] == row["sent"] == nxt["executed"]
                and record["before"] == row["after"] and record["after"] == nxt["image"]
                and record["changed"] is (row["after"] != nxt["image"])
                and row["captured"] <= record["down"] < record["up"] <= nxt["t"], "intervention record")


def intervention(path, active, pending, *, replace=None, skip_empty=False):
    """Keep the original input for readout. An empty replacement is a real input."""
    port = k.PORTS.index(pending[0]) if pending else None
    before = path.model.on[:, active]
    path.used[:, active] |= before
    path.hits += int(before.sum())
    response = live.observe(path.model, active, port, learn=False)
    for cell in response["fired"]:
        path.spikes[cell] += 1
    if port is not None:
        path.model.copies.append(k.PORTS[port])
        if not (skip_empty and not active):
            path.model.step(active if replace is None else replace, port)
    return response


def effect(previous, row, active, immediate, initial, before, after, examples):
    """Summarize every slot following an own opportunity, including pauses."""
    require(previous["role"] == "own" and previous["trial"] == row["trial"]
            and previous["slot"]+1 == row["slot"] and previous["sent"] == row["executed"],
            "copy timing")
    disturbed = bool(previous["perturb"])
    same = previous["image"] == row["image"]
    own_changed = previous["after"] != previous["image"]
    later_changed = previous["after"] != row["image"]
    require(disturbed or (not later_changed and immediate == active), "unexpected image change")
    require(not same or not active, "change on identical image")
    key = previous["sent"][0] if previous["sent"] else None
    letter = key in examples
    known = key in before["correct"]
    retained = key in after["correct"]
    return dict(index=row["i"], episode=row["episode"], slot=previous["slot"], arrival=row["slot"],
                key=key, disturbed=disturbed, own_changed=own_changed, later_changed=later_changed,
                same=same, cancelled=disturbed and own_changed and same,
                active=len(active), immediate=len(immediate), changed=active != immediate,
                empty=not active, letter=letter, matched=active == examples[key] if letter else None,
                immediate_matched=immediate == examples[key] if letter else None,
                initial=key in initial["correct"], before=known, after=retained,
                prior_drive=before["letters"][key]["drive"] if letter else None,
                after_drive=after["letters"][key]["drive"] if letter else None,
                gained=sorted(set(after["correct"])-set(before["correct"])),
                lost=sorted(set(before["correct"])-set(after["correct"])))


def totals(events):
    copied = [e for e in events if e["key"] is not None]
    return dict(windows=len(events), pauses=len(events)-len(copied), copies=len(copied),
                letters=sum(e["letter"] for e in copied), other=Counter(e["key"] for e in copied if not e["letter"]),
                unseen=sum(not e["own_changed"] for e in copied),
                visible=sum(e["own_changed"] for e in copied),
                same_images=sum(e["same"] for e in events), cancelled=sum(e["cancelled"] for e in events),
                cancelled_copies=sum(e["cancelled"] for e in copied), empty=sum(e["empty"] for e in copied),
                changed=sum(e["changed"] for e in copied),
                matched=sum(e["matched"] is True for e in copied),
                immediate_matched=sum(e["immediate_matched"] is True for e in copied),
                initially_correct=sum(e["initial"] for e in copied),
                still_initial=sum(e["initial"] and e["after"] for e in copied),
                just_before=sum(e["before"] for e in copied),
                still_correct=sum(e["before"] and e["after"] for e in copied),
                direct_losses=sum(e["before"] and not e["after"] for e in copied),
                direct_gains=sum(not e["before"] and e["after"] for e in copied),
                lost=Counter(key for e in copied for key in e["lost"]),
                gained=Counter(key for e in copied for key in e["gained"]))


def snapshot(path, examples, start_counts):
    result = path.snapshot(examples)
    result["new_spikes"] = [end-start for end,start in zip(path.spikes, start_counts, strict=True)]
    return result


def endpoint(actual, restored, skip, initial, examples, counts, checkpoint):
    require(actual.model.copies == restored.model.copies == skip.model.copies, "copy streams differ")
    a, b, c = [snapshot(path, examples, counts) for path in (actual, restored, skip)]
    return dict(original=a, alternative=b, skip_empty=c, comparison=base.compare(a,b),
                skip_comparison=base.compare(a,c), from_start=base.compare(initial,a),
                changed=int(np.count_nonzero(actual.model.w != restored.model.w)),
                changed_mask=int(np.count_nonzero(actual.model.on != restored.model.on)),
                skipped_weights=int(np.count_nonzero(actual.model.w != skip.model.w)),
                skipped_mask=int(np.count_nonzero(actual.model.on != skip.model.on)),
                checkpoint=checkpoint)


def branch(root, parts, arm, rows, audit, origin, examples):
    actual = live.LivePathway()
    actual.model, actual.last, actual.spikes = live.history(root/"start.nvm", START)
    counts = actual.spikes.copy()
    restored, skip = deepcopy(actual), deepcopy(actual)
    initial = current = snapshot(actual, examples, counts)
    timeline, effects, endpoints = [], [], {}
    pending, previous, prior = [], None, "start.nvm"
    for part, run in enumerate(parts):
        require(run["part"] == part and run["count"] == 68 and run["previous"] == pending
                and run["old"] == prior and run["before"] == origin
                and run["tick"] == START+part*68*32 and run["binary"] == "coupled/balanced"
                and run["after"] == audit["endpoints"][run["save"]]["sha256"]
                == journal.fingerprint(root/run["save"]), "block identity")
        for j in range(68):
            idx = run["first"]+j
            row = rows[idx]
            validate(row, arm, part*68+j, pending)
            require(row["i"] == idx, "journal index")
            last = actual.last
            observed = actual.sample(raster(root/"train", row), pending)
            base.verify_response(row["net"], observed, pending)
            require(row["net"]["local"]["confirmed"] is observed["confirmed"], "confirmation flag")
            active = observed["active"]
            immediate = active
            if previous is not None and previous["perturb"]:
                immediate = patterns(last, after_grid(root/"train", previous))
            intervention(restored, active, pending, replace=immediate)
            intervention(skip, active, pending, skip_empty=True)
            if row["slot"] >= 7:
                before = current
                if pending:
                    current = test_contacts(actual.model.on, examples, 1)
                event = effect(previous, row, active, immediate, initial, before, current, examples)
                event.update({field:observed[field] for field in ("up","down","formed","removed","confirmed")})
                event.update(before_contacts=before["contacts"], after_contacts=current["contacts"])
                require(event["after_contacts"]-event["before_contacts"] == event["formed"]-event["removed"],
                        "conducting count")
                effects.append(event)
            timeline.append(dict(image=row["image"], sensor=row["sensor"], after=row["after"], copy=pending,
                                 network=base.neural_identity(row["net"]), proposal=row["net"]["keys"],
                                 sent=row["sent"], perturb=row["perturb"], **actual.events[-1]))
            pending, previous = row["sent"], row
        live.check_state(root/run["save"], run["tick"]+68*32, actual)
        require(run["pending"] == pending == [], "pending feedback")
        prior, origin = run["save"], run["after"]
        end = endpoint(actual, restored, skip, initial, examples, counts, origin)
        require(end["original"]["letters"] == current["letters"], "missing copy probe")
        if arm == "clean":
            require(end["original"] == end["alternative"], "control intervention altered clean history")
        endpoints[str(4*(part+1))] = end
    require(len(effects) == 80 and sum(e["disturbed"] for e in effects) == 32*int(arm == "erase")
            and [e["key"] for e in effects if e["key"]] == actual.model.copies, "own action coverage")
    groups = dict(all=effects, scheduled=[e for e in effects if e["slot"] in SLOTS],
                  unscheduled=[e for e in effects if e["slot"] not in SLOTS],
                  disturbed=[e for e in effects if e["disturbed"]],
                  empty=[e for e in effects if e["empty"]], cancelled=[e for e in effects if e["cancelled"]])
    return dict(initial=initial, endpoints=endpoints, timeline=timeline, copies=actual.model.copies,
                effects=effects, totals={name:totals(events) for name,events in groups.items()})


def measure(root):
    runs, audit, rows = archive(root, "train")
    require(root.name == "H209" and audit["windows"] == len(rows) == 272
            and sorted(r["first"] for r in runs) == [0,68,136,204], "training coverage")
    check_interference(rows, audit["interference"])
    parent = root.parent/"H203"
    old = k.read(parent/"train/audit.json")
    origin = journal.fingerprint(root/"start.nvm")
    start = old["endpoints"][PARENT]
    require(old["protocol"] == "H203" and old["role"] == "train" and old["replayed"]
            and old["manifest_sha256"] == journal.fingerprint(parent/"train/meta.json")
            and start["sha256"] == origin == journal.fingerprint(parent/PARENT)
            and start["tick"] == START and not start["last_action"], "H203 parent")
    examples, reference = probes(root.parent/"H136")
    arms = {}
    for arm in ARMS:
        parts = sorted((r for r in runs if r["arm"] == arm), key=lambda r:r["part"])
        require(len(parts) == 2, "missing branch")
        arms[arm] = branch(root, parts, arm, rows, audit, origin, examples)
    a, b = (arms[key] for key in ARMS)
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
    return dict(protocol="H209", source=journal.fingerprint(Path(__file__)), parent=origin,
                plan=journal.fingerprint(Path(__file__).with_name("H209.md")),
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
        for step, end in record["endpoints"].items():
            print(arm, step, [(end[rule]["hits"], end[rule]["contacts"], end[rule]["used"])
                              for rule in ("original","alternative","skip_empty")])
    print(journal.fingerprint(args.output))
