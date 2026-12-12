"""H175. Hold the H174 motor inputs fixed through the first free decision.

H168 counts all profiles of the motor subsystem. Only the original trial has
a recorded continuation. No later feedback enters the counterfactual.
"""
import argparse
import os
from pathlib import Path

from observatory import journal
from . import correction_study as lab, duration_replay, rate_profiles as rates
from . import tail_motor, terminal_audit as k, variety_rates
from .audit import require
from .long_audit import checked_lines
from .trace_audit import score_trial

WORDS = {34:"Please", 38:"Kindly", 42:"Simply"}


def analyze(start, exe, case, batch, comparison):
    # The first preview drives the current while the cue is visible (slot 1).
    # Its slow/fast rate is the only bit flipped in the recorded profile.
    p = k.PORTS.index(case.cue)
    prefix = batch[:3]
    currents = [r["net"]["dendritic"]["current"][p] for r in prefix]
    current = currents[1]
    require((comparison["trial"], comparison["observed"], comparison["first"]) ==
            (batch[0]["trial"], current, batch[2]["sent"]), "H174 current or first key")
    result = variety_rates.counterfactual(start, exe, case, batch)
    profile = rates.PROFILES[result["profiles"][p]]
    require(profile == tuple(-int(v < 0) for v in currents), "cue rate profile")
    predicted = case.cue if current >= 0 else None
    opposite = None if current >= 0 else case.cue
    if result["sufficient"]:
        require((result["observed"], result["flipped"]) == (predicted, opposite), "rate implication")

    # Keep the actual four decisions and terminal evidence separate from the sign test.
    actual = score_trial(batch)
    require(actual["slots"][0] == result["observed"], "recorded first choice")
    spikes = [[j for j, b in enumerate(r["net"]["bins"]) if b["motor"][p]] for r in prefix]
    copy = case.task % 2 == 0
    return dict(result, word=WORDS[34+4*((case.task-34)//4)], current=current,
                expected_current=comparison["expected"], currents=currents, spikes=spikes,
                charge=batch[2]["net"]["bins"][0]["relay"][p], predicted=predicted,
                agrees=predicted == result["observed"], sign_correct=(current >= 0) == copy,
                slots=actual["slots"], visible=actual["visible"],
                solved=actual["once"] if copy else actual["silent"])


def summarize(results):
    return dict(variety_rates.summarize(results),
                agrees=sum(r["agrees"] for r in results),
                sign_correct=sum(r["sign_correct"] for r in results),
                solved=sum(r["solved"] for r in results),
                delayed=sum(r["solved"] and r["task"]%2 == 0 and r["observed"] is None for r in results))


def measure(root):
    study = lab.verify(root)
    folder = root/"tests"
    meta, audit = (k.read(folder/f) for f in ("meta.json", "audit.json"))
    train = k.read(root/"train/audit.json")
    require(meta["protocol"] == audit["protocol"] == train["protocol"] == "H174"
            and meta["role"] == audit["role"] == "tests" and train["role"] == "train"
            and meta["completed"] and audit["replayed"] and train["replayed"]
            and meta["study"] == journal.fingerprint(root/"study.json")
            and meta["lessons"] == train["manifest_sha256"] == journal.fingerprint(root/"train/meta.json")
            and audit["manifest_sha256"] == journal.fingerprint(folder/"meta.json"), "H174 archive")
    rows = checked_lines(folder/"journal.jsonl", meta["hashes"]["journal.jsonl"])
    require(len(rows) == audit["windows"] == 576 and len(meta["runs"]) == audit["trials"] == 96,
            "test coverage")
    exe = tail_motor.verified(root.parent/"setup-H144")
    results, starts = [], {}
    trials = zip(meta["runs"], lab.schedule(), audit["comparison"]["currents"], strict=True)
    for i, (run, case, comparison) in enumerate(trials):
        batch = rows[6*i:6*i+6]
        duration_replay.validate(case, i, 6*i, run, batch)
        old, before, tick, binary = lab.origin(root, study, "tests", case.arm)
        require((run["old"], run["before"], run["tick"], run["binary"]) == (old, before, tick, binary)
                and train["endpoints"][old]["sha256"] == before, "motor origin")
        if old not in starts:
            starts[old] = tail_motor.header(root/old, before)
        require(starts[old]["tick"] == tick, "wrong motor clock")
        results.append(analyze(starts[old], exe, case, batch, comparison))
    require(len(starts) == 3 and len(results) == 96, "branch coverage")
    summary = summarize(results)
    print("all", summary)
    groups = []
    for arm in lab.ARMS:
        for base, word in WORDS.items():
            group = [r for r in results if r["arm"] == arm and r["word"] == word]
            require(len(group) == 8 and {(r["task"], r["cue"]) for r in group} ==
                    {(t, c) for t in range(base, base+4) for c in "pz"}, "wording coverage")
            groups.append(dict(arm=arm, word=word, **summarize(group)))
            print(arm, word, summarize(group))
    return dict(protocol="H175", method="H168", recording=audit["manifest_sha256"],
                audit=journal.fingerprint(folder/"audit.json"), training=journal.fingerprint(root/"train/audit.json"),
                source=journal.fingerprint(Path(__file__)), profiles=journal.fingerprint(Path(rates.__file__)),
                counterfactual=journal.fingerprint(Path(variety_rates.__file__)),
                plan=journal.fingerprint(Path(__file__).with_name("H174.md")),
                motor=tail_motor.receipt(exe.parent), ports=k.PORTS, summary=summary, groups=groups, results=results)


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    require(not args.output.exists() and not args.output.resolve().is_relative_to(args.archive.resolve()),
            "preserve recording")
    journal.store(args.output, measure(args.archive.resolve()))
