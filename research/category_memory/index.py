"""An index of the selected word and category currents for single-utterance use."""

import argparse
from contextlib import closing
from pathlib import Path
import sqlite3

from capability_lab.experiment import check, read, save, signature
from corroboration.evaluate import read as load, write
from segment_memory.index import subset
from segment_memory.pack import insert
from role_feedback.fit import summary
from .features import dictionary
from .learn import sums
from .study import inputs
from .currents import signals


def pack(base, groups, trained, policy, out):
    old = load(base / "model/config.json")
    files = load(trained / "readers.json")
    selection = load(policy / "selection.json")
    bank = dictionary(groups)
    check(
        signature(bank) == files["source"] and selection["inputs"] == inputs(old, files),
        "changed upstream selection",
    )
    train = read(groups / "learning.json.gz")
    width = len(train["vocab"])
    centers = []
    for j, r in enumerate(train["records"]):
        labels = r["frames"][-1]["labels"]
        check([bank["groups"][w][j] for w in train["words"]] == labels, "members")
        net, norms = sums(train["cues"], labels, r["size"], width)
        check(norms == r["frames"][-1]["norms"], "norms")
        centers.append(dict(state=net, norms=norms))
    bank.update(vocab=train["vocab"], centers=centers)
    out.mkdir(mode=0o700)
    save(out / "words.json.gz", bank)
    config = dict(
        base=signature(old),
        roles=old["roles"],
        selection=selection,
        nets={},
        dictionary=signature(bank),
        corpus=old["corpus"],
    )
    with closing(sqlite3.connect(out / "contacts.sqlite")) as db, db:
        db.execute(
            "CREATE TABLE contacts (reader TEXT, feature TEXT, position INTEGER NOT NULL, weights BLOB NOT NULL, PRIMARY KEY(reader,feature)) WITHOUT ROWID"
        )
        for mode in ("wide", "learned"):
            model = read(trained / (mode + ".json.gz"))
            check(
                summary(model) == files["files"][mode]
                and model["mode"] == mode
                and model["intents"] == old["intents"]
                and model["names"] == old["roles"],
                "reader",
            )
            config["nets"][mode] = insert(db, mode, model)
            print(mode, config["nets"][mode]["count"], flush=True)
            del model
    write(out / "config.json", config)


def restore(folder, old):
    config = load(folder / "config.json")
    bank = read(folder / "words.json.gz")
    check(
        config["base"] == signature(old) and config["dictionary"] == signature(bank),
        "different index",
    )
    return config, bank


def response(binary, folder, config, mode, questions):
    keys = {v for row in questions for v in row}
    path = (folder / "contacts.sqlite").resolve().as_uri() + "?mode=ro&immutable=1"
    with closing(sqlite3.connect(path, uri=True)) as db:
        network = subset(db, config, mode, keys)
    return signals(binary, network, questions)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("base", "groups", "trained", "policy", "out"):
        p.add_argument(name, type=Path)
    pack(**vars(p.parse_args()))
