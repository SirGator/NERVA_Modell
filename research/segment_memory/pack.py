"""Persist trained sparse contact rows for keyed retrieval. No evaluation records are stored."""

import argparse
from contextlib import closing
from pathlib import Path
import sqlite3
import shutil

from capability_lab.experiment import check, dump, read, signature
from corroboration.evaluate import read as load, write
from role_feedback.circuit import model
from role_feedback.path_study import branch, BASE
from role_feedback.fit import summary
from .decode import metadata
from .task import spec


def insert(db, tag, net):
    rows = net["state"]["rows"]
    vocabulary = net["vocabulary"] if net["mode"] == "D" else net["vocab"]
    check(len(vocabulary) == len(rows), "different channel counts")
    db.executemany(
        "INSERT INTO contacts VALUES(?,?,?,?)",
        (
            (tag, feature, i, dump(row))
            for i, (feature, row) in enumerate(zip(vocabulary, rows, strict=True))
        ),
    )
    return dict(
        mode=net["mode"], outputs=net["state"]["outputs"], count=len(rows), digest=signature(net)
    )


def run(base, trained, settings, out, inner=None):
    files, info, choice = metadata(base, trained)
    feedback = load(base / "development/policy.json")
    config = load(settings / "selection.json")
    check(
        config["training"] == signature(files) and feedback["models"] == signature(info),
        "incompatible models",
    )
    corpus = info["corpus"]
    view = feedback["deployed"]
    check(
        (view, choice["chosen"])
        == (("stable", "new_fresh") if corpus == "mtop" else ("roles", "original")),
        "unknown routing",
    )
    check(
        choice["inputs"]
        == dict(
            policy=signature(feedback), training=signature(load(base / "trajectory/training.json"))
        ),
        "changed first decision",
    )
    selected = config["chosen"]
    check(
        selected["direction"] in ("reverse", "forward") and selected["quarter"] in range(5),
        "invalid direction",
    )
    mix = choice["settings"]["new"] if corpus == "mtop" else BASE
    folder = base / "models"
    manifest = dict(
        version=1,
        corpus=corpus,
        intents=info["intents"],
        roles=info["roles"],
        blend=mix,
        feedback=view,
        gate=feedback["selected"][view],
        outer=selected,
        nets={},
    )
    if corpus == "mtop":
        check(inner is not None, "missing nested readers")
        inside, policy, links, decision = inner
        tree = load(policy / "tree_choice.json")
        bindings = load(decision / "bindings.json")
        check(
            tree["inputs"] == spec(inside, settings) and tree["chosen"]["method"] == "full",
            "wrong tree reader",
        )
        check(
            bindings["inputs"]
            == dict(policy=signature(tree), links=signature(load(links / "links.json"))),
            "wrong links",
        )
        manifest.update(tree=tree["chosen"], links=bindings["chosen"])
    else:
        check(inner is None, "MASSIVE is flat")
    out.mkdir(mode=0o700)
    path = out / "contacts.sqlite"
    with closing(sqlite3.connect(path)) as db, db:
        db.execute(
            "CREATE TABLE contacts (reader TEXT, feature TEXT, position INTEGER NOT NULL, weights BLOB NOT NULL, PRIMARY KEY(reader,feature)) WITHOUT ROWID"
        )

        def add(tag, net):
            manifest["nets"][tag] = insert(db, tag, net)
            print(tag, manifest["nets"][tag]["count"], flush=True)

        add("best", model(folder, info, "best"))
        add("feedback", model(folder, info, "typed" if view == "stable" else "roles"))
        add("joint", model(folder, info, "joint"))
        add(
            "sequence",
            branch(base / "trajectory", info)
            if corpus == "mtop"
            else model(folder, info, "sequence"),
        )
        if selected["quarter"]:
            for mode in ("joint", "sequence"):
                name = selected["direction"] + "_" + mode
                net = read(trained / (name + ".json.gz"))
                check(
                    summary(net) == files["files"][name]
                    and net["mode"] == mode
                    and net["names"] == info["roles"]
                    and net["intents"] == info["intents"],
                    "wrong second model",
                )
                add("second_" + mode, net)
                del net
        check(db.execute("PRAGMA quick_check").fetchone() == ("ok",), "damaged contact table")
    if inner is not None:
        for name in ("training.json", "inside.json.gz", "full.json.gz"):
            shutil.copyfile(inside / name, out / name)
        shutil.copyfile(links / "links.json", out / "links.json")
        key = manifest["links"]["method"]
        if key in ("role", "lexical"):
            shutil.copyfile(links / (key + ".json.gz"), out / (key + ".json.gz"))
    write(out / "config.json", manifest)
    print("index", corpus, path.stat().st_size)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("base", "trained", "settings", "out"):
        p.add_argument(name, type=Path)
    p.add_argument("--inner", nargs=4, type=Path)
    run(**vars(p.parse_args()))
