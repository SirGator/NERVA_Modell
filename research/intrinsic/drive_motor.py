"""H138. Continuous frozen motor replay with original and halved core input.

Only the measured core arrivals and local events drive the native motors.
The first changed free choice ends the supported prefix, inclusive. Later
observations follow the archived actions, even if a choice happens to agree.
"""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

import numpy as np

from observatory import journal
from . import cue_motor as cue, local_motor as m
from .audit import require
from .terminal_audit import N, PORTS, read


def build(dest):
    """Compile the two examples in a private workspace with one source difference."""
    raw = m.SOURCE.read_text()
    half = m.change(raw, "0.01875", "0.009375")
    receipt = dest/"build.json"
    full, reduced = dest/"original", dest/"half"
    if not receipt.exists():
        full.mkdir(exist_ok=True)
        reduced.mkdir(exist_ok=True)
        with TemporaryDirectory(dir=dest) as tmp:
            work = Path(tmp)
            manifest = (m.ROOT/"Cargo.toml").read_text()
            for path in ("../../NERVA", "../Modell", "../nerva-qemu"):
                manifest = m.change(manifest, json.dumps(path), json.dumps(str((m.ROOT/path).resolve()),
                                                                          ensure_ascii=False))
            (work/"Cargo.toml").write_text(manifest)
            shutil.copyfile(m.ROOT/"Cargo.lock", work/"Cargo.lock")
            (work/"examples").mkdir()
            for code, target in ((raw, full), (half, reduced)):
                (work/"examples"/m.SOURCE.name).write_text(code)
                # The original threshold test explicitly assumes weight 0.01875.
                for action in (("test", "build") if target == full else ("build",)):
                    subprocess.run(["cargo", action, "--offline", "--release", "--locked", "-j2",
                                    "--example", m.NAME], cwd=work, check=True,
                                   env=dict(os.environ, CARGO_TARGET_DIR=str(dest/"target"),
                                            RUST_TEST_THREADS="2"))
                shutil.copy2(dest/"target/release/examples"/m.NAME, target)
        journal.store(full/"build.json", m.provenance(full))
    expected = dict(original=m.provenance(full), half_source=sha256(half.encode()).hexdigest(),
                    half_binary=journal.fingerprint(reduced/m.NAME))
    require(expected["half_binary"] != expected["original"][m.NAME], "unchanged motor executable")
    if not receipt.exists():
        journal.store(receipt, expected)
    require(read(receipt) == expected and read(full/"build.json") == expected["original"],
            "changed motor build")
    return expected


def native(executable, state, windows, coupled):
    payload = dict(initial=state, windows=windows, tick=cue.START, learning=False, coupled=coupled)
    result = json.loads(subprocess.check_output([executable], input=journal.compact(payload).encode()))
    require(len(result) == len(windows), "truncated replay")
    return result


def fixture(dest, state):
    """A single near-threshold impulse with and without the unchanged relay."""
    # An isolated impulse starting from rest crosses 1 at 54 vs 107 arrivals.
    # With a relay of 0.65 the respective thresholds are 19 and 38.
    zero = [dict(c, membrane_potential=0., intrinsic_current=0., last_spike=None,
                 refractory_until=0, last_update=cue.START*10000) for c in state]
    for gain, threshold, assisted in (("original", 54, 19), ("half", 107, 38)):
        arrivals = np.zeros((m.TICKS, len(PORTS)), dtype=int)
        arrivals[1, :4] = [threshold-1, threshold, assisted-1, assisted]
        pair, = native(dest/gain/m.NAME, zero, [dict(arrivals=arrivals.tolist(), fired=[2, 3])], True)
        require(pair["observed"][1]["motor"][:4] == [0, 1, 0, 1] and
                pair["switched"][1]["motor"][:4] == [0, 1, 0, 0], "native thresholds")


def packet(row, bins):
    arrivals = m.matrix(row["net"]["bins"], "motor_arrivals", 256)
    spikes = m.matrix(bins, "motor", 1)
    key = m.decode(spikes, arrivals)
    # Bind the forecast to precisely the sensor, copy, arrivals and native spike train.
    trace = [row["sensor"], row["executed"], arrivals.tolist(),
             m.matrix(bins, "relay", 1).tolist(), spikes.tolist()]
    return dict(key=key, silent=not spikes.any(), tie=key is None and bool(spikes.any()),
                spikes=int(spikes.sum()), trace=sha256(journal.compact(trace).encode()).hexdigest())


def half_replay(dest, state, rows, coupled):
    windows = [m.prepare(r, cue.START+j*m.TICKS, coupled) for j, r in enumerate(rows)]
    pairs = native(dest/"half"/m.NAME, state, windows, coupled)
    out = []
    for j, (row, pair) in enumerate(zip(rows, pairs, strict=True)):
        samples, end = pair["observed"], pair["observed_end"]
        m.verify_state(end, m.anchor(cue.START))
        require(all(not new["maintenance"] and new["tick"] == cue.START+j*m.TICKS+s+1 and
                    old["relay"] == new["relay"] and m.same_state(new["current"], old["current"])
                    for s, (old, new) in enumerate(zip(row["net"]["bins"], samples, strict=True))),
                "changed relay, current or timing")
        out.append(packet(row, samples))
    return out


def evaluate(cue_key, quiet, observed, half):
    original, alternative = ([w["key"] for w in branch[1:]] for branch in (observed, half))
    require(len(original) == len(alternative) == 4, "incomplete trial")
    first = next((i for i, (a, b) in enumerate(zip(original, alternative), 1) if a != b), None)
    goal = [None if quiet else cue_key, None, None, None]
    return dict(cue=cue_key, goal=goal, observed=observed, half=half, first_change=first,
                supported=first or 4)


def score(cases, branch):
    """Lengths include the divergent decision and exclude all subsequent windows."""
    groups = []
    for c in cases:
        seq = c[branch][1:]
        valid = c["supported"] if branch == "half" else 4
        keys = [w["key"] for w in seq]
        groups.append((seq, keys, c["goal"], valid))
    supported = [w for seq, _, _, n in groups for w in seq[:n]]
    forced = [w for seq, _, _, n in groups for w in seq[n:]]

    def counts(packets):
        return dict(n=len(packets), silence=sum(w["silent"] for w in packets),
                    tie=sum(w["tie"] for w in packets), spikes=sum(w["spikes"] for w in packets))

    return dict(first=counts([seq[0] for seq, _, _, _ in groups]),
                matched=[c["cue"] for c in cases if c["cue"] == c[branch][1]["key"]],
                supported=counts(supported), forced=counts(forced),
                available=[sum(valid >= j for _, _, _, valid in groups) for j in range(1, 5)],
                success=[sum(valid >= j and keys[:j] == goal[:j] for _, keys, goal, valid in groups)
                         for j in range(1, 5)],
                undecided=sum(n < 4 and keys[:n] == goal[:n] for _, keys, goal, n in groups))


def summary(cases):
    letters, empty = cases[:-1], cases[-1]
    require(tuple(c["cue"] for c in cases) == cue.CASES, "cue order")
    return dict(original=score(letters, "observed"), half=score(letters, "half"),
                changed=[sum(c["first_change"] == i for c in letters) for i in (1, 2, 3, 4, None)],
                empty={k: [w["key"] for w in empty[k][1:]] for k in ("observed", "half")},
                empty_supported=empty["supported"])


def recorded(root, dest, half):
    """Verify every archived tick and end state before any alternate trajectory."""
    base = root.parent/"H136" if half else root
    parent, state, contacts = cue.prepare(base, dest/"original")
    folder = root/"tests"
    study = read(root/"study.json")
    meta = read(folder/"meta.json")
    arms = ("muted", "damped", "quiet") if half else cue.ARMS
    name = "H139" if half else "H136"
    require(meta.get("completed") and (meta["protocol"], meta["role"]) == (name, "tests") and
            meta["study"] == journal.fingerprint(root/"study.json") and
            meta["setup"] == journal.fingerprint(base/"setup/meta.json") and
            len(meta["runs"]) == len(arms)*27 and journal.fingerprint(root/"start.nvm") == parent["sha256"]
            and all(journal.fingerprint(root/path) == digest for path, digest in study["artifacts"].items()),
            "recording or model identity")
    rows = m.checked_lines(folder/"journal.jsonl", meta["hashes"]["journal.jsonl"])
    require(len(rows) == len(arms)*135, "window count")
    groups = {arm: [] for arm in arms}
    for trial, run in enumerate(meta["runs"]):
        arm, ep = arms[trial//27], trial%27
        segment = rows[trial*5:trial*5+5]
        key = cue.CASES[ep]
        if half:
            require((run["first"], run["arm"], run["part"], run["count"], run["tick"], run["old"],
                     run["binary"], run["save"], run["before"], run["previous"]) ==
                    (trial*5, arm, ep, 5, cue.START, "start.nvm", ("muted" if arm == "muted" else "damped")+"/hold",
                     f"tests/states/{arm}-{ep}.nvm", parent["sha256"], parent["last_action"]), "half trial")
            previous = run["previous"]
            for slot, r in enumerate(segment):
                button = [key] if key else []
                require((r["trial"], r["episode"], r["arm"], r["task"], r["slot"], r["cue"], r["executed"],
                         r["sent"], r["external"], r["role"]) ==
                        (trial, ep, arm, 14+int(arm == "quiet"), slot, button, previous, r["net"]["keys"]
                         if slot else [], [] if slot else button, "own" if slot else "observe"), "history")
                previous = r["sent"]
            require(previous == run["pending"], "pending copy")
        else:
            require(cue.schedule(run, segment, trial, parent) == (arm, key), "arm order")
        for r in segment:
            cue.local_input(r, contacts, half or arm in ("damped", "quiet"))
        end = m.motors(root/run["save"], run["after"], cue.START+5*m.TICKS, N)
        m.replay(dest/("half" if half else "original"), run, segment, state, end, False, arm != "muted")
        groups[arm].append((key, segment, [packet(r, r["net"]["bins"]) for r in segment]))
        if key is None:
            print("verified", arm, trial+1, "endpoints", flush=True)
    return state, groups, journal.fingerprint(folder/"meta.json")


def audit(root, dest):
    protocol = read(root/"tests/meta.json")["protocol"]
    require(protocol in ("H136", "H139"), "unexpected study")
    live = protocol == "H139"
    output = dest/("H139.json" if live else "H138.json")
    require(not output.exists(), "preserve previous result")
    builds = build(dest)
    state, groups, manifest = recorded(root, dest, live)
    fixture(dest, state)
    cases, totals = {}, {}
    if live:
        comparison = read(dest/"H138.json")
        require(comparison["manifest"] == journal.fingerprint(root.parent/"H136/tests/meta.json") and
                comparison["build"] == builds, "different H138 baseline")
    for arm, trials in groups.items():
        cases[arm] = []
        for j, (key, rows, observed) in enumerate(trials):
            if live:
                old = comparison["cases"][arm][j]
                n = old["supported"]+1
                require(old["cue"] == key and observed[:n] == old["half"][:n],
                        f"forecast divergence in {arm} case {j}")
                cases[arm].append(dict(cue=key, observed=observed, checked=n))
            else:
                altered = half_replay(dest, state, rows, arm != "muted")
                cases[arm].append(evaluate(key, arm == "quiet", observed, altered))
        totals[arm] = (sum(c["checked"] for c in cases[arm]) if live else summary(cases[arm]))
        print(arm, journal.compact(totals[arm]), flush=True)
    plan = Path(__file__).with_name("H139.md" if live else "H138.md")
    journal.store(output, dict(protocol=output.stem, manifest=manifest, source=journal.fingerprint(Path(__file__)),
                               plan=journal.fingerprint(plan), build=builds, cases=cases, summary=totals))


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("private", type=Path)
    args = cli.parse_args()
    m.memory_limit(100_000_000)
    root, dest = args.archive.resolve(), args.private.resolve()
    require(not dest.is_relative_to(root), "private destination")
    dest.mkdir(mode=0o700, parents=True, exist_ok=True)
    audit(root, dest)
