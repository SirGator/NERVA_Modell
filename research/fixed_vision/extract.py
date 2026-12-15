"""Check every pixel and the lab journal. Archive only signed physical differences."""

import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from generalization import native
from neural_scaling.runner import digest, load, save
from observatory import journal
from selective_vm.capture import PAIRS, debian, references
from selective_vm.extract import checked_difference, records, require
from selective_vm.history import signature
from sensory_field.inputs import BINARY
from .capture import MOVE, SETTINGS, VIEWS, order

HERE = Path(__file__).resolve().parent
REFERENCE = HERE.parent / "selective_vm/results"
OUTPUT = HERE / "results"


def validate(bank, evidence):
    old = load(REFERENCE / "bank.json.gz")
    previous = load(REFERENCE / "previous.json.gz")
    prior = {s[2] for series in previous.values() for case in series for s in case["rows"]}
    prior.update(digest(s["changes"]) for name in ("bank", "novel")
                 for row in load(REFERENCE / (name + ".json.gz")).values() for s in row)
    seen, blanks, tails, checks = set(), {}, {}, []
    require(set(bank) == set(evidence) == {str(f) for f in PAIRS}, "family mismatch")
    for f, glyphs in PAIRS.items():
        key = str(f)
        ev = evidence[key]["trials"]
        require([(a["view"], a["item"]) for a in ev] == order(f), "journal order")
        frames = {(a["view"], a["item"][0]): a["frames"] for a in ev}
        require(set(bank[key]) == set(VIEWS), "unexpected views")
        for view in VIEWS:
            packets = bank[key][view]
            for i, (glyph, changes) in enumerate(zip(glyphs, packets, strict=True)):
                addresses = [j for j, _ in changes]
                require(addresses and addresses == sorted(set(addresses)) and
                        min(addresses) >= 0 and max(addresses) < 1280 * 800, "invalid addresses")
                require(all(len(c) == 3 and any(c) and all(type(x) is int and -255 <= x <= 255 for x in c)
                            for _, c in changes), "invalid image")
                base = old[key][3*i]["changes"]
                shifted = [[j + MOVE[0] + MOVE[1]*1280, c] for j, c in base]
                if view == "shift":
                    require(shifted == changes, "unexpected shift")
                if view in ("one", "two"):
                    extra = [[j, c] for j, c in changes if [j, c] not in shifted]
                    require(extra and len(extra) + len(shifted) == len(changes), "target changed")
                    require(extra == tails.setdefault(view, extra), "different distractor by target")
                pair = frames[view, glyph]
                require(pair[0] == blanks.setdefault(view, pair[0]), "blank image changed")
                _, _, sha, reduced = signature(pair, changes)
                require(sha not in seen, "duplicate physical stimulus")
                seen.add(sha)
                checks.append(dict(family=f, view=view, glyph=glyph, pixels=len(changes), digest=sha,
                                   aligned=reduced, known=int(sha in prior),
                                   same_as_base=int(reduced == signature(pair, base)[3])))
    require(len(seen) == 60, "missing fresh images")
    require(all(x in tails["two"] for x in tails["one"]), "first competitor changed")
    return checks


def keys(group):
    expected = []
    for i, (view, item) in enumerate(group):
        if i % 2 == 0:
            if view == "font":
                expected.extend([[c if c != " " else "spc"] for c in "liberation mono"])
            expected.extend([["ctrl", "shift", "equal"]] * SETTINGS[view][1])
        expected.extend([["spc"]] * len(item) + [["ctrl", "u"]])
        expected.extend([[c if c != " " else "spc"] for c in item] + [["ctrl", "u"]])
    return expected


def extract(root):
    _, ref = references()
    bank, evidence = {}, {}
    for family, pair in PAIRS.items():
        folder = root / str(family)
        meta = debian.verify(folder)
        require(meta["iso"] == ref["iso"] and meta["snapshot"] == ref["snapshot"], "different template")
        require(meta["views"] == json.loads(json.dumps(SETTINGS)), "wrong display")
        require(sorted(meta["devices"]) == sorted(ref["devices"]), "unexpected device")
        trials = records(folder / "journal.jsonl")
        actions = records(folder / "actions.jsonl")
        pressed = [a["values"] for a in actions if a["type"] == "keys" and a["values"]]
        require(all(a["origin"] == "extern" for a in actions)
                and pressed == keys(order(family)), "unexpected lab action")
        clock = records(folder / "clock.jsonl")
        require(clock and all(r["fps"] == 10 for r in clock), "unexpected recording")
        meta["clock"] = {"start": clock[0]["start"], "last": clock[-1]["captured"], "samples": len(clock)}
        frames = {(r["view"], r["item"][0]): r["frames"] for r in trials}
        packets = {v: [] for v in VIEWS}
        with TemporaryDirectory() as work, native.process(BINARY, folder, Path(work)) as send:
            for v in VIEWS:
                for glyph in pair:
                    shown = frames[v, glyph]
                    data = send("encode", frames=shown)
                    require((data["width"], data["height"]) == (1280, 800), "geometry")
                    changes = data["stimulus"]["changes"]
                    checked_difference(folder, shown, changes)
                    packets[v].append(changes)
        bank[str(family)] = packets
        evidence[str(family)] = {"recording": meta, "trials": trials}
    return bank, evidence


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--raw", type=Path)
    p.add_argument("--create", action="store_true")
    args = p.parse_args()
    file, proof, audit = (OUTPUT / (n+".json.gz") for n in ("debian", "evidence", "audit"))
    if args.create:
        if not args.raw:
            p.error("raw folder required")
        packets, meta = extract(args.raw)
        checks = validate(packets, meta)
        OUTPUT.mkdir(exist_ok=True)
        for path, data in zip((file, proof, audit), (packets, meta, checks)):
            require(not path.exists(), "archive already exists")
            save(path, data)
        save(OUTPUT / "capture.json", {"encoder": journal.fingerprint(BINARY), "sha": digest(packets),
                                      "evidence": digest(meta), "extract": journal.fingerprint(Path(__file__))})
    else:
        packets, meta = load(file), load(proof)
        checks = validate(packets, meta)
        require(checks == load(audit), "audit changed")
        cap = load(OUTPUT / "capture.json")
        require((cap["sha"], cap["evidence"]) == (digest(packets), digest(meta)), "different data")
        if args.raw:
            require((packets, meta) == extract(args.raw), "different raw reconstruction")
    for view in VIEWS:
        part = [r for r in checks if r["view"] == view]
        print(view, *(sum(r[k] for r in part) for k in ("pixels", "known", "same_as_base")))
