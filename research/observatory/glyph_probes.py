"""Replay a Debian A/D recording and compare frozen responses to whole screen images.

Only the reference reproduces the original trajectory. The other arms are
open-loop counterfactuals on the same recorded pixels, not new VM actions.
The scorer alone uses the glyph names. Nothing here sends input to a guest.
"""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
import gzip
from itertools import combinations, product
import json
import os
from pathlib import Path
import tempfile

from . import journal, probes


CONTEXTS = ("normal", "large", "shift")
GLYPHS = ("a", "d", "l", "s", "i", "w")
SEEDS = (51, 52, 53)
ARMS = ("full", "static", "swapped", "nocopy")
CHECKPOINTS = (0, 60, 240)
HORIZON = 4
SWAP = {"a": "d", "d": "a"}


def prepare(folder, root):
    meta, rows = probes.read(folder)
    cfg = meta["config"]
    if (cfg["seed"] != SEEDS[0] or cfg["keyboard"] != "ad" or not cfg["feedback"]
            or not cfg["plastic"] or len(rows) != CHECKPOINTS[-1]):
        raise ValueError("expected the original 240-window plastic A/D recording with copies, seed 51")
    history, previous = [], []
    for row in rows:
        image = row["image"]
        path = root / (image + ".ppm")
        if not path.exists():
            journal.restore_frame(folder, image, path)
        if (row["executed"] != previous or row["keys"] not in ([], ["a"], ["d"])
                or row.get("sent", row["keys"]) != row["keys"]):
            raise ValueError("executed copy does not follow the physical A/D sequence")
        previous = row["keys"]
        history.append(dict(frame=str(path), feedback=row["executed"]))

    stimuli, hashes = [], {}
    for context, glyph in product(CONTEXTS, GLYPHS):
        relative = f"{context}/{glyph}.ppm"
        # Stage an immutable input set under opaque names for all worker processes.
        path = root / f"probe-{len(stimuli)}.ppm"
        path.write_bytes((folder / "probes" / relative).read_bytes())
        hashes[relative] = journal.fingerprint(path)
        stimuli.append(str(path))
    if len(set(hashes.values())) != len(stimuli):
        raise ValueError("identical probe files, check the desktop captures")
    return meta, rows, history, stimuli, hashes


def plan_for(config, history, stimuli, seed, arm):
    if arm not in ARMS:
        raise ValueError("unknown control")
    # Keep feedback=True. Disabling it at construction also deletes all
    # projections from the motor neurons to the core.
    settings = dict(config, seed=seed, plastic=arm != "static", verify=False)
    if arm == "swapped":
        history = [dict(r, feedback=[SWAP[k] for k in r["feedback"]]) for r in history]
    elif arm == "nocopy":
        history = [dict(r, feedback=[]) for r in history]
    return dict(settings=settings, history=history, checkpoints=list(CHECKPOINTS),
                stimuli=stimuli, horizon=HORIZON, regions=False)


def targets(answers, mapping):
    hits = {key: answers[key] == expected for key, expected in mapping.items()}
    return dict(**hits, correct=sum(hits.values()), both=all(hits.values()))


def context_score(responses):
    """A different trace alone does not count as a correct physical action."""
    examples = dict(zip(GLYPHS, responses, strict=True))
    presses = {g: next((r["keys"][0] for r in seq if r["keys"]), None)
               for g, seq in examples.items()}
    result = dict(first=presses, observed=targets(presses, {"a": "a", "d": "d"}),
                  swapped_targets=targets(presses, SWAP))
    pairs = list(combinations(GLYPHS, 2))
    for field in ("keys", "motor"):
        traces = {g: [r[field] for r in seq] for g, seq in examples.items()}
        result[field] = dict(ad=traces["a"] != traces["d"],
                             distinct_pairs=sum(traces[x] != traces[y] for x, y in pairs),
                             total_pairs=len(pairs))
    return result


def score(responses, horizon):
    contexts = {}
    for i, context in enumerate(CONTEXTS):
        start = i * len(GLYPHS)
        contexts[context] = context_score([seq[:horizon] for seq in responses[start:start+len(GLYPHS)]])
    # Exact label randomization conditional on the actual outputs, including
    # silence. Each context gets one independent swap bit for its A/D pair.
    null = []
    for assignment in product(("observed", "swapped_targets"), repeat=len(CONTEXTS)):
        scores = [contexts[c][key] for c, key in zip(CONTEXTS, assignment, strict=True)]
        null.append(dict(correct=sum(r["correct"] for r in scores),
                         both=sum(r["both"] for r in scores)))
    return dict(contexts=contexts, observed=null[0], swapped_targets=null[-1],
                exact_label_null=null, null_mean={k: sum(r[k] for r in null)/len(null)
                                                  for k in ("correct", "both")})


def audit_panel(panel):
    if panel["intact"] != panel["sham"]:
        raise ValueError("sham diverged")
    if not panel["no_vision"]["ids"]:
        raise ValueError("no visual edges blocked")
    for branch in ("intact", "no_vision"):
        sequences = panel[branch]["responses"]
        if len(sequences) != len(CONTEXTS)*len(GLYPHS) or any(len(s) != HORIZON for s in sequences):
            raise ValueError("incomplete frozen probes")
        for seq in sequences:
            for r in seq:
                if r["keys"] not in ([], ["a"], ["d"]) or len(r["motor"]) != 2:
                    raise ValueError("expected A/D outputs")
        if branch == "no_vision" and any(seq != sequences[0] for seq in sequences):
            raise ValueError("sensory difference survived visual blockade")


def trial(target, tag, plan, rows, reference):
    result = probes.trial(target, tag, plan, rows, reference=reference)
    raw = target / (tag + ".json.gz")
    result["sha256"] = journal.fingerprint(raw)
    previous = 0
    with gzip.open(raw) as stream:
        for point, record in zip(result["summary"], json.load(stream), strict=True):
            n = record["n"]
            panel = record["panel"]
            if len(record["prefix"]) != n - previous or panel["initial_time"] != n * 50_000 + 1:
                raise ValueError("checkpoint misaligned with replay")
            previous = n
            audit_panel(panel)
            responses = panel["intact"]["responses"]
            point["window1"] = score(responses, 1)
            point["through4"] = score(responses, HORIZON)
    return result


def comparison(runs):
    """Apply the predeclared motor criterion per seed, without inferring learning."""
    result = {}
    for seed in SEEDS:
        hits = {}
        for arm in ARMS:
            points = runs[f"{seed}-{arm}"]["summary"]
            hits[arm] = [p["through4"]["observed"]["correct"] for p in points]
        start, end = hits["full"][0], hits["full"][-1]
        controls = [hits[a][-1] for a in ARMS if a != "full"]
        result[seed] = dict(correct=hits, passes=end == 2 * len(CONTEXTS) and end > max(start, *controls))
    return result


def run(folder, target, jobs=6):
    if jobs < 1:
        raise ValueError("expected a positive worker count")
    os.umask(0o077)
    with tempfile.TemporaryDirectory() as temp:
        meta, rows, history, stimuli, hashes = prepare(folder, Path(temp))
        target.mkdir()
        copies = Counter(k for r in rows for k in r["executed"])
        report = dict(binary=journal.fingerprint(probes.BINARY), observer=meta["binary"],
                      journal=meta["journal_sha256"], stimuli=hashes, contexts=CONTEXTS,
                      glyphs=GLYPHS, checkpoints=CHECKPOINTS, horizon=HORIZON,
                      copies=copies, both_keys_experienced=all(copies[k] for k in SWAP),
                      reference=f"{SEEDS[0]}-full", complete=False, runs={})
        journal.store(target / "report.json", report)

        def one(seed, arm):
            tag = f"{seed}-{arm}"
            plan = plan_for(meta["config"], history, stimuli, seed, arm)
            return tag, trial(target, tag, plan, rows, tag == report["reference"])

        with ThreadPoolExecutor(max_workers=jobs) as pool:
            futures = [pool.submit(one, seed, arm) for seed, arm in product(SEEDS, ARMS)]
            for future in as_completed(futures):
                tag, item = future.result()
                report["runs"][tag] = item
                journal.store(target / "report.json", report)
                print(tag, "correct / 6", [p["through4"]["observed"]["correct"]
                                           for p in item["summary"]], flush=True)
        if journal.fingerprint(probes.BINARY) != report["binary"]:
            raise ValueError("intervention binary changed during replay")
        report["comparison"] = comparison(report["runs"])
        report["complete"] = True
        journal.store(target / "report.json", report)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("target", type=Path)
    parser.add_argument("--jobs", type=int, default=6)
    parser.add_argument("--binary", type=Path, default=probes.BINARY,
                        help="use a specific archived intervene executable")
    args = parser.parse_args()
    probes.BINARY = args.binary.resolve(strict=True)
    run(args.folder, args.target, args.jobs)
