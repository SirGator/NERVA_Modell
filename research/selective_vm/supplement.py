"""Cross-check the altered Debian presentation against prior RGB records, without a network."""

import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

from generalization import native
from neural_scaling.metrics import csv_write
from neural_scaling.runner import digest, load, save
from observatory import journal
from sensory_field.inputs import BINARY

from .capture import HERE, PAIRS, VIEWS, debian, references
from .extract import checked_difference, compare, records, require
from .history import signature
from .novel import SETTINGS

RESULTS = HERE / "results"


def novel_raw(root, prior):
    _, ref = references()
    bank, evidence = {}, {}
    blanks = {}
    for family, pair in PAIRS.items():
        folder = root / str(family)
        meta = debian.verify(folder)
        require(meta["iso"] == ref["iso"] and meta["snapshot"] == ref["snapshot"], "changed snapshot")
        require(meta["views"] == {v: list(p) for v, p in SETTINGS.items()}, "unexpected display")
        require(sorted(meta["devices"]) == sorted(ref["devices"]), "unexpected devices")
        trials = records(folder / "journal.jsonl")
        order = [(r["view"], r["item"]) for r in trials]
        require(
            order == [(r["view"], r["item"]) for r in prior[str(family)]["trials"]], "different input order"
        )
        actions = records(folder / "actions.jsonl")
        keys = [a["values"] for a in actions if a["type"] == "keys" and a["values"]]
        expected = []
        for i, (v, k) in enumerate(order):
            if i % 2 == 0:
                expected.extend([["ctrl", "shift", "equal"]] * SETTINGS[v][-1])
            expected.extend([["spc"], ["ctrl", "u"], [k], ["ctrl", "u"]])
        require(
            all(a["origin"] == "extern" for a in actions) and keys == expected, "unexpected key sequence"
        )
        clock = records(folder / "clock.jsonl")
        require(clock and all(r["fps"] == 10 for r in clock), "unexpected recorder settings")
        meta["clock"] = {"start": clock[0]["start"], "last": clock[-1]["captured"], "samples": len(clock)}
        frames = {(r["view"], r["item"]): r["frames"] for r in trials}
        packets, bounds = [], []
        with TemporaryDirectory() as work, native.process(BINARY, folder, Path(work)) as send:
            for glyph in pair:
                for view in VIEWS:
                    pair_frames = frames[view, glyph]
                    require(pair_frames[0] == blanks.setdefault(view, pair_frames[0]), "unmatched blank")
                    answer = send("encode", frames=pair_frames)
                    require((answer["width"], answer["height"]) == (1280, 800), "display geometry")
                    packet = answer["stimulus"]
                    bounds.append(checked_difference(folder, pair_frames, packet["changes"]))
                    packets.append(packet)
        bank[str(family)] = packets
        evidence[str(family)] = {"recording": meta, "trials": trials, "bounds": bounds}
    return bank, evidence


def overlap(first, first_meta, novel, novel_meta, history):
    ref = {name: [pair for group in groups for pair in group["rows"]] for name, groups in history.items()}
    blocks = []
    for condition, bank, meta in (("first", first, first_meta), ("novel", novel, novel_meta)):
        batch = compare(bank, meta, None)
        current = []
        for row in batch:
            changes = bank[str(row["family"])][row["index"]]["changes"]
            current.append(signature([row["blank"], row["shown"]], changes))
            for key in ("lr0071_pair", "lr0073_delta", "lr0074_key", "lr0074_delta"):
                del row[key]
        for name, archive in ref.items():
            for metric, project in (
                ("frame_pair", lambda s: tuple(s[:2])),
                ("shown", lambda s: s[1]),
                ("delta", lambda s: s[2]),
                ("translated", lambda s: s[3]),
            ):
                older = {project(s) for s in archive}
                hits = sum(project(s) in older for s in current)
                blocks.append(
                    {
                        "condition": condition,
                        "reference": name,
                        "metric": metric,
                        "matches": hits,
                        "n": len(current),
                        "prior_records": len(archive),
                        "prior_distinct": len(older),
                    }
                )
        if condition == "first":
            ref["first"] = current
    return batch, blocks


def supplement(raw, out, history):
    first = load(RESULTS / "bank.json.gz")
    first_meta = load(RESULTS / "evidence.json.gz")
    bank, meta = novel_raw(raw, first_meta)
    historical = load(history)
    rows, blocks = overlap(first, first_meta, bank, meta, historical)
    out.mkdir(exist_ok=True, parents=True)
    save(out / "novel.json.gz", bank)
    save(out / "novel_evidence.json.gz", meta)
    save(out / "previous.json.gz", historical)
    csv_write(out / "novel_audit.csv", rows)
    csv_write(out / "overlap.csv", blocks)
    manifest = {
        "sha256": journal.fingerprint(out / "novel.json.gz"),
        "payload": digest(bank),
        "evidence": digest(meta),
        "previous": digest(historical),
        "encoder": journal.fingerprint(BINARY),
        "first": digest(first),
        "first_evidence": digest(first_meta),
        "sources": {
            p.name: journal.fingerprint(p) for p in (HERE / "novel.py", HERE / "history.py", Path(__file__))
        },
    }
    save(out / "novel_manifest.json", manifest)
    print("supplement", manifest["sha256"], "payload", manifest["payload"])
    for row in blocks:
        print(row["condition"], row["reference"], row["metric"], row["matches"])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--history", type=Path, default=RESULTS / "previous.json.gz")
    a = p.parse_args()
    supplement(a.folder, a.out, a.history)
