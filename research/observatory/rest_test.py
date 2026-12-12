"""Read-only REST.md handover and motor audit, in a7/d7 pairs.

An exact key sequence is only the keyboard part of the task criterion.
Confirm the final visible result separately in each recording.
"""
import argparse
from collections import Counter
from itertools import combinations, product, takewhile, zip_longest
import json
from pathlib import Path

import numpy as np

from . import (delay_pixels, journal, paced_test, rate_audit, rest_audit, silence,
               social_test, social_train, teaching_audit)


WORDS = ("a7", "d7")
TASKS = tuple("Type only the first letter of "+w for w in WORDS)
GLYPH = (8+9*(len(TASKS[0])-2), 86, 9, 18)
ARMS = {"pacestartF71": "R", "restF71": "F", "restK71": "K", "restZ71": "Z"}


def calibration(path):
    report = json.loads(path.read_text())
    runs = {}
    for seed, mass in product(silence.SEEDS, silence.MASSES):
        file = path.parent/f"{seed}-{mass}.json"
        if not file.exists():
            continue
        run = json.loads(file.read_text())
        if ((run["seed"], run["mass"]) != (seed, mass)
                or run["replay_checked"] != (seed == 71 and mass == 8)
                or run["blocks"] != silence.blocks(run["rows"])):
            raise ValueError(f"{file.name} does not match the fixed-film sweep")
        runs[seed, mass] = run
    if runs:
        if len(runs) != len(silence.SEEDS)*len(silence.MASSES):
            raise ValueError("partial calibration archive")
        ranked = silence.rank(runs)
        if ranked["selected"] != report["selected"] or list(map(list, ranked["order"])) != report["order"]:
            raise ValueError("selection does not match the recorded blocks")
    if (report["selected"] not in silence.MASSES or not report["order"]
            or report["order"][0][1] <= 0 or report["order"][0][2] != report["selected"]):
        raise ValueError("missing or inconsistent scale selection")
    return dict(binary=report["binary"], journal=report["journal"], selected=report["selected"],
                checked_runs=len(runs), report_sha256=journal.fingerprint(path))


def block(rows):
    counts = [silence.outcome(r) for r in rows]
    result = {k: counts.count(k) for k in ("a", "d", "silent", "tie")}
    return dict(result, technical=all(result[k] > 0 for k in ("a", "d", "silent")))


def groups(rows):
    """Non-overlapping groups of four physical presses, including across silent windows."""
    keys = "".join(k for r in rows for k in r["sent"])
    posts = [keys[i:i+4] for i in range(0, len(keys)-3, 4)]
    rest = keys[4*len(posts):]
    balanced = sum(map(teaching_audit.balance, posts))
    switches, run = 0, int(bool(keys))
    for a, b in zip(keys, keys[1:]):
        switches += a != b
        run = run+1 if a != b else 1
    return dict(presses=len(keys), contributions=len(posts), balanced=balanced,
                unequal=len(posts)-balanced, patterns=Counter(posts),
                alternating=sum(p in ("adad", "dada") for p in posts),
                switches=switches, transitions=max(0, len(keys)-1), alternating_suffix=run,
                remainder=rest, remainder_count=len(rest))


def practice(path, meta, label, selection):
    mass = 8 if label == "R" else selection["selected"]
    cfg = dict(paced_test.CONFIG, motor_scale=mass/102, plastic=label != "Z")
    social = meta["social"]
    linked = label == "K"
    log = path/"dialogue.jsonl"
    if (meta["config"] != cfg or meta["binary"] != selection["binary"] or meta["parent"]
            or meta["mode"] != "tap" or meta["act_every"] != 1 or meta["delay"] != 1.05
            or meta["observations"] != 96 or meta["native"]["offset"] != 96
            or meta["apps"] != ["continue"] or "document" in meta or "task" in meta
            or social["auto_send"] != 4 or "dialog" not in meta["guest_devices"]
            or linked != bool(social["model"]) or linked != log.exists()
            or linked and (social["teaching"] != "correct" or social["min_reply_ms"] != 1200
                           or journal.fingerprint(log) != meta["dialogue_sha256"])):
        raise ValueError(f"unexpected {label} practice protocol")
    rows = list(journal.entries(path))
    social_train.keyboard(social["arm"], rows, social_train.read(path/"actions.jsonl"))
    header = rest_audit.read(path/"header.json.gz")
    windows, _ = rest_audit.reconstruct(rows, path, rest_audit.layout(header), 0,
                                         header["window_us"], 1, [], [])
    blocks = [block(windows[i:i+24]) for i in range(0, 96, 24)]
    result = dict(source=path.name, checkpoint=meta["native"]["sha256"], journal=meta["journal_sha256"],
                  pending=meta["native"]["last_sent"], mass=mass, plastic=cfg["plastic"],
                  blocks=blocks, technical=all(b["technical"] for b in blocks), groups=groups(rows))
    if linked:
        # The midpoint is only a break. The partner stays connected for all 96 windows.
        turns = teaching_audit.trace(path, social, rows, social_train.read(log), cutoff=96)
        outcomes = teaching_audit.outcomes(turns)
        if any(outcomes[k] != result["groups"][k] for k in ("contributions", "balanced", "unequal")):
            raise ValueError("dialogue and physical groups differ")
        result.update(turns=turns, outcomes=outcomes,
                      visible=sum(t["visible_step"] is not None for t in turns),
                      fallback=sum(bool(t["fallback"]) for t in turns))
    return result


def first_change(left, right):
    return next((n for n, (a, b) in enumerate(zip_longest(left, right), 1) if a != b), None)


def score(decisions, target):
    if len(decisions) != 24 or not all(d["released"] and d["sent"] == d["keys"] for d in decisions):
        raise ValueError("expected 24 unrestricted A/D decisions")
    trace = "".join((d["sent"] or ["-"])[0] for d in decisions)
    text = trace.replace("-", "")
    return dict(**block(decisions), target=target, trace=trace, transmitted=text,
                first_press_window=next((i for i, c in enumerate(trace, 1) if c != "-"), None),
                first_press=text[:1] or None, first_correct=text[:1] == target,
                exact_keys=text == target, extra=max(0, len(text)-1), visible_result=None,
                trailing_silent=len(list(takewhile(lambda d: d["kind"] == "no_pulses", reversed(decisions)))),
                trailing_no_press=len(trace)-len(trace.rstrip("-")))


def pair(paths, selection, label):
    meta, tests = social_test.source(paths, "interactive" if label == "K" else "free")
    parent = Path(tests[0]["parent"]).resolve()
    training = practice(parent, meta, label, selection)
    results, images, starts = {}, {}, []
    for path, data, word, task in zip(paths, tests, WORDS, TASKS, strict=True):
        doc = data["document"]
        if (data["delay"] != .8 or data["act_every"] != 1 or data["steps"] != 24
                or data.get("dialogue_sha256") or not isinstance(data.get("guest_devices"), list)
                or doc["name"] != "Aufgabe.txt" or not doc["preopened"] or not doc["fixed_clock"]):
            raise ValueError("unexpected test protocol")
        audit = rest_audit.audit(path)
        rows = list(journal.entries(path))
        if audit["task"] != task or not all(row["identical"] is True for row in rows):
            raise ValueError("wrong instruction order or mismatched observer twin")
        images[word] = [row["image"] for row in rows]
        first = rate_audit.frame(path, images[word][0])
        if first.size != (1280, 800):
            raise ValueError("incomplete test desktop")
        starts.append(np.asarray(first))
        results[word] = dict(score(audit["decisions"], word[0]), folder=path.name,
                             journal=audit["journal"], first_image=images[word][0], totals=audit["totals"])
    difference = delay_pixels.differences(*starts, GLYPH)
    left, right = results.values()
    return dict(training=training, tests=results, first_image_difference=difference,
                glyph_only=difference["inside_roi"] > 0 and not difference["outside_roi"],
                first_image_change=first_change(*images.values()),
                first_output_change=first_change(left["trace"], right["trace"]),
                first_press_change=first_change(left["transmitted"], right["transmitted"]),
                technical=training["technical"] and left["technical"] and right["technical"],
                both_exact_keys=left["exact_keys"] and right["exact_keys"])


def audit(folders, report, arms=None):
    paths = [Path(p).resolve() for p in folders]
    if not paths or len(paths) % 2 or len(set(paths)) != len(paths):
        raise ValueError("expected distinct a7/d7 pairs")
    if arms is None:
        arms = [ARMS.get(Path(journal.validated(p)["parent"]).name) for p in paths[::2]]
    if (len(arms)*2 != len(paths) or len(set(arms)) != len(arms)
            or any(k not in ARMS.values() for k in arms)):
        raise ValueError("specify each arm once, for example --arms RFKZ")
    selection = calibration(Path(report))
    results = {k: pair(paths[2*i:2*i+2], selection, k) for i, k in enumerate(arms)}
    comparisons = {f"{b}-{a}": {w: results[a]["tests"][w]["first_image"] ==
                                results[b]["tests"][w]["first_image"] for w in WORDS}
                   for a, b in combinations(arms, 2)}
    return dict(calibration=selection, glyph_xywh=GLYPH, arms=results, same_start=comparisons,
                identical_starts=all(all(match.values()) for match in comparisons.values()) if comparisons else None,
                visible_check_required=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folders", type=Path, nargs="+")
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--arms", help="optional pair labels such as RFKZ for nonstandard source names")
    print(json.dumps(audit(**vars(parser.parse_args())), indent=2, allow_nan=False))
