"""Reconstruct E6 motor inputs at +20 us from recorded spikes and checkpoints."""
import argparse
from collections import defaultdict
import json
from math import exp, fsum
from pathlib import Path
import subprocess

from observatory import journal
from .audit import require
from .context_bound import COPY, EXTRA, MOTOR, PORTS, TRAIN, WIDTHS, projection
from .context_scale import schedule
from .run import KEYS
from .sequence_audit import select

# The Lean bound uses these rational numbers. The decomposition below uses
# binary64 exponentials and measures its error against actual binary32 samples.
ERROR = 1/128
BASE = 13/128


def incoming(graph):
    """Only edges ending on a motor port. Exclude the fixed input triples."""
    projection(graph)
    contacts = defaultdict(list)
    for source, output, value, plastic, delay in graph["edges"]:
        if output in PORTS:
            require(0 <= value <= 1 and delay == 10, "unexpected amplitude or delay")
            contacts[source].append((output, value))
    return contacts


def components(net, prior, contacts, tau, gain):
    """One motor sample. Propagate the preceding measured potential by one step."""
    dt = net["start"] - prior["start"]
    require(dt in (600, 50_000), "motor spacing")
    residual = [x*exp(-dt/tau) for x in prior["drive"]]
    direct = [[] for _ in PORTS]
    added = [[] for _ in PORTS]
    for when, source in net["spikes"]:
        age = net["start"]+20-(when+10)
        if age < 0:
            # Visible consequences at +8 ms are too late for this motor decision.
            require(source < COPY and when <= net["end"] and
                    when-net["start"] in range(5600,8001,600), "late input")
            continue
        require((COPY <= source < MOTOR and age == 10) or (source >= EXTRA and age == 0),
                "unexpected motor pathway")
        for port, weight in contacts.get(source, ()):
            if source >= EXTRA:
                added[port].append(weight)
            else:
                direct[port].append(weight*exp(-age/tau))
    result = []
    for p in PORTS:
        base = residual[p] + fsum(direct[p])
        context = gain * fsum(added[p])
        measured = net["drive"][p]
        error = abs(measured - (base + context))
        require(error <= ERROR, "motor decomposition mismatch")
        sufficient = gain == 1/64 and base <= BASE and len(added[p]) <= 9
        require(not sufficient or measured <= 0.25, "quiet bound violated")
        result.append(dict(carry=residual[p], direct=fsum(direct[p]), inputs=len(added[p]),
                           context=context, measured=measured, error=error, sufficient=sufficient))
    return result


def inspect(folder, binary):
    meta = json.loads((folder/"meta.json").read_text())
    snapshot = folder/"learned.nvm"
    require(meta.get("completed") and meta.get("context") and meta["hidden"] == WIDTHS[-1]
            and meta["layout"] in ("normal","reverse") and meta["motor_tau"] in (50,300)
            and meta["binary"] == journal.fingerprint(binary)
            and meta["checkpoint"] == journal.fingerprint(snapshot)
            and meta["hashes"]["journal.jsonl"] == journal.fingerprint(folder/"journal.jsonl"),
            "wrong recording or binary")
    contacts = incoming(json.loads(subprocess.check_output([binary,"--inspect",snapshot])))
    rows = list(journal.entries(folder))
    plan = list(schedule(meta["seed"]))
    require(len(rows) == len(plan) == TRAIN+96, "incomplete record")
    table = KEYS if meta["layout"] == "normal" else KEYS[::-1]
    gain = 256/WIDTHS[-1] if meta.get("normalize") else 1
    cases = []
    for i in range(TRAIN,len(rows),6):
        goal = "".join(s[3] or "-" for s in plan[i:i+6])
        path = rows[i:i+6]
        actual = "".join(r["sent"] or "-" for r in path)
        steps = []
        for slot, r in enumerate(path):
            net = r["net"]
            choice = select(net["drive"])
            require(r["slot"] == slot and choice == r["port"] == net["choice"]
                    and r["sent"] == (None if choice is None else table[choice]), "motor mismatch")
            if slot:
                values = components(net, path[slot-1]["net"], contacts, meta["motor_tau"], gain)
                steps.append(dict(zip(table, values)))
        cases.append(dict(phase=path[0]["phase"], goal=goal, actual=actual, steps=steps))
    ports = [v for c in cases for s in c["steps"] for v in s.values()]
    rests = [s for c in cases for s in c["steps"][3:]]
    return dict(seed=meta["seed"], gain=gain, motor_tau=meta["motor_tau"], samples=len(ports),
                max_error=max(v["error"] for v in ports), quiet_windows=len(rests),
                bound_ports=sum(v["sufficient"] for s in rests for v in s.values()),
                bound_windows=sum(all(v["sufficient"] for v in s.values()) for s in rests),
                silent_windows=sum(max(v["measured"] for v in s.values()) <= 0.25 for s in rests),
                cases=cases)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--binary", type=Path, required=True)
    args = parser.parse_args()
    print(journal.compact(inspect(args.folder, args.binary.resolve())))
