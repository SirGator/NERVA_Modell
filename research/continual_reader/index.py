"""Store the source and the selected continued network. Both read the same text."""

import argparse
from contextlib import closing
from pathlib import Path
import sqlite3

from capability_lab.experiment import check, read, save, signature
from corroboration.evaluate import read as load, write
from role_feedback.ask import present
from segment_memory.pack import insert
from .assessment import choice
from .fit import METHODS
from .inference import original, resumed, interpret


def pack(out, stage, source):
    info, first, last = source
    out.mkdir(mode=0o700)
    path = out / "contacts.sqlite"
    bank = info["bank"]
    save(out / "words.json.gz", bank)
    config = dict(
        intents=info["intents"],
        names=info["names"],
        roles=info["names"],
        words=signature(bank),
        stage=stage,
        nets={},
    )
    with closing(sqlite3.connect(path)) as db, db:
        db.execute(
            "CREATE TABLE contacts (reader TEXT, feature TEXT, position INTEGER NOT NULL, weights BLOB NOT NULL, PRIMARY KEY(reader,feature)) WITHOUT ROWID"
        )
        config["nets"]["intent"] = insert(
            db, "intent", dict(mode="D", state=first, vocabulary=info["lexicon"])
        )
        config["nets"]["role"] = insert(
            db, "role", dict(mode="learned", state=last, vocab=info["vocab"])
        )
    write(out / "config.json", config)


def run(stored, context, words, readers, policy, out, models):
    selection = load(policy / "policy.json")
    design = load(stored / "design.json")
    selected = selection["choice"]
    check(
        selected == choice(selection["scores"]) and selection["order"] == design["previous"],
        "different selection",
    )
    model = models[METHODS.index(selected)]
    check(load(model / "training.json")["method"] == selected, "wrong reader")
    out.mkdir(mode=0o700)
    pack(out / "before", "original", original(context, words, readers))
    pack(out / "after", selected, resumed(stored, model))
    write(
        out / "selection.json",
        dict(
            method=selected,
            previous=selection["order"],
            second=design["other"],
            policy=signature(selection),
        ),
    )
    print("index", selection["order"], selected, flush=True)


def infer(binary, folder, lines, stage):
    check(stage in ("before", "after", "coarse"), "unsupported reader")
    config = load(folder / stage / "config.json")
    manifest = load(folder / "selection.json")
    bank = read(folder / stage / "words.json.gz")
    expected = {"before": "original", "after": manifest["method"], "coarse": "coarse"}
    check(
        signature(bank) == config["words"]
        and config["roles"] == config["names"]
        and config["stage"] == expected[stage],
        "index changed",
    )
    config["bank"] = bank
    path = (folder / stage / "contacts.sqlite").resolve().as_uri() + "?mode=ro&immutable=1"
    with closing(sqlite3.connect(path, uri=True)) as db:
        rows, details = interpret(binary, lines, config, db=db)
    texts = []
    for q, r, (i, j, g) in zip(lines, rows, details, strict=True):
        doc = present(q, r, None, config["intents"], "mtop", False)
        doc["decision"] = dict(
            stage=stage,
            method=config["stage"],
            first=doc["intent"],
            alternate=None if j is None else config["intents"][j],
            gap=g,
        )
        texts.append(doc)
    return rows, texts


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("stored", "context", "words", "readers", "policy", "out"):
        p.add_argument(name, type=Path)
    p.add_argument("models", nargs=len(METHODS), type=Path)
    run(**vars(p.parse_args()))
