"""H178. Shift the top 27 rows of H176 Applications previews, offline.

The sign of a local current selects a decay rate. No motor or VM is run.
Offsets are repeated measurements on the same recorded image.
"""
import argparse
from hashlib import sha256
import os
from pathlib import Path

import numpy as np

from observatory import journal
from . import context_shift as shift, panel_memory, panel_predict as predict
from . import panel_study as lab, terminal_audit as k
from .audit import require
from .learning_lag import coefficient
from .order_replay import memory


HEIGHT, WIDTH = 27, 1280
TASKS = (50, 51, 52, 53)
CUES = "pz"
STAGES = {"start": 192, "A": 240, "B": 240, "AA": 288, "AB": 288, "BB": 288, "BA": 288}
PORTS = [k.PORTS.index(c) for c in CUES]


def components(d, q):
    """Signed readout at fixed counters. Preserve the full unshifted vector for verification."""
    require(d.n in (192, 240, 288) and q.dtype == np.int64 and q.ndim == 2 and
            q.shape[1] == 4096 and len(q) > 0 and 0 <= q.min() <= q.max() <= 255, "current bounds")
    # CheckPanelLimit covers all products, every partial sum and both readers.
    linear = panel_memory.advance(d, q[0], np.zeros(len(k.PORTS), dtype=np.int64), False)
    c = coefficient(d)
    y = d.n*q - d.sx
    require((y[0] @ c.T).tolist() == linear["current"], "linear check")
    np.sign(y, out=y)
    original = y[0] @ c.T
    selected = c[PORTS].T
    total = y @ selected
    down = y[:, shift.D96] @ selected[shift.D96]
    require(np.array_equal(original[PORTS], total[0]), "selected channels")
    return original, down.T, (total-down).T


def movement(d96, rest):
    """Count changes versus zero offset separately from adjacent cyclic crossings."""
    # Each |I| <= 4096 * 288**2 * 255 * 1024. The L1 sum of 1280 differences
    # also fits in int64. Guard both parts before adding them.
    cap = 288**2 * 255 * 1024
    require(d96.dtype == rest.dtype == np.int64 and d96.ndim == 1 and
            d96.shape == rest.shape and 0 < len(d96) <= WIDTH and
            -256*cap <= d96.min() <= d96.max() <= 256*cap and
            -3840*cap <= rest.min() <= rest.max() <= 3840*cap, "partial currents")
    v = d96+rest
    slow = v >= 0
    distance = np.abs(v-v[0])
    return dict(**shift.contrast(d96, rest), zeros=int((v == 0).sum()),
                span=int(v.max()-v.min()), low_offset=int(v.argmin()), high_offset=int(v.argmax()),
                max_delta=int(distance.max()), max_offset=int(distance.argmax()),
                l1=int(distance.sum()), shifted=int(np.count_nonzero(distance)),
                crossings=int((slow != np.roll(slow, 1)).sum()),
                one=int(v[1 % len(v)]), half=int(v[len(v)//2]))


def separation(v):
    """Images are ordered copy, wait, copy, wait. Keep both same-offset and global bounds."""
    require(v.ndim == 2 and v.shape[0] == 4 and v.shape[1] > 0, "four rows required")
    group = shift.separation(v[::2], v[1::2])
    pairs = [dict(copy=TASKS[i], wait=TASKS[j], **shift.separation(v[[i]], v[[j]]))
             for i in (0, 2) for j in (1, 3)]
    require(group["threshold"] == all(p["threshold"] for p in pairs) and
            group["stable_zero"] == all(p["stable_zero"] for p in pairs), "pair intersection")
    return group, pairs


def summarize(rows):
    index = {(r["arm"], r["cue"], r["task"]): r for r in rows}
    require(len(index) == len(rows) and set(index) ==
            {(a, c, t) for a in STAGES for c in CUES for t in TASKS}, "condition coverage")
    results = {}
    for arm, n in STAGES.items():
        group = [r for r in rows if r["arm"] == arm]
        counts = {key: sum(bool(r[key]) for r in group)
                  for key in ("changes", "d_alone", "rest_alone", "both_needed", "cancelled")}
        totals = {key: sum(r[key] for r in group)
                  for key in ("changes", "crossings", "shifted", "span", "l1", "d_alone",
                              "rest_alone", "both_needed", "cancelled")}
        quartets, pairs = [], []
        for cue in CUES:
            batch = [index[arm, cue, t] for t in TASKS]
            v = np.stack([np.add(r["d96"], r["rest"]) for r in batch])
            quartet, contrasts = separation(v)
            quartets.append(dict(cue=cue, **quartet))
            pairs.extend(dict(cue=cue, **pair) for pair in contrasts)
        results[arm] = dict(n=n, counts=counts, totals=totals, quartets=quartets, pairs=pairs)
    return results


def compare(summary):
    """Hold the last layout fixed. Positive differences mean more of the named quantity."""
    def metrics(arm):
        s = summary[arm]
        return dict(changing_rows=s["counts"]["changes"], changes=s["totals"]["changes"],
                    span=s["totals"]["span"], l1=s["totals"]["l1"],
                    separated_offsets=sum(q["zero_offsets"] for q in s["quartets"]),
                    stable_zero=sum(q["stable_zero"] for q in s["quartets"]),
                    threshold=sum(q["threshold"] for q in s["quartets"]))
    def delta(mixed, repeated):
        a, b = metrics(mixed), metrics(repeated)
        return {key: a[key]-b[key] for key in a}
    u, v = delta("AB", "BB"), delta("BA", "AA")
    return dict(AB_minus_BB=u, BA_minus_AA=v, mixed_minus_repeated={key: u[key]+v[key] for key in u})


def histories(root):
    """Use only the completed course, its start and calibrated setup. No test archive."""
    meta = k.read(root/"train/meta.json")
    require(meta.get("completed") and meta["role"] == "train" and meta["protocol"] == "H176",
            "completed H176 training required")
    study = k.read(root/"study.json")
    require(study["study"] == "H176" and meta["study"] == journal.fingerprint(root/"study.json")
            and study["setup"] == meta["setup"] == journal.fingerprint(root/"setup/meta.json")
            and HEIGHT == lab.desk.TOP and WIDTH == shift.WIDTH, "study or panel geometry")
    expected = {"start": ("start.nvm", study["artifacts"]["start.nvm"])}
    for arm, run in zip(lab.TRAIN, meta["runs"], strict=True):
        old, before = expected[arm[0] if len(arm) == 2 else "start"]
        require(run["arm"] == arm and run["count"] == 48 and not run["pending"] and
                run["tick"] == lab.START+(len(arm)-1)*lab.BLOCK and
                run["old"] == old and run["before"] == before and
                run["save"] == f"train/states/{arm}-0.nvm", "training history")
        expected[arm] = (run["save"], run["after"])
    models = {}
    for arm, n in STAGES.items():
        name, digest = expected[arm]
        require(journal.fingerprint(root/name) == digest, "changed training state")
        d = memory(root/name)
        require(d.n == n, "observation count")
        models[arm] = d
    return models, {a: pair[1] for a, pair in expected.items()}


def measure(root):
    models, fingerprints = histories(root)
    # panel_predict checks the calibration actions, task texts and frame identities.
    reference = predict.predict(root)
    entries = [e for e in k.read(root/"setup/meta.json")["entries"] if e["index"] in TASKS]
    require(tuple(e["index"] for e in entries) == TASKS and all(e["scene"] == "A" for e in entries),
            "Applications coverage")
    rows = []
    for entry in entries:
        task = entry["index"]
        raw = k.pixels(root/"setup", entry["image"]).translate(k.ATTENUATE)
        grid = np.frombuffer(raw, np.uint8).reshape(800, WIDTH, 3).sum(2, dtype=np.int16)
        x = predict.image(grid)
        q = shift.sweep(grid, HEIGHT)
        require(q.shape == (WIDTH, 4096) and np.array_equal(q[0], x), "original image")
        preview = sha256(raw).hexdigest()
        for arm, d in models.items():
            original, down, rest = components(d, q)
            if arm == "start":
                # The H176 predictor starts at n=240. Check the initial state directly.
                terms = coefficient(d)*np.sign(d.n*x-d.sx)
                expected = terms.sum(1).tolist()
            else:
                expected = predict.lookup(reference, arm, task)
            require(original.tolist() == expected, "zero-offset prediction")
            for cue, a, b in zip(CUES, down, rest, strict=True):
                rows.append(dict(arm=arm, n=d.n, task=task, cue=cue, preview=preview, original=expected,
                                 d96=a.tolist(), rest=b.tolist(), **movement(a, b)))
        del q
    summary = summarize(rows)
    return dict(protocol="H178", source=journal.fingerprint(Path(__file__)),
                sweep=journal.fingerprint(Path(shift.__file__)), predictor=reference["source"],
                study=journal.fingerprint(root/"study.json"), training=reference["training"],
                setup=journal.fingerprint(root/"setup/meta.json"), states=fingerprints,
                height=HEIGHT, width=WIDTH, scene="A", reader="signed", rows=rows,
                summary=summary, comparison=compare(summary))


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path, help="H176 archive with completed training")
    cli.add_argument("output", type=Path, help="new JSON file outside the archive")
    args = cli.parse_args()
    root, output = args.archive.resolve(), args.output.resolve()
    require(not output.exists() and not output.is_relative_to(root), "preserve archive and prior results")
    result = measure(root)
    with output.open("x") as stream:
        stream.write(journal.compact(result))
    for name, stats in result["summary"].items():
        print(name, stats["counts"]["changes"], stats["totals"]["changes"],
              [q["zero_offsets"] for q in stats["quartets"]])
    print(result["comparison"])
