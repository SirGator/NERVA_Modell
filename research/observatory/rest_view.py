"""Generate a serverless comparison of the eight REST or twelve TYPE trials."""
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


def cursor_control(path, checks):
    """Only attach a cursor finding if the evidence matches this exact pair."""
    if path is None:
        return False
    arm = json.loads(path.read_text())["arms"]["K"]
    trials = checks["arms"]["K"]["tests"]
    if (arm["split"] != 22 or checks["arms"]["K"]["first_output_change"] != 22
            or not any(r["window"] == 21 and r["outside_roi"] == 18
                       and r["outside_xyxy_exclusive"] == [368, 86, 369, 104]
                       for r in arm["differences"])):
        raise ValueError("unexpected cursor contrast")
    for word, before, after in (("a7", ["a"], []), ("d7", [], ["a"])):
        test = arm["tests"][word]
        hits = [t for t in test["outside"] if t["start"] == 21]
        if (test["journal"] != trials[word]["journal"] or len(hits) != 1
                or hits[0]["first_choice"] != 22 or not hits[0]["matches_other"]
                or hits[0]["original"]["keys"] != before or hits[0]["observed"]["keys"] != after):
            raise ValueError("cursor check does not match the recorded decision")
    return True


def film_catalog(films):
    catalog = {}
    for p in films.glob("*/Provenance.json"):
        rec = json.loads(p.read_text())
        key = rec.get("journal_sha256")
        if key:
            if key in catalog:
                raise ValueError("ambiguous journal in film archive")
            catalog[key] = (p.parent, rec)
    return catalog


def clip(source, catalog, trial):
    folder = source/trial["folder"]
    if trial["journal"] not in catalog:
        raise ValueError(f"missing film for {folder.name}")
    directory, rec = catalog[trial["journal"]]
    full = rec["files"]["Full"]
    if (not re.fullmatch(r"[0-9]+-[a-zA-Z0-9-]+", directory.name)
            or full["sha256"] != journal.fingerprint(directory/"Full.mp4")
            or rec["source_sha256"] != journal.fingerprint(folder/"guest.mp4")
            or trial.get("video_sha256", rec["source_sha256"]) != rec["source_sha256"]):
        raise ValueError("wrong or changed full film")
    clock = folder/"clock.jsonl"
    if "clock_sha256" in trial and trial["clock_sha256"] != journal.fingerprint(clock):
        raise ValueError("changed camera clock")
    rows = list(journal.entries(folder))
    trace = trial["trace"]
    if (len(rows) != 24 or not re.fullmatch("[ad-]{24}", trace)
            or any(r["sent"] != ([] if key == "-" else [key]) for r, key in zip(rows, trace))):
        raise ValueError("trace disagrees with journal")
    timing = timeline(rows, social_train.read(folder/"actions.jsonl"), social_train.read(clock))
    if int(full["nb_frames"]) != timing["n"] or full["avg_frame_rate"] != "10/1":
        raise ValueError("the film does not share the recording clock")
    return dict(file=directory.name+"/Full.mp4", trace=trace, counts=[r["motor"] for r in rows], **timing)


def type_data(source, catalog, study):
    result = dict(type=True, pairs={})
    for points in ("10", "28"):
        for arm in "FKZ":
            key = points+arm
            pair = study["sizes"][points]["arms"][arm]
            result[key] = {}
            for word in ("a9", "d9"):
                trial = pair["tests"][word]
                if trial["folder"] != f"glyphsize{key}{word}71":
                    raise ValueError("wrong TYPE condition")
                meta = journal.validated(source/trial["folder"])
                if meta["journal_sha256"] != trial["journal"] or meta["document"]["steady_type"] != int(points):
                    raise ValueError("wrong TYPE journal or size")
                record = clip(source, catalog, trial)
                status, text, matched = (trial[k] for k in ("status", "visible_text", "matches_sent"))
                if status in ("match", "mismatch"):
                    if (not isinstance(text, str) or not re.fullmatch("[ad]{0,24}", text)
                            or matched is not (status == "match") or matched != (text == record["trace"].replace("-", ""))):
                        raise ValueError("inconsistent visible result")
                elif status not in ("unreadable", "unstable", "insufficient_captures") or text is not None or matched is not None:
                    raise ValueError("unexpected visible result")
                result[key][word] = dict(record, status=status, visible_text=text, matches_sent=matched)
            a, d = result[key].values()
            motor = pair["motor"]
            if (motor["traces"] != [a["trace"], d["trace"]]
                    or motor["first_action"] != rest_test.first_change(a["trace"], d["trace"])
                    or motor["first_counts"] != rest_test.first_change(a["counts"], d["counts"])):
                raise ValueError("pair comparison disagrees with traces")
            result["pairs"][key] = dict(glyph=pair["all_glyph_only"], counts=motor["first_counts"],
                                        pulses=motor["first_pulse_train"])
    return result


def build(source, report, films, cursor_report=None, type_study=None):
    catalog = film_catalog(films)
    if type_study is not None:
        if report is not None or cursor_report is not None:
            raise ValueError("use only source, films and --type-study for TYPE")
        result = type_data(source, catalog, json.loads(type_study.read_text()))
        target = films/"Schriftvergleich.html"
    else:
        paths = [source/f"rest{arm}{word}71" for arm in "RFKZ" for word in rest_test.WORDS]
        checks = rest_test.audit(paths, report)
        if not checks["identical_starts"] or not all(a["glyph_only"] for a in checks["arms"].values()):
            raise ValueError("expected matched start frames")
        result = dict(cursor=cursor_control(cursor_report, checks))
        for arm, pair in checks["arms"].items():
            result[arm] = {word: clip(source, catalog, trial) for word, trial in pair["tests"].items()}
        target = films/"Vergleich.html"
    template = Path(__file__).with_suffix(".html").read_text()
    page = template.replace("/*DATA*/null", journal.compact(result).replace("<", r"\u003c"))
    if page == template:
        raise ValueError("missing data slot")
    temporary = target.with_suffix(".tmp")
    with temporary.open("x") as stream:
        stream.write(page)
    temporary.replace(target)


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("report", type=Path, nargs="?", help="REST calibration report (omit for TYPE)")
    parser.add_argument("films", type=Path)
    parser.add_argument("--cursor-report", type=Path, help="optional matched moving-image control")
    parser.add_argument("--type-study", type=Path, help="type_study JSON for Schriftvergleich.html")
    options = parser.parse_args()
    if (options.report is None) == (options.type_study is None) or options.type_study and options.cursor_report:
        parser.error("use source report films [--cursor-report PATH] or source films --type-study PATH")
    build(**vars(options))
