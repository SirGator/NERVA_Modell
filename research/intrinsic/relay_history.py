"""H212. Exchange only the recorded L relay in one blocked proposal window.

The H135 motor executable advances one continuous motor history. Neither the
alternative keys nor the resulting states go to a guest or a live network.
"""
import argparse
from copy import deepcopy
import json
import os
from pathlib import Path
import subprocess

import numpy as np
from observatory import journal
from . import local_motor as m
from .audit import require
from .sequence_origin import archive

FIRST, PULSE, CHOICE = 136, 188, 200
STOP = CHOICE-FIRST+1
TICK = 24880
L = m.PORTS.index("l")
NAMES = ("H209", "H211")


def ranks(ticks, arrivals):
    spikes = m.matrix(ticks, "motor", 1)
    incoming = np.asarray(arrivals)
    winner = m.decode(spikes, incoming)
    values = {}
    for p,key in enumerate(m.PORTS):
        js = np.flatnonzero(spikes[:,p]).tolist()
        values[key] = (len(js), -js[0] if js else -32, int(incoming[:,p].sum()))
    ordered = sorted(values, key=values.get, reverse=True)
    ranking = []
    for key in ordered:
        n,t,a = values[key]
        ranking.append(dict(key=key, rank=1+sum(v > values[key] for v in values.values()),
                            spikes=n, first=-t if n else None, arrivals=a))
    return dict(winner=winner, ranking=ranking)


def exchange(rows, windows, other_rows, other):
    """Only inputs up to the different free choice are comparable."""
    require(len(rows) == len(other_rows) == len(windows) == len(other) == STOP, "prefix length")
    switched = deepcopy(windows)
    for j,(a,b,x,y) in enumerate(zip(rows,other_rows,windows,other,strict=True)):
        i = j+FIRST
        require(a["i"] == b["i"] == i and all(a[k] == b[k] for k in
                ("image","sensor","executed","external","perturb","role","task"))
                and (a["sent"] != b["sent"]) == (i == CHOICE), "unmatched physical history")
        require(x["arrivals"] == y["arrivals"], "different core arrivals")
        if i == PULSE:
            require(a["role"] == "observe" and not a["sent"] and
                    set(x["fired"]) ^ set(y["fired"]) == {L}, "blocked L volley")
            switched[j]["fired"] = sorted(set(x["fired"]) ^ {L})
        if i == CHOICE:
            require(a["role"] == "own" and not x["fired"] and not y["fired"], "choice relay")
        require(switched[j] == y, "another relay differs")
    return switched


def simulate(exe, state, windows, tick=TICK):
    payload = dict(initial=state, tick=tick, windows=windows, coupled=True, learning=True)
    out = json.loads(subprocess.check_output([exe], input=journal.compact(payload).encode()))
    require(len(out) == len(windows), "motor coverage")
    return out


def original(root, exe):
    runs, audit, rows = archive(root, "train")
    run, = [r for r in runs if r["arm"] == "erase" and r["part"] == 0]
    require((run["first"],run["count"],run["old"],run["tick"]) == (FIRST,68,"start.nvm",TICK)
            and audit["endpoints"][run["save"]]["sha256"] == run["after"], "erase checkpoint")
    start = m.motors(root/run["old"], run["before"], TICK, m.N)
    end = m.motors(root/run["save"], run["after"], TICK+32*68, m.N)
    batch = rows[FIRST:FIRST+68]
    windows = [m.prepare(row, TICK+32*j, True) for j,row in enumerate(batch)]
    out = simulate(exe, start, windows)
    require(m.same_state(out[-1]["observed_end"], end), "motor endpoint")
    for j,(row,window,result) in enumerate(zip(batch,windows,out,strict=True)):
        tick = TICK+32*j
        m.check_window(row, window, result, tick, True, True, m.anchor(tick+32))
    stamp = dict(training=audit["manifest_sha256"], audit=journal.fingerprint(root/"train/audit.json"),
                 start=run["before"], end=run["after"], verified_ticks=len(batch)*32)
    return stamp,start,batch[:STOP],windows[:STOP],out[:STOP]


def cell_summary(ticks, end):
    state = end[L]
    return dict(spikes=[j for j,t in enumerate(ticks) if t["motor"][L]],
                maintenance=[dict(sub=j, tick=t["tick"], current=t["current"][L])
                             for j,t in enumerate(ticks) if t["maintenance"]],
                **{k:state[k] for k in ("membrane_potential","intrinsic_current","last_update",
                    "last_spike","spike_count","activity_trace","input_trace","refractory_until")})


def swap_current(state, other):
    """Separate one-window diagnostic from the observed end of 199."""
    fork = deepcopy(state)
    fork[L]["intrinsic_current"] = other[L]["intrinsic_current"]
    return fork


def direction(exe, source, partner):
    _,start,rows,windows,originals = source
    _,other_start,targets,other,expected = partner
    require(m.same_state(start, other_start), "different origins")
    changed = exchange(rows, windows, targets, other)
    out = simulate(exe, start, changed)
    states, timeline = [], []
    for j,(pair,ref,original) in enumerate(zip(out,expected,originals,strict=True)):
        ticks = pair["observed"]
        end = pair["observed_end"]
        require(m.same_state(ticks, ref["observed"]) and m.same_state(end, ref["observed_end"]),
                "partner ticks or end state")
        rank = ranks(ticks, changed[j]["arrivals"])
        winner = rank["winner"]
        require(([] if winner is None else [winner]) == targets[j]["net"]["keys"], "partner proposal")
        diffs = [key for key,a,b in zip(m.PORTS,original["observed_end"],end,strict=True)
                 if not m.same_state(a,b)]
        require(set(diffs) <= {"l"}, "another motor changed")
        if diffs:
            states.append(j+FIRST)
        if j+FIRST >= PULSE:
            timeline.append(dict(i=j+FIRST, role=rows[j]["role"], sent=rows[j]["sent"],
                                 original=rows[j]["net"]["keys"], exchanged=winner,
                                 fired=[m.PORTS[p] for p in windows[j]["fired"]],
                                 local_drive=rows[j]["net"]["local"]["drive"][L],
                                 cell=cell_summary(original["observed"], original["observed_end"]),
                                 rank=ranks(original["observed"], windows[j]["arrivals"])["ranking"]))
    last = originals[-2]["observed_end"]
    fork = swap_current(last, expected[-2]["observed_end"])
    tick = TICK+32*(STOP-1)
    probe = simulate(exe, fork, [windows[-1]], tick)[0]
    control = simulate(exe, last, [windows[-1]], tick)[0]
    require(m.same_state(control, originals[-1]), "one-window restart")
    current = ranks(probe["observed"], windows[-1]["arrivals"])
    current.update(cell=cell_summary(probe["observed"], probe["observed_end"]))
    return dict(verified_partner_ticks=32*len(out), verified_partner_states=len(out),
                different_l_states=states, timeline=timeline, current_only=current)


def measure(directory):
    dest = directory/"setup-H135-checked"
    build = m.provenance(dest)
    require(m.read(dest/"build.json") == build, "motor binary or dependencies changed")
    exe = dest/m.NAME
    cases = {name:original(directory/name, exe) for name in NAMES}
    require(cases["H209"][0]["start"] == cases["H211"][0]["start"] ==
            journal.fingerprint(directory/"H203/train/states/view-1.nvm"), "H203 view8 origin")
    results = {a:direction(exe,cases[a],cases[b]) for a,b in (NAMES,NAMES[::-1])}
    return dict(protocol="H212", source=journal.fingerprint(Path(__file__)),
                plan=journal.fingerprint(Path(__file__).with_name("H212.md")), build=build,
                archives={key:value[0] for key,value in cases.items()}, results=results)


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    root, output = args.archive.resolve(), args.output.resolve()
    require(not output.exists() and not args.output.is_symlink() and
            (not output.is_relative_to(root) or output.parent == root/"setup-H212"), "preserve archives")
    data = journal.compact(measure(root))
    output.parent.mkdir(exist_ok=True, parents=True)
    with output.open("x") as stream:
        stream.write(data)
    print(journal.fingerprint(output))
