"""Offline crossover using observed practice actions and the original physical wiring."""
import argparse
from collections import Counter
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from observatory import journal
from .audit import require
from .run import BINARY, KEYS
from .sequence import pulses, verify_actions
from .sequence_audit import (BLOCKS, PRACTICE_ROWS, SLOTS, WINDOW, archive, probe,
                             protocol, restore, score)


def compare(original, crossed, goals, alternate):
    """Compare only starts whose required strings differ, including their idle tails."""
    result = {}
    for phase in BLOCKS:
        old = {s[0]: s.ljust(SLOTS, "-") for s in goals[phase]}
        new = {s[0]: s.ljust(SLOTS, "-") for s in alternate[phase]}
        by_cue = {}
        for cue in KEYS:
            if old[cue] == new[cue]:
                continue
            a = original[phase]["by_start"][cue]["response"]
            b = crossed[phase]["by_start"][cue]["response"]
            by_cue[cue] = dict(original=old[cue], alternate=new[cue], before=a, after=b)
        result[phase] = dict(
            distinct=len(by_cue), changed=sum(d["before"] != d["after"] for d in by_cue.values()),
            followed_original=sum(d["before"] == d["original"] for d in by_cue.values()),
            followed_alternate=sum(d["after"] == d["alternate"] for d in by_cue.values()),
            switched_correctly=sum(d["before"] == d["original"] and d["after"] == d["alternate"]
                                   for d in by_cue.values()), by_cue=by_cue)
    return result


def regression(binary, states, rows, images, table):
    """Compare the same images and threshold, with no copy after the first response."""
    results = []
    for state in states:
        response = []
        with pulses(binary, state, freeze=True) as (query, _):
            for r in rows:
                net = query(images[r["before"]], images[r["after"]], None, WINDOW)
                port = net["choice"]
                response.append(table[port] if port is not None else None)
        results.append(response)
    counts = {}
    for r, old, updated in zip(rows, *results, strict=True):
        require(r["sent"] == old, "timed readout differs from original E4 key")
        c = counts.setdefault(r["phase"], Counter())
        c["total"] += 1
        c["before"] += old == r["expected"]
        c["after"] += updated == r["expected"]
        c["lost"] += old == r["expected"] and updated != old
        c["gained"] += updated == r["expected"] and updated != old
        c["changed"] += old != updated
    return counts


def audit(parent, folder, alternate, binary=BINARY):
    build = journal.fingerprint(binary)
    observed, rows = archive(folder, build)
    other, foreign = archive(alternate, build)
    prior, experience = archive(parent, json.loads((parent/"meta.json").read_text())["binary"])
    initial, learned = parent/"adapted.nvm", folder/"learned.nvm"
    require(observed.get("sequence") and other.get("sequence") and prior.get("adapt")
            and observed["initial"] == prior["checkpoint"] == journal.fingerprint(initial)
            and observed["checkpoint"] == journal.fingerprint(learned)
            and observed["parent_journal"] == prior["hashes"]["journal.jsonl"]
            and observed["layout"] == prior["layout"] and observed["layout"] != other["layout"],
            "unmatched archives")
    for path, data, meta in [(folder, rows, observed), (alternate, foreign, other)]:
        verify_actions(path, data, meta)
    table = KEYS if observed["layout"] == "normal" else KEYS[::-1]
    goals = protocol(observed["seed"])[2]
    alternatives = protocol(other["seed"])[2]
    practice = foreign[:PRACTICE_ROWS]
    probes = rows[PRACTICE_ROWS:]
    previous = [r for r in experience if r["phase"] != "practice"]
    require(len(previous) == 78, "missing regression probes")
    with TemporaryDirectory() as temp:
        work = Path(temp)
        images = restore(folder, probes, work/"test")
        other_images = restore(alternate, practice, work/"practice")
        archived = restore(parent, previous, work/"prior")
        swap = work/"swap.nvm"
        with pulses(binary, initial, save=swap) as (query, _):
            for r in practice:
                # The guest's actual past movement is recabled to this arm.
                # Neither expected strings nor the test images enter practice.
                query(other_images[r["before"]], other_images[r["after"]],
                      table.index(r["sent"]), r["net"]["end"]-r["net"]["start"]+1)
        scores = []
        for state, arm in [(learned, "plastic"), (swap, "crossed")]:
            with pulses(binary, state, freeze=True) as (query, _):
                scores.append(score(goals, probe(query, probes, images, table, arm)))
        return dict(seed=observed["seed"], alternate=other["seed"], build=build,
                    boundaries=[journal.fingerprint(p) for p in (initial, learned, swap)],
                    crossover=compare(*scores, goals, alternatives),
                    single=regression(binary, [initial, learned], previous, archived, table))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("parent", type=Path)
    parser.add_argument("folder", type=Path)
    parser.add_argument("alternate", type=Path)
    parser.add_argument("--binary", type=Path, default=BINARY)
    args = parser.parse_args()
    print(journal.compact(audit(args.parent, args.folder, args.alternate, args.binary.resolve())))
