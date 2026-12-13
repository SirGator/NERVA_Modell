"""Re-create the locked E9a readout, then replace only blind probes with fresh E9f images."""
import argparse
from collections import Counter
import json
from pathlib import Path
import subprocess

from echo import stop_audit as stop
from echo.audit import require
from observatory import journal
from . import fields, visual


def verify_archive(archive):
    items = {name: checksum for checksum, name in
             (line.split(maxsplit=1) for line in (archive/"SHA256SUMS").read_text().splitlines())}
    for path in ("model", "report.json", "inputs.sha256"):
        require(journal.fingerprint(archive/path) == items[path], "changed archive")
    recorded = {name: checksum for checksum, name in
                (line.split(maxsplit=1) for line in (archive/"inputs.sha256").read_text().splitlines())}
    for path in (Path(fields.__file__), Path(visual.__file__)):
        require(journal.fingerprint(path) == recorded["research/fast_memory/"+path.name],
                "changed locked model input code")
    old = json.loads((archive/"report.json").read_text())
    require(old["binary"] == items["model"], "wrong original model")
    return old


def fresh(lab, guest, old, mapping, rect):
    folder = lab/"09"/"stop"/guest
    meta, rows = stop.archive(folder, journal.fingerprint(lab/"09"/"echo-stop"))
    require(stop.schedule(meta, rows) == mapping, "different output layout")
    prior = json.loads((lab/"09"/guest/"meta.json").read_text())
    require(all(meta[k] == prior[k] for k in ("seed", "iso", "layout", "templates", "blank")),
            "different guest, rendering or calibration")
    known = {row["cue"]: row["stimulus"] for row in old}
    seen = {key for row in old for key in (row["before"], row["stimulus"], row["demonstration"], row["answer"])}
    for row in journal.entries(lab/"08"/guest):
        if row["stage"] == "calibration":
            seen.update(row[k] for k in ("before", "answer"))
    stop.stable(folder, meta, rows, known)
    tests = [r for r in rows if r["arm"] == "S" and r["phase"] == "blind" and r["cue"] in stop.FRESH]
    keys = {r["stimulus"] for r in tests}
    require(len(keys) == 28 and keys.isdisjoint(seen), "repeated or previously seen image")
    require(all(r["stimulus"] not in keys for r in rows if r["phase"] != "blind"), "training leakage")
    blank = fields.image(folder, meta["blank"])
    inputs = []
    for r in tests:
        key = r["stimulus"]
        require(r["before"] == r["after"] == meta["blank"] and r["demonstration"] == key
                and r["feedback"] is None and r["example"] is None, "help in blind trial")
        require(all(len([s for s in rows if s["arm"] == a and s["cue"] == r["cue"]
                         and s["stimulus"] == key and s["phase"] == "blind"]) == 1
                    for a in stop.LIMIT), "inconsistent re-exposure")
        inputs.append(fields.encode(blank, fields.image(folder, key), rect) or [0])
    return tests, inputs, dict(journal=meta["hashes"]["journal.jsonl"], displays=meta["hashes"]["stable.jsonl"])


def evaluate(lab, archive):
    original = verify_archive(archive)
    out = {}
    for guest in visual.GUESTS:
        old = original["guests"][guest]
        rows, mapping, effects, hashes = visual.recording(lab, guest)
        rect, size, codes = fields.field_codes(lab, guest, rows)
        require(old["hashes"] == hashes and old["geometry"] == list(rect) and old["fields"] == size-1,
                "changed E9a data")
        tests, stimuli, source = fresh(lab, guest, rows, mapping, rect)
        records = {}
        for arm in visual.mixed.ARMS:
            request, _ = visual.episode(rows, effects, arm, "delta")
            fields.prepare(request, rows, "pairs", size, codes, arm)
            request["probes"] = stimuli
            reply = json.loads(subprocess.check_output([archive/"model"], input=journal.compact(request)+"\n",
                                                       text=True))
            require(reply["training"] == old["runs"][arm]["pairs"]["delta"]["output"]["training"],
                    "training voltages changed")
            error = visual.verify(fields.expanded(request), reply)
            hits = Counter()
            for row, probe in zip(tests, reply["probes"], strict=True):
                glyphs = row["cue"].strip()
                group = "single" if len(glyphs) == 1 else "repeat" if glyphs[0] == glyphs[1] else "mixed"
                label = "a" if group == "single" else "d"
                require(row["expected"] == label, "target mismatch")
                hits[group] += int(probe["port"] is not None and mapping[probe["port"]] == label)
            records[arm] = dict(hits=hits, error=error, probes=reply["probes"])
        patterns = Counter(map(tuple, stimuli))
        known = {tuple(c) for c in codes.values()}
        new_codes = sum(frequency for code, frequency in patterns.items() if code not in known)
        out[guest] = dict(holdout=source, records=records, new_codes=new_codes,
                          codes=[dict(active=list(k), frequency=v) for k,v in sorted(patterns.items())])
    return dict(binary=original["binary"], original=journal.fingerprint(archive/"report.json"), guests=out)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab", type=Path)
    parser.add_argument("archive", type=Path)
    args = parser.parse_args()
    print(json.dumps(evaluate(args.lab.resolve(), args.archive.resolve()), allow_nan=False, indent=2))
