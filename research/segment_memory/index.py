"""Evaluate the trained networks with only the contact rows required by the input."""

from contextlib import closing
import json
from pathlib import Path
import sqlite3

import numpy as np
from allocation.features import features
from capability_lab.experiment import check
from clarification.crossfit import probe
from corroboration.evaluate import read as load
from role_feedback.circuit import gaps, request, respond, route
from role_feedback.context import offer
from role_feedback.fit import describe
from role_memory.integration import combine
from role_memory.signals import receptive, recurrent, currents, extract
from .decode import combine_readers
from .fit import flipped


def subset(db, config, tag, active):
    """Keep row order so summing f32 currents has the original rounding order."""
    keys = sorted(active)
    rows = []
    for i in range(0, len(keys), 500):
        chunk = keys[i : i + 500]
        params = ",".join("?" for _ in chunk)
        sql = f"SELECT position,feature,weights FROM contacts WHERE reader=? AND feature IN ({params})"
        rows.extend(db.execute(sql, (tag, *chunk)))
    rows.sort()
    info = config["nets"][tag]
    check(
        rows
        and rows[0][0] >= 0
        and rows[-1][0] < info["count"]
        and all(a[0] < b[0] for a, b in zip(rows, rows[1:])),
        "invalid channel order",
    )
    state = dict(outputs=info["outputs"], rows=[json.loads(r[2]) for r in rows])
    names = [r[1] for r in rows]
    if info["mode"] == "D":
        return dict(state=state, mode="D", vocabulary=names)
    return dict(state=state, mode=info["mode"], names=config["roles"], vocab=names)


def classify(binary, db, config, tag, lines):
    active = {""}
    for q in lines:
        active.update(features(q.text, "D"))
    return probe(binary, subset(db, config, tag, active), lines)


def marks(binary, db, config, prefix, lines, ids):
    active = set()
    for q, c in zip(lines, ids, strict=True):
        for i in range(len(q.terms)):
            active.update(receptive(q.terms, i, c, "joint"))
    raw, _ = currents(binary, subset(db, config, prefix + "joint", active), lines, ids)
    for i in range(2 + 2 * len(config["roles"])):
        active.update(recurrent(i))
    seq, edges = currents(binary, subset(db, config, prefix + "sequence", active), lines, ids)
    mix = config["blend"]
    return combine(raw, seq, edges, mix["mix"], mix["offset"])


def outer(binary, folder, lines, corpus):
    config = load(folder / "config.json")
    check(config["corpus"] == corpus and config["version"] == 1, "wrong index")
    roles, names = config["roles"], config["intents"]
    view = config["feedback"]
    n = len(lines)
    check(n and view in ("stable", "roles"), "wrong view or empty input")
    path = Path(folder / "contacts.sqlite").resolve().as_uri() + "?mode=ro&immutable=1"
    with closing(sqlite3.connect(path, uri=True)) as db:
        initial = classify(binary, db, config, "best", lines)
        pairs = [offer(v) for v in initial]
        ids = [a for a, _ in pairs] + [b for _, b in pairs]
        values, edges = marks(binary, db, config, "", lines + lines, ids)
        layouts = extract(lines + lines, ids, roles, values, edges)
        support = layouts if view == "stable" else layouts[:n]
        texts = describe(
            lines + lines if view == "stable" else lines,
            [v[1] for v in support],
            roles,
            "typed" if view == "stable" else "roles",
        )
        late = classify(binary, db, config, "feedback", texts)
        delta = gaps(late[:n], pairs)
        if view == "stable":
            delta = [min(x, y) for x, y in zip(delta, gaps(late[n:], pairs), strict=True)]
        gate = config["gate"]
        bundle = dict(
            first=layouts[:n],
            second=layouts[n:],
            gap=gaps(initial, pairs, True),
            signals={view: delta},
        )
        (bits,) = respond(binary, [request(bundle, view, gate["gain"], gate["hold"])])
        original = route(bundle, bits)
        settings = config["outer"]
        direction, share = settings["direction"], settings["quarter"] / 4
        answers = original
        if share:
            picked = [v[0] for v in original]
            rows = [flipped(q) for q in lines] if direction == "reverse" else lines
            extra = marks(binary, db, config, "second_", rows, picked)
            mask = np.repeat(bits, [len(q.terms) for q in lines])
            size = len(mask)
            chosen = np.where(mask[:, None], values[size:], values[:size])
            answers = combine_readers(
                lines, picked, roles, (chosen, edges), extra, direction, share
            )
    steps = []
    for i, (a, b) in enumerate(pairs):
        check(original[i][0] == answers[i][0], "different intent")
        steps.append(
            dict(
                first=names[a] if a is not None else None,
                alternate=names[b] if b is not None else None,
                switched=bits[i],
                direction=direction,
                share=share,
                segmentation_changed=answers[i] != original[i],
            )
        )
    return answers, steps, config
