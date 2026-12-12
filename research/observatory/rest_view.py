"""Generate a local paired player for the eight REST file trials, without a server."""
import argparse
import json
import os
from pathlib import Path
import re

from . import journal, rest_test, social_train


def timeline(rows, actions, clock):
    """Match the first camera sample after input and each completed decision and release."""
    if (not clock or any(s["frame"] != i or s["fps"] != 10 or s["repeated"]
                         or i and s["captured"] <= clock[i-1]["captured"]
                         for i, s in enumerate(clock))):
        raise ValueError("need a complete 10 Hz camera clock")
    device = iter(a for a in actions if a["origin"] == "neuronal")

    def index(t):
        return next((s["frame"] for s in clock if s["captured"] >= t), len(clock))

    start = index(rows[0]["t"])
    if start >= index(rows[0]["decided"]):
        raise ValueError("camera missed the handover")
    boundaries, stops = [], [start]
    for i, r in enumerate(rows):
        last = r["decided"]
        for keys in ([r["sent"], []] if r["sent"] else [[]]):
            event = next(device, None)
            if (not event or event["type"] != "keys" or event["values"] != keys or event["t"] < last):
                raise ValueError("missing or misplaced actuator event")
            last = event["t"]
        first = index(last)
        end = index(rows[i+1]["decided"]) if i+1 < len(rows) else len(clock)
        if first >= end:
            raise ValueError("no image of the completed actuation")
        boundaries.append(first)
        # Allow the editor to repaint, without crossing the next decision.
        stops.append(min(end-1, first+2))
    if next(device, None) is not None:
        raise ValueError("unexpected remaining actions")
    return dict(boundaries=boundaries, stops=stops, n=len(clock))


def build(source, report, films):
    paths = [source/f"rest{arm}{word}71" for arm in "RFKZ" for word in rest_test.WORDS]
    checks = rest_test.audit(paths, report)
    if not checks["identical_starts"] or not all(a["glyph_only"] for a in checks["arms"].values()):
        raise ValueError("expected matched start frames")
    catalog = {}
    for p in films.glob("*/Provenance.json"):
        rec = json.loads(p.read_text())
        key = rec.get("journal_sha256")
        if key:
            if key in catalog:
                raise ValueError("ambiguous journal in film archive")
            catalog[key] = (p.parent, rec)
    result = {}
    for arm, pair in checks["arms"].items():
        result[arm] = {}
        for word, trial in pair["tests"].items():
            folder = source/trial["folder"]
            directory, rec = catalog[trial["journal"]]
            file = directory/"Full.mp4"
            if (not re.fullmatch(r"[0-9]+-[a-zA-Z0-9-]+", directory.name)
                    or rec["files"]["Full"]["sha256"] != journal.fingerprint(file)
                    or rec["source_sha256"] != journal.fingerprint(folder/"guest.mp4")):
                raise ValueError("wrong or changed full film")
            rows = list(journal.entries(folder))
            timing = timeline(rows, social_train.read(folder/"actions.jsonl"), social_train.read(folder/"clock.jsonl"))
            full = rec["files"]["Full"]
            if int(full["nb_frames"]) != timing["n"] or full["avg_frame_rate"] != "10/1":
                raise ValueError("the film does not share the recording clock")
            result[arm][word] = dict(file=directory.name+"/Full.mp4", trace=trial["trace"],
                                     counts=[r["motor"] for r in rows], **timing)
    template = Path(__file__).with_suffix(".html").read_text()
    page = template.replace("/*DATA*/null", journal.compact(result).replace("<", r"\u003c"))
    if page == template:
        raise ValueError("missing data slot")
    target = films/"Vergleich.html"
    temporary = target.with_suffix(".tmp")
    with temporary.open("x") as stream:
        stream.write(page)
    temporary.replace(target)


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("report", type=Path)
    parser.add_argument("films", type=Path)
    build(**vars(parser.parse_args()))
