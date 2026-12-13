"""H187. Does a negative context current prevent an otherwise available motor output?

Replay the frozen motor from the measured state, holding arrivals, local firing
and prior output copies fixed. Zero selects slow decay. It does not erase the
motor trace or specify a key. Stop a changed path at the first different
released decision, before an unobserved action could change the next input.
"""
import argparse
import os
from pathlib import Path

from observatory import journal
from . import dendrite, duration_replay, majority_study, spacing_study, tail_motor
from . import terminal_audit as k
from .audit import require
from .long_audit import checked_lines

LABS = {"H183":majority_study, "H186":spacing_study}
GATE, STEPS = 2, 6
K = len(k.PORTS)


def inputs(row):
    """Only physical inputs necessary for the independent motor, without task labels."""
    net = row["net"]
    bins = [dict(motor_arrivals=b["motor_arrivals"], copy=b["copy"]) for b in net["bins"]]
    return dict(executed=row["executed"], net=dict(bins=bins, local=dict(fired=net["local"]["fired"])))


def intervene(values, port, mode):
    """Ablate negative currents only. The reciprocal control explicitly forces fast decay."""
    require(len(values) == K and 0 <= port < K and mode in ("target", "others", "all", "fast"),
            "intervention")
    if mode == "fast":
        require(values[port] >= 0, "reciprocal control requires slow decay")
        return [-1 if j == port else v for j, v in enumerate(values)]
    return [max(0, v) if mode == "all" or (mode == "target") == (j == port) else v
            for j, v in enumerate(values)]


def step(state, exe, data, values, port):
    following, ticks, key = dendrite.motor_window(state, exe, data, values)
    spikes = [i for i, t in enumerate(ticks) if t["motor"][port]]
    record = dict(current=values[port], key=key, ticks=spikes, tail=following["tail"][port],
                  total=sum(sum(t["motor"]) for t in ticks))
    return following, ticks, record


def reference(start, end, exe, rows, data, currents, port):
    states, records = [start], []
    for r, frame, values in zip(rows, data, currents, strict=True):
        state, ticks, record = step(states[-1], exe, frame, values, port)
        net = r["net"]
        require(net["keys"] == ([record["key"]] if record["key"] else [])
                and all(tail_motor.m.same_state(t[field], original[field])
                        for t, original in zip(ticks, net["bins"], strict=True) for field in t),
                "reference motor tick or decoder")
        states.append(state)
        records.append(record)
    require(tail_motor.m.same_state(states[-1], end), "motor endpoint")
    return states, records


def replay(states, observed, exe, data, currents, port, mode, slots):
    """Use the exact original pre-state until a changed sign. No later input after divergence."""
    require(len(states) == STEPS+1 and len(observed) == len(data) == len(currents) == STEPS
            and slots and set(slots) <= set(range(STEPS)),
            "replay bounds")
    state, records, edits, difference = states[0], [], [], None
    for i, values in enumerate(currents):
        changed = intervene(values, port, mode) if i in slots else values
        if changed != values:
            edits.append(dict(slot=i, ports=[j for j in range(K) if changed[j] != values[j]]))
        if edits:
            state, _, record = step(state, exe, data[i], changed, port)
        else:
            state, record = states[i+1], observed[i]
        records.append(record)
        # A proposal behind the external gate is neither sent nor fed back.
        if i >= GATE and record["key"] != observed[i]["key"]:
            difference = i
            break
    return dict(edits=edits, difference=difference, first=records[GATE]["key"], records=records)


def trial(start, end, exe, rows):
    data = [inputs(r) for r in rows]
    currents = [r["net"]["dendritic"]["current"] for r in rows]
    fired = data[1]["net"]["local"]["fired"]
    require(len(data) == STEPS and len(fired) == 1 and 0 <= fired[0] < K
            and all(len(v) == K and all(type(i) is int for i in v) for v in currents), "sensory pathway")
    port = fired[0]
    states, observed = reference(start, end, exe, rows, data, currents, port)

    def run(mode, slots):
        return replay(states, observed, exe, data, currents, port, mode, slots)

    # Each free-window probe is a separate reset to that real pre-state,
    # even when an earlier counterfactual would already have produced a key.
    immediate = []
    for i in range(GATE, STEPS):
        changed = intervene(currents[i], port, "target")
        if changed == currents[i]:
            record = observed[i]
        else:
            _, _, record = step(states[i], exe, data[i], changed, port)
        immediate.append(dict(slot=i, edited=changed != currents[i], result=record))
    return dict(port=port, observed=observed, immediate=immediate, onset=run("target", [1]),
                others=run("others", [1]), sustained=run("target", range(STEPS)),
                all_ports=run("all", range(STEPS)),
                reciprocal=run("fast", [1]) if currents[1][port] >= 0 else None)


def summarize(results):
    silent = [r for r in results if r["observed"][GATE]["key"] is None]
    probe = [(r["observed"][v["slot"]], v) for r in results for v in r["immediate"]]
    slots = []
    for i in range(GATE, STEPS):
        edited = [(a, v) for a, v in probe if v["slot"] == i and a["key"] is None and v["edited"]]
        slots.append(dict(slot=i, silent=sum(a["key"] is None and v["slot"] == i for a, v in probe),
                          edited=len(edited), released=sum(v["result"]["key"] is not None for a, v in edited)))
    return dict(trials=len(results), first_silent=len(silent),
                silent_without_spikes=sum(not r["observed"][GATE]["total"] for r in silent),
                silent_with_proposal=sum(r["observed"][1]["key"] == k.PORTS[r["port"]] for r in silent),
                silent_with_negative=sum(r["observed"][1]["current"] < 0 for r in silent),
                onset_released=sum(r["onset"]["first"] == k.PORTS[r["port"]] for r in silent),
                onset_other_key=sum(r["onset"]["first"] not in (None, k.PORTS[r["port"]]) for r in silent),
                others_changed=sum(r["others"]["difference"] is not None for r in results),
                sustained_released=sum(r["sustained"]["first"] == k.PORTS[r["port"]] for r in silent),
                all_released=sum(r["all_ports"]["first"] == k.PORTS[r["port"]] for r in silent),
                reciprocal_trials=sum(r["reciprocal"] is not None for r in results),
                reciprocal_silenced=sum(r["reciprocal"] is not None and r["reciprocal"]["first"] is None
                                        and r["observed"][GATE]["key"] is not None for r in results),
                free_silent=sum(a["key"] is None for a, _ in probe),
                free_silent_edited=sum(a["key"] is None and b["edited"] for a, b in probe),
                free_released=sum(a["key"] is None and b["result"]["key"] is not None for a, b in probe),
                by_slot=slots)


def measure(root):
    folder = root/"tests"
    meta, audit = (k.read(folder/f) for f in ("meta.json", "audit.json"))
    protocol = meta["protocol"]
    require(protocol in LABS and audit["protocol"] == protocol and audit["replayed"]
            and meta["completed"] and meta["role"] == audit["role"] == "tests"
            and meta["study"] == journal.fingerprint(root/"study.json")
            and audit["manifest_sha256"] == journal.fingerprint(folder/"meta.json"), "audited tests")
    lab = LABS[protocol]
    study = lab.verify(root)
    if protocol == "H186":
        train = k.read(root/"train/audit.json")
        require(train["protocol"] == protocol and train["role"] == "train" and train["replayed"]
                and meta["lessons"] == train["manifest_sha256"] == journal.fingerprint(root/"train/meta.json"),
                "audited teaching")
    rows = checked_lines(folder/"journal.jsonl", meta["hashes"]["journal.jsonl"])
    require(len(rows) == audit["windows"] == STEPS*audit["trials"] == STEPS*16*len(lab.ARMS), "coverage")
    exe = tail_motor.verified(root.parent/"setup-H144")
    results, starts = [], {}
    for i, (run, case) in enumerate(zip(meta["runs"], lab.schedule(), strict=True)):
        batch = rows[STEPS*i:STEPS*(i+1)]
        duration_replay.validate(case, i, STEPS*i, run, batch)
        old, before, tick, binary = lab.origin(root, study, "tests", case.arm)
        require((run["old"], run["before"], run["tick"], run["binary"]) == (old, before, tick, binary)
                and case.gate == GATE and run["save"] == f"tests/states/{case.arm}-{case.part}.nvm"
                and audit["endpoints"][run["save"]]["sha256"] == run["after"], "motor states")
        if old not in starts:
            starts[old] = tail_motor.header(root/old, before)
        end = tail_motor.header(root/run["save"], run["after"])
        require(starts[old]["tick"] == tick, "origin tick")
        result = trial(starts[old], end, exe, batch)
        # Only attach task metadata after all paths have been computed.
        require(k.PORTS[result["port"]] == case.cue, "pathway did not match visual cue")
        results.append(dict(trial=i, arm=case.arm, task=case.task, cue=case.cue, **result))
    require(len(results) == audit["trials"], "incomplete trials")
    arms = {}
    for arm in lab.ARMS:
        group = [r for r in results if r["arm"] == arm]
        arms[arm] = dict(all=summarize(group), wait=summarize([r for r in group if r["task"] % 2]),
                         copy=summarize([r for r in group if not r["task"] % 2]))
    return dict(protocol="H187", experiment=protocol, source=journal.fingerprint(Path(__file__)),
                recording=audit["manifest_sha256"], audit=journal.fingerprint(folder/"audit.json"),
                study=meta["study"], motor=tail_motor.receipt(exe.parent), ports=list(k.PORTS),
                scope="Motor only. Fixed recorded inputs until first released difference. Slots are zero based.",
                windows=len(rows), ticks=32*len(rows), summary=summarize(results), arms=arms, results=results)


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    root = args.archive.resolve()
    require(not args.output.exists() and not args.output.is_symlink() and
            not args.output.resolve().is_relative_to(root), "preserve archive and results")
    report = measure(root)
    data = journal.compact(report)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x") as stream:
        stream.write(data)
    print(report["experiment"], report["summary"])
    print(journal.fingerprint(args.output))
