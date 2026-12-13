"""The development set is the only selection signal. Store all 48 arms."""

from pathlib import Path
import argparse
from capability_lab.choice import call
from capability_lab.experiment import check, save
from corroboration.evaluate import write
from .corpus import partition, strict
from .features import MODES, RULES, EPOCHS, vocabulary, encode, course, choose


def run(binary, root, out):
    items, names, y = partition(root, "train", True)
    test, labels, dev = partition(root, "validation", True)
    check(names == labels, "different class order")
    fresh = {q.key for q in strict(root, "validation")}
    records = []
    raw = []
    for mode in MODES:
        vocab = vocabulary(items, mode)
        probes = encode(test, vocab, mode)
        for rule in RULES:
            job = dict(
                course(items, y, vocab, mode, rule, max(EPOCHS)), probes=probes, checkpoints=EPOCHS
            )
            (data,) = call(binary, "allocate", [job])
            check(data["state"] is None, "development state export")
            raw.append(data)
            for rec in data["frames"]:
                for head in ("raw", "mean"):
                    hits = [q.key for q, b in zip(test, rec[head], strict=True) if b == dev[q.key]]
                    records.append(
                        dict(
                            mode=mode,
                            rule=rule,
                            inputs=len(vocab),
                            epoch=rec["epoch"],
                            readout=head,
                            correct=len(hits),
                            unique=len(fresh.intersection(hits)),
                            missing=rec[head].count(None),
                            updates=rec["updates"],
                        )
                    )
            print(mode, rule, max(r["correct"] for r in records[-6:]), flush=True)
    check(len(records) == 48, "missing arms")
    save(out / "development.json.gz", raw)
    report = dict(count=len(test), strict=len(fresh), arms=records, winner=choose(records))
    write(out / "selection.json", report)
    print(report["winner"])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("binary", "root", "out"):
        p.add_argument(name, type=Path)
    run(**vars(p.parse_args()))
