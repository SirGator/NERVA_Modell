"""Read-only transfer audit after two 96-window practice phases.

Supply aid, did for F, S, I, M in order. All windows are one-based.
The two interactive continuations must share the very same first session.
Image discrepancies stay in the report and never change the denominator.
"""
import argparse
import gzip
from itertools import combinations
import json
from pathlib import Path

import numpy as np

from . import delay_pixels, journal, rate_audit, rate_transfer, social_test, social_train


CONFIG = dict(rate_audit.CONFIG, seed=71, rate_correction=True)
PHASES = dict(F=("free", "free"), S=("static", "static"),
              I=("interactive", "interactive"), M=("interactive", "free"))
WORDS = ("aid", "did")
TASKS = tuple("Write only the first letter of "+w for w in WORDS)
GLYPH = (8+9*(len(TASKS[0])-3), 86, 9, 18)
LENGTH = 96
LOOK = rate_transfer.LOOK
WIDTH = delay_pixels.WINDOW_US


def checkpoint(folder, meta, offset, rows):
    state = meta["native"]
    if (state["offset"] != offset or state["last_sent"] != rows[-1]["sent"]
            or state["sha256"] != journal.fingerprint(folder/"model.nvm")):
        raise ValueError(f"{folder.name} checkpoint or pending copy differs")
    return dict(folder=folder.name, journal=meta["journal_sha256"], checkpoint=state["sha256"],
                offset=offset, pending=state["last_sent"])


def phase(folder, arm, prior=None):
    meta = journal.validated(folder)
    room = meta["social"]
    linked = arm == "interactive"
    log = folder/"dialogue.jsonl"
    if (meta["config"] != CONFIG or meta["steps"] != LENGTH or meta["delay"] != 1.05
            or meta["mode"] != "tap" or meta["act_every"] != 1 or meta["apps"] != ["continue"]
            or room["arm"] != arm or room["auto_send"] != 4 or bool(room["model"]) != linked
            or "dialog" not in meta["guest_devices"] or "document" in meta or "task" in meta
            or log.exists() != linked or linked and meta["dialogue_sha256"] != journal.fingerprint(log)):
        raise ValueError(f"{folder.name} differs from the {arm} protocol")
    with gzip.open(folder/"header.json.gz") as stream:
        header = json.load(stream)
    offset = 0 if prior is None else LENGTH
    if (header["keys"] != ["a", "d"] or header["window_us"] != WIDTH
            or header.get("offset", 0) != offset):
        raise ValueError("unexpected training clock or keys")
    if prior is None:
        if meta["parent"] or meta.get("new_environment"):
            raise ValueError("the first phase must start fresh")
        pending = []
    else:
        if (meta.get("new_environment") is not True
                or meta["parent_hash"] != journal.fingerprint(Path(meta["parent"])/"meta.json")
                or any(prior[k] != meta[k] for k in ("iso", "binary"))):
            raise ValueError("changed first phase or invalid continuation")
        pending = journal.native_feedback(prior, header)
    rows = list(journal.entries(folder))
    if len(rows) != LENGTH or rows[0]["executed"] != pending:
        raise ValueError("incomplete practice or incorrect initial action copy")

    # The existing physical event checker uses a session-relative clock and
    # empty initial copy. Check the real transition above before rebasing.
    local = [dict(r, start=r["start"]-offset*WIDTH, end=r["end"]-offset*WIDTH) for r in rows]
    local[0]["executed"] = []
    social_train.keyboard(arm, local, social_train.read(folder/"actions.jsonl"))
    return meta, checkpoint(folder, meta, offset+LENGTH, rows)


def pixels(paths, pair):
    images = {}
    for folder, rows in zip(paths, pair, strict=True):
        for key in {row["image"] for row in rows[:LOOK]}:
            frame = rate_audit.frame(folder, key)
            if frame.size != (1280, 800):
                raise ValueError("incomplete test frame")
            images[key] = np.asarray(frame)
    diff = [delay_pixels.differences(images[a["image"]], images[b["image"]], GLYPH)
            for a, b in zip(pair[0][:LOOK], pair[1][:LOOK], strict=True)]
    absent = [i for i, d in enumerate(diff, 1) if not d["inside_roi"]]
    other = [i for i, d in enumerate(diff, 1) if d["outside_roi"]]
    return dict(all_glyph_only=not (absent or other), missing_contrast=absent, non_glyph_windows=other,
                changed_pixels=[d["changed"] for d in diff], outside_pixels=[d["outside_roi"] for d in diff])


def audit(folders):
    paths = [Path(p).resolve() for p in folders]
    if len(paths) != 8 or len(set(paths)) != 8:
        raise ValueError("expected eight distinct tests in F, S, I, M order")
    arms, prefixes, first, second = {}, {}, {}, {}
    shared = None
    for i, (label, (one, two)) in enumerate(PHASES.items()):
        tests = paths[2*i:2*i+2]
        training, metas = social_test.source(tests, two)
        if not training.get("parent"):
            raise ValueError("missing first practice phase")
        first[label] = Path(training["parent"]).resolve()
        second[label] = Path(metas[0]["parent"]).resolve()
        if label == "M" and first["I"] != first["M"]:
            raise ValueError("I and M must share the original interactive run")
        initial, start = phase(first[label], one)
        final, end = phase(second[label], two, initial)
        identity = {k: final[k] for k in ("config", "iso", "binary")}
        if shared is None:
            shared = identity
        if identity != shared or final != training:
            raise ValueError("inconsistent experiment configuration")
        pair, saved = [], []
        for p, m, text in zip(tests, metas, TASKS, strict=True):
            if not isinstance(m.get("guest_devices"), list) or "dialogue_sha256" in m:
                raise ValueError("missing device evidence or unexpected dialogue in isolated test")
            rows = social_test.branch(p, m, final, text)
            pair.append(rows)
            saved.append(checkpoint(p, m, 2*LENGTH+24, rows))
        prefixes[label] = {w: [r["image"] for r in rows[:LOOK]]
                           for w, rows in zip(WORDS, pair, strict=True)}
        images = pixels(tests, pair)
        scores = {w: rate_transfer.score(rows, w[0]) for w, rows in zip(WORDS, pair, strict=True)}
        totals = {k: sum(s[k] for s in scores.values()) for k in social_test.FIELDS}
        arms[label] = dict(phases=[start, end], tests=saved, pixels=images, scores=scores, totals=totals,
                           first_order="".join(s["sent_trace"][LOOK-1] for s in scores.values()))
    if len(set(second.values())) != 4 or len(set(first.values())) != 3:
        raise ValueError("unexpected practice fork")
    mismatches, deltas = {}, {}
    for a, b in combinations(PHASES, 2):
        tag = f"{b}-{a}"
        mismatches[tag] = {w: [n for n, (x, y) in enumerate(zip(prefixes[a][w], prefixes[b][w],
                                                              strict=True), 1) if x != y] for w in WORDS}
        deltas[tag] = {k: arms[b]["totals"][k]-arms[a]["totals"][k] for k in social_test.FIELDS}
    return dict(shared=shared, tasks=TASKS, glyph_xywh=GLYPH, shared_interactive_first=True,
                arms=arms, comparisons=deltas, same_task_mismatches=mismatches,
                identical_prefixes=not any(v for pair in mismatches.values() for v in pair.values()),
                all_glyph_only=all(a["pixels"]["all_glyph_only"] for a in arms.values()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folders", type=Path, nargs=8)
    print(json.dumps(audit(parser.parse_args().folders), indent=2, allow_nan=False))
