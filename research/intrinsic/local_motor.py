"""H135. Check each recorded motor tick and switch only the local projection.

python -B -m intrinsic.local_motor ARCHIVE PRIVATE build
Repeat with train and tests. The switched state is discarded after every window.
Upstream arrivals and local firing are measured inputs. No VM or task feedback.
"""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

import numpy as np

from observatory import journal
from .audit import require
from .hundred_controls import change, memory_limit
from .long_audit import checked_lines
from .route_regulation import decode, motors, same_state
from .terminal_audit import COMMANDS, N, PORTS, read


ROOT = Path(__file__).resolve().parents[1]
NAME = "reentry_motor"
SOURCE = ROOT/"examples"/(NAME+".rs")
START = 20_528
ANCHOR = 4144
PORT_COUNT = len(PORTS)
TICKS = 32


def provenance(dest):
    return {f.name: journal.fingerprint(f) for f in
            (SOURCE, ROOT/"Cargo.lock", ROOT/"Cargo.toml", dest/NAME)}


def build(dest):
    require(not (dest/"build.json").exists(), "use a fresh private build directory")
    target = dest/"target"
    with TemporaryDirectory(dir=dest) as tmp:
        work = Path(tmp)
        manifest = (ROOT/"Cargo.toml").read_text()
        for path in ("../../NERVA", "../Modell", "../nerva-qemu"):
            manifest = change(manifest, json.dumps(path), json.dumps(str((ROOT/path).resolve()), ensure_ascii=False))
        (work/"Cargo.toml").write_text(manifest)
        shutil.copyfile(ROOT/"Cargo.lock", work/"Cargo.lock")
        (work/"examples").mkdir()
        shutil.copyfile(SOURCE, work/"examples"/SOURCE.name)
        for task in ("test", "build"):
            subprocess.run(["cargo", task, "--offline", "--release", "--locked", "-j2", "--example", NAME],
                           env=dict(os.environ, CARGO_TARGET_DIR=str(target), RUST_TEST_THREADS="2"),
                           cwd=work, check=True)
        shutil.copy2(target/"release/examples"/NAME, dest)
    journal.store(dest/"build.json", provenance(dest))


def anchor(tick):
    return (tick - (tick-ANCHOR) % 10)*10_000


def verify_state(state, last):
    require([c["id"] for c in state] == [N+256, N+257]+[N+256+2*k for k in range(2, 29)]
            and all(c["last_homeostasis_update"] == last for c in state), "motor order or clock")


def matrix(bins, key, upper):
    data = np.asarray([b[key] for b in bins])
    require(data.shape == (TICKS, PORT_COUNT) and data.dtype.kind in "iu" and
            data.min() >= 0 and data.max() <= upper, f"invalid {key}")
    return data


def prepare(row, tick, coupled):
    net = row["net"]
    bins, local = net["bins"], net["local"]
    fired = local["fired"]
    require((net["start"], net["end"]) == (tick*10_000+1, (tick+TICKS)*10_000) and
            local["coupled"] is coupled and isinstance(fired, list) and
            all(type(p) is int and 0 <= p < PORT_COUNT for p in fired) and
            sorted(set(fired)) == fired, f"timing or ports at window {row['i']}")
    return dict(arrivals=matrix(bins, "motor_arrivals", 256).tolist(), fired=fired)


def check_window(row, window, result, tick, coupled, learning, last):
    bins = row["net"]["bins"]
    old = np.asarray(window["arrivals"])
    source = window["fired"]
    mask = np.zeros_like(old)
    mask[1:9, source] = 1
    expected = list(range(tick+1, tick+1+TICKS))
    updates = [learning and (t-ANCHOR) % 10 == 0 for t in expected]
    choices, trains = {}, {}
    for branch, on in (("observed", coupled), ("switched", not coupled)):
        data, state = result[branch], result[branch+"_end"]
        relay = matrix(data, "relay", 1)
        spikes = matrix(data, "motor", 1)
        require([b["tick"] for b in data] == expected and [b["maintenance"] for b in data] == updates and
                np.array_equal(relay, mask*int(on)) and not np.any((old+relay == 0) & spikes),
                f"{branch} clock, relay or unexplained spike at {row['i']}")
        verify_state(state, last)
        require(same_state(data[-1]["current"], [c["intrinsic_current"] for c in state]),
                "end current")
        # Relay counts are deliberately excluded from the old tie breaker.
        key = decode(spikes, old)
        label = "coupled" if on else "muted"
        choices[label] = key
        trains[label] = spikes
        if branch == "observed":
            require(np.array_equal(matrix(bins, "relay", 1), relay) and
                    np.array_equal(matrix(bins, "motor", 1), spikes) and
                    np.array_equal(spikes.sum(axis=0), row["net"]["motor"]) and
                    same_state([b["current"] for b in bins], [b["current"] for b in data]) and
                    row["net"]["keys"] == ([] if key is None else [key]),
                    f"recorded relay, motor, current or internal choice at {row['i']}")
    if not source:
        require(same_state(result["observed_end"], result["switched_end"]) and
                same_state(result["observed"], result["switched"]), "empty fork")
    else:
        for i in set(range(PORT_COUNT))-set(source):
            require(same_state(result["observed_end"][i], result["switched_end"][i]) and
                    np.array_equal(trains["coupled"][:, i], trains["muted"][:, i]),
                    "another motor changed")
    target = None
    if row["role"] == "observe" and 1 <= row["slot"] <= 2+row["task"] % 2:
        target = COMMANDS[row["task"] % 2][row["slot"]-1]
    changes = np.flatnonzero((trains["coupled"] != trains["muted"]).any(axis=1))
    require(not changes.size or changes[0] >= 1, "premature relay effect")
    report = {k: row[k] for k in ("i", "arm", "trial", "episode", "slot", "task", "role", "sent")}
    report.update(tick=tick, observed="coupled" if coupled else "muted", target=target,
                  fired=[PORTS[p] for p in source], keys=choices, maintenance=sum(updates),
                  spike_counts={k: v.sum(axis=0).tolist() for k, v in trains.items()},
                  first_changed_sub=int(changes[0]) if changes.size else None,
                  changed_motor_bins=int((trains["coupled"] != trains["muted"]).sum()),
                  changed_choice=choices["coupled"] != choices["muted"],
                  changed_state=not same_state(result["observed_end"], result["switched_end"]))
    return report


def replay(dest, run, rows, initial, end, learning, coupled, output=None):
    tick = run["tick"]
    verify_state(initial, anchor(tick))
    windows = [prepare(r, tick+i*TICKS, coupled) for i, r in enumerate(rows)]
    payload = dict(initial=initial, windows=windows, tick=tick, learning=learning, coupled=coupled)
    result = json.loads(subprocess.check_output([dest/NAME], input=journal.compact(payload).encode()))
    require(len(result) == len(windows) and same_state(result[-1]["observed_end"], end),
            f"complete checkpoint motor state for {run['save']}")
    reports = []
    for i, (row, window, pair) in enumerate(zip(rows, windows, result, strict=True)):
        start = tick+i*TICKS
        last = anchor(start+TICKS if learning else tick)
        reports.append(check_window(row, window, pair, start, coupled, learning, last))
    if output:
        journal.store(output, dict(run=run["save"], ports=PORTS, inputs=payload, pairs=result))
    return reports


def reference(root, dest):
    """Before H135, check sustained H131 learning and a separate frozen test."""
    require(read(dest/"build.json") == provenance(dest), "unverified build")
    # Equal count and first time make the legacy input sum decisive.
    spikes = np.zeros((TICKS, PORT_COUNT), dtype=int)
    spikes[1, :2] = 1
    arrivals = spikes*53
    require(decode(spikes, arrivals) is None, "tied motor choices")
    arrivals[1, 0] += 1
    require(decode(spikes, arrivals) == PORTS[0], "legacy tie breaker")
    parent = root.parent/"H131"
    for phase, index in (("train", 1), ("tests", 4)):
        folder = parent/phase
        meta, audit = read(folder/"meta.json"), read(folder/"audit.json")
        require(audit["replayed"] and audit["manifest_sha256"] == journal.fingerprint(folder/"meta.json"),
                "H131 provenance")
        run = meta["runs"][index]
        first, stop = run["first"], run["first"]+run["count"]
        rows = checked_lines(folder/"journal.jsonl", meta["hashes"]["journal.jsonl"],
                             lambda i: first <= i < stop)
        require(len(rows) == run["count"], "missing H131 windows")
        for r in rows:
            r["net"]["local"] = dict(fired=[], coupled=False)
            for b in r["net"]["bins"]:
                b["relay"] = [0]*PORT_COUNT
        initial = motors(parent/run["old"], run["before"], run["tick"], N)
        end = motors(parent/run["save"], run["after"], run["tick"]+TICKS*len(rows), N)
        replay(dest, run, rows, initial, end, phase == "train", False)
        print("verified H131", run["save"], len(rows), "windows", flush=True)


def schedule(rows, run, arm, part, test, j):
    previous = run["previous"]
    for i, row in enumerate(rows):
        slot = i if test else i % 16
        ep = part if test else 4*part+i//16
        trial = 4*j+part if test else 8*j+ep
        task = (8, 9, 12, 13)[ep] if test else (8, 9, 9, 8)[ep % 4]
        role = ("preview" if test and slot == 0 else
                "observe" if not test and slot < 6 else "own")
        demo = task % 2 if role == "observe" else -1
        expected = COMMANDS[demo][slot:slot+1] if demo >= 0 else []
        sent = row["net"]["keys"] if role == "own" else []
        require((row["arm"], row["episode"], row["trial"], row["slot"], row["task"], row["role"],
                 row["demo_task"], row["external"], row["executed"], row["sent"]) ==
                (arm, ep, trial, slot, task, role, demo, expected, previous, sent), f"history at {row['i']}")
        previous = sent
    require(previous == run["pending"], "last action")


def summarize(rows):
    observed = rows[0]["observed"]
    letters = [r for r in rows if r["target"] is not None]

    def count(group):
        return dict(windows=len(group), firing=sum(bool(r["fired"]) for r in group),
                    local_spikes=sum(len(r["fired"]) for r in group),
                    changed_state=sum(r["changed_state"] for r in group),
                    changed_spikes=sum(r["changed_motor_bins"] > 0 for r in group),
                    changed_choice=sum(r["changed_choice"] for r in group),
                    actual_choices=sum(r["keys"][observed] is not None for r in group),
                    sent=sum(bool(r["sent"]) for r in group))

    roles = {role: count([r for r in rows if r["role"] == role]) for role in sorted({r["role"] for r in rows})}
    letters_report = count(letters)
    matched = [r for r in letters if r["fired"] == [r["target"]]]
    letters_report.update(unique_correct=len(matched),
                          any_correct=sum(r["target"] in r["fired"] for r in letters),
                          correct={k: sum(r["keys"][k] == r["target"] for r in letters)
                                   for k in ("coupled", "muted")},
                          unique_and_correct={k: sum(r["keys"][k] == r["target"] for r in matched)
                                              for k in ("coupled", "muted")},
                          gained=sum(r["changed_choice"] and r["keys"]["coupled"] == r["target"]
                                     for r in letters),
                          lost=sum(r["changed_choice"] and r["keys"]["muted"] == r["target"]
                                   for r in letters))
    return dict(observed=observed, total=count(rows), roles=roles, letters=letters_report,
                ticks=TICKS*len(rows), maintenance=sum(r["maintenance"] for r in rows))


def sealed(root, phase):
    meta = read(root/phase/"meta.json")
    require(meta.get("completed") and (meta["protocol"], meta["role"], meta["study"]) ==
            ("H135", phase, journal.fingerprint(root/"study.json")), "unsealed or wrong archive")
    return meta


def audit(root, dest, phase):
    output = dest/(phase+".json")
    require(not output.exists() and read(dest/"build.json") == provenance(dest), "output or build identity")
    prior = root.parent/"H131"
    audit131 = read(prior/"train/audit.json")
    path131 = "train/states/poisson-1.nvm"
    parent = audit131["endpoints"][path131]
    study = read(root/"study.json")
    require(study["study"] == "H135" and study["parent"] == parent and parent["tick"] == START and
            audit131["replayed"] and audit131["manifest_sha256"] == journal.fingerprint(prior/"train/meta.json")
            and parent["sha256"] == study["artifacts"]["start.nvm"] == journal.fingerprint(prior/path131),
            "H131 origin")
    test = phase == "tests"
    train = sealed(root, "train")
    meta = sealed(root, phase)
    profiles = ("coupled", "muted")
    arms = [a+str(n) for a in profiles for n in (4, 8)] if test else profiles
    parts, windows = (4, 17) if test else (2, 64)
    all_rows = checked_lines(root/phase/"journal.jsonl", meta["hashes"]["journal.jsonl"])
    require(len(all_rows) == len(arms)*parts*windows and len(meta["runs"]) == len(arms)*parts,
            "incomplete series")
    if test:
        report = read(dest/"train.json")
        require(report["meta_sha256"] == journal.fingerprint(root/"train/meta.json") and
                report["build"] == provenance(dest), "unverified training archive")
    reports, archives, summary = [], [], {}
    for j, arm in enumerate(arms):
        profile = arm[:-1] if test else arm
        coupled = profile == "coupled"
        binary = profile + ("/hold" if test else "/balanced")
        require(journal.fingerprint(root/binary) == study["artifacts"][binary], "model identity")
        group = []
        if test:
            index = int(arm[-1])//4-1
            prev, = (r for r in train["runs"] if (r["arm"], r["part"]) == (profile, index))
            old, before, previous = prev["save"], prev["after"], prev["pending"]
            tick = START+2048*(index+1)
        else:
            old, before, previous, tick = "start.nvm", parent["sha256"], parent["last_action"], START
        state = motors(root/old, before, tick, N)
        for part in range(parts):
            i = j*parts+part
            r = meta["runs"][i]
            save = f"{phase}/states/{arm}-{part}.nvm"
            require((r["first"], r["arm"], r["part"], r["count"], r["tick"], r["binary"],
                     r["old"], r["before"], r["save"], r["previous"]) ==
                    (i*windows, arm, part, windows, tick, binary, old, before, save, previous),
                    "checkpoint identity")
            rows = all_rows[i*windows:(i+1)*windows]
            schedule(rows, r, arm, part, test, j)
            end = motors(root/save, r["after"], tick+TICKS*windows, N)
            path = dest/f"{phase}-{arm}-{part}.json.gz"
            group.extend(replay(dest, r, rows, state, end, not test, coupled, path))
            archives.append(dict(name=path.name, sha256=journal.fingerprint(path),
                                 before=r["before"], after=r["after"], first=r["first"], count=windows))
            if not test:
                state, tick, old, before, previous = end, tick+TICKS*windows, save, r["after"], r["pending"]
        summary[arm] = summarize(group)
        require(summary[arm]["letters"]["windows"] == (0 if test else 20), "letter windows")
        reports.extend(group)
        print(arm, journal.compact(summary[arm]), flush=True)
    journal.store(output, dict(protocol="H135", phase=phase, build=provenance(dest),
                               source=journal.fingerprint(Path(__file__)), study_sha256=meta["study"],
                               meta_sha256=journal.fingerprint(root/phase/"meta.json"),
                               journal_sha256=meta["hashes"]["journal.jsonl"], parent=parent, ports=PORTS,
                               archives=archives, summary=summary, windows=reports))


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("private", type=Path)
    cli.add_argument("phase", choices=("build", "reference", "train", "tests"))
    args = cli.parse_args()
    memory_limit(100_000_000)
    root, dest = args.archive.resolve(), args.private.resolve()
    if args.phase == "build":
        dest.mkdir(mode=0o700, parents=True, exist_ok=True)
        build(dest)
    if args.phase in ("build", "reference"):
        reference(root, dest)
    else:
        audit(root, dest, args.phase)
