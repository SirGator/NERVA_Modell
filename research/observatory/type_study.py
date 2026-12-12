"""Audit all six predeclared TYPE pairs offline, including the frozen control.

Use the private root of the twelve recordings and the REST calibration report.
An optional directory of native_check outputs must contain all twelve reports.
"""
import argparse
import json
from pathlib import Path

from . import glyph_contrast, instruction, journal, rest_test, social_test, social_train, type_line


ARMS = "FKZ"
WORDS = type_line.WORDS
TASKS = tuple("Type just the first letter of "+w for w in WORDS)


def check_restart(report, meta):
    if (report["source"] != meta["journal_sha256"] or report["binary"] != meta["binary"]
            or report["original_binary"] != meta["binary"] or report["split"] != 7
            or report["count"] != 24 or report["offset"] != 96 or report["live_state_checked"] is not True
            or report["last_sent"] != meta["native"]["last_sent"] or report["final"] != meta["native"]["sha256"]):
        raise ValueError("restart does not match the live test")


def trial(path, meta, word, line, trace, restarts):
    doc = meta["document"]
    if (meta["steps"] != 24 or meta["delay"] != .8 or doc["name"] != "Aufgabe.txt"
            or meta["native"]["offset"] != 120 or not meta.get("panel_reference")
            or line["journal"] != meta["journal_sha256"] or trace.replace("-", "") != line["sent"]):
        raise ValueError(f"{path.name} protocol or motor record differs")
    if restarts is not None:
        check_restart(json.loads((restarts/("check-"+path.name)/"report.json").read_text()), meta)
    rows = list(journal.entries(path))
    instruction.check_start(path/"start.png", path/"frames"/(rows[0]["image"]+".png"))
    metrics = {k: sum(r[k] for r in rows) for k in ("spikes", "movement", "formed", "removed", "homeostasis")}
    clock = social_train.read(path/"clock.jsonl")
    if any(s["fps"] != 10 for s in clock):
        raise ValueError("unexpected camera clock")
    keys = line["sent"]
    return dict(line, trace=trace, first_image=rows[0]["image"], first_press=keys[:1] or None,
                first_correct=keys[:1] == word[0],
                extra=max(0, len(keys)-1), no_pulses=sum(r["motor"] == [0, 0] for r in rows),
                motor_pulses=[sum(r["motor"][i] for r in rows) for i in range(2)],
                frames=len(clock), repeated=sum(s["repeated"] for s in clock), **metrics)


def pair(root, points, arm, selection, restarts):
    paths = [root/f"glyphsize{points}{arm}{w}71" for w in WORDS]
    source, metas = social_test.source(paths, "interactive" if arm == "K" else "free")
    parent = root/f"rest{arm}71"
    if any(Path(m["parent"]).resolve() != parent for m in metas):
        raise ValueError("unexpected practice folder")
    for path, meta, word in zip(paths, metas, WORDS, strict=True):
        ref = root/f"glyphsize{points}F{word}71"/"start.png"
        expected = journal.fingerprint(ref) if arm != "F" else None
        if meta.get("start_reference") != expected:
            raise ValueError("incorrect pre-handover desktop reference")
        instruction.check_start(path/"clock.png", root/"glyphsize10Fa971"/"clock.png", panel_only=True)
    practice = rest_test.practice(parent, source, arm, selection)
    w, h = type_line.GRID[points]
    rect = (type_line.X+type_line.TARGET*w, type_line.Y, w, h)
    contrast = glyph_contrast.audit(paths, rect, TASKS)
    lines = type_line.audit(paths)
    if (lines["points"] != points or contrast["checkpoint"] != practice["checkpoint"]
            or contrast["journals"] != [lines["tests"][word]["journal"] for word in WORDS]):
        raise ValueError("font size, checkpoint or journal differs across audits")
    traces = contrast["motor"]["traces"]
    tests = {word: trial(p, m, word, lines["tests"][word], t, restarts)
             for word, p, m, t in zip(WORDS, paths, metas, traces, strict=True)}
    return dict(contrast, training=practice, tests=tests, pair_success=lines["pair_success"])


def summarize(pairs):
    if set(pairs) != set(ARMS):
        raise ValueError("expected F, K and Z once per size")
    same = {w: len({p["tests"][w]["first_image"] for p in pairs.values()}) == 1 for w in WORDS}
    tests = [p["tests"][word] for p in pairs.values() for word in WORDS]
    changed = [a for a, p in pairs.items() if p["motor"]["first_press_difference"] is not None]
    timing = [a for a, p in pairs.items() if p["motor"]["first_action"] is not None and a not in changed]
    return dict(same_start=same, changed_sequence=changed, timing_only=timing,
                glyph_only=all(p["all_glyph_only"] for p in pairs.values()),
                successful=[a for a, p in pairs.items() if p["pair_success"] is True],
                inconclusive=[a for a, p in pairs.items() if p["pair_success"] is None],
                first_correct=sum(t["first_correct"] for t in tests),
                exact_visible=sum(t["exact_visible"] is True for t in tests),
                sent=sum(len(t["sent"]) for t in tests),
                **{k: sum(t[k] for t in tests) for k in ("extra", "input_matches", "no_pulses", "frames",
                                                         "repeated", "spikes", "movement", "formed", "removed")})


def audit(root, report, restarts=None):
    root = root.resolve()
    selection = rest_test.calibration(report)
    if selection["selected"] != .5:
        raise ValueError("unexpected REST motor scale")
    sizes = {}
    for points in type_line.GRID:
        pairs = {a: pair(root, points, a, selection, restarts) for a in ARMS}
        sizes[str(points)] = dict(arms=pairs, summary=summarize(pairs))
    for arm in ARMS:
        if len({s["arms"][arm]["checkpoint"] for s in sizes.values()}) != 1:
            raise ValueError("different saved states across sizes")
    return dict(calibration=selection, restarts_checked=restarts is not None, sizes=sizes)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("report", type=Path)
    parser.add_argument("--restarts", type=Path)
    print(json.dumps(audit(**vars(parser.parse_args())), indent=2, allow_nan=False))
