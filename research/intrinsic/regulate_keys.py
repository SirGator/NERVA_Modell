"""H124 post hoc. Separate physical reachability, a winning key, and a submitted line."""
import argparse
from collections import Counter
import os
from pathlib import Path
from statistics import median

from observatory import journal
from .audit import require
from .long_audit import checked_lines
from .pool_audit import stats
from .terminal_audit import COMMANDS, PORTS, read


def analyze(rows):
    totals = stats(rows)
    taps = Counter(key for r in rows for key in r["sent"])
    target_keys = list(dict.fromkeys(t for command in COMMANDS for t in command))
    by_key = {}
    for key in target_keys:
        j = PORTS.index(key)
        relevant = [r for r in rows if key in COMMANDS[r["task"] % 2]]
        by_key[key] = dict(arrivals=sum(b["motor_arrivals"][j] for r in rows for b in r["net"]["bins"]),
                           spikes=sum(r["net"]["motor"][j] for r in rows),
                           spiking_windows=sum(r["net"]["motor"][j] > 0 for r in rows),
                           chosen=taps[key], chosen_when_needed=sum(key in r["sent"] for r in relevant))
    require(totals["taps"] == taps.total() and
            all(0 <= v["chosen_when_needed"] <= v["chosen"] <= v["spiking_windows"] <= v["spikes"] <= v["arrivals"]
                for v in by_key.values()), "invalid key accounting")
    counts = [sum(r["net"]["motor"]) for r in rows]
    commands = []
    for task in range(2):
        relevant = [r for r in rows if r["task"] % 2 == task]
        need = COMMANDS[task]
        commands.append(dict(command=need, missing=[k for k in need if not by_key[k]["chosen_when_needed"]],
                              all_in_one=[trial for trial in sorted({r["trial"] for r in relevant})
                                          if set(need) <= {k for r in relevant if r["trial"] == trial for k in r["sent"]}]))
    return dict(n=len(rows), taps=taps, types=len(taps), tie=totals["unresolved_tie"], silent=totals["silent_motor"],
                motor=sum(counts), median=median(counts), max=max(counts), peak_window=rows[counts.index(max(counts))]["i"],
                target=by_key, commands=commands)


def run(archive, phase, dest):
    folder = archive/phase
    meta, audit = read(folder/"meta.json"), read(folder/"audit-quick.json")
    require(meta["protocol"] == "H124" and audit["manifest_sha256"] == journal.fingerprint(folder/"meta.json") and
            not dest.exists() and not dest.is_relative_to(archive), "archive or target")
    raw = checked_lines(folder/"journal.jsonl", meta["hashes"]["journal.jsonl"])
    results = {}
    for arm in ("baseline", "medium", "fast"):
        rows = [r for r in raw if r["role"] == "own" and r["arm"] == arm]
        require(len(rows) == (80 if phase == "train" else 48), "window count")
        data = results[arm] = {"all": analyze(rows)}
        if phase == "train":
            for name, first in (("after_reset", True), ("later", False)):
                data[name] = analyze([r for r in rows if (r["slot"] == 6) == first])
        print(arm, [v["chosen"] for v in data["all"]["target"].values()], data["all"]["commands"])
    journal.store(dest, dict(manifest=audit["manifest_sha256"], arms=results))


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("phase", choices=("train", "tests"))
    parser.add_argument("dest", type=Path)
    args = parser.parse_args()
    run(args.archive.resolve(), args.phase, args.dest.resolve())
