"""H173. Compare four contact responses on sealed H171 previews, without motor replay."""
import argparse
import os
from pathlib import Path

import numpy as np
from observatory import journal
from . import duration_replay, ordered_fields as fields, terminal_audit as k, variety_study as lab
from .audit import require
from .learning_lag import coefficient
from .letter_optics import sensor
from .long_audit import checked_lines
from .order_replay import memory

CUES = "wx"
PORTS = [k.PORTS.index(c) for c in CUES]
TASKS = tuple(range(34, 42))
COPY = np.array([t % 2 == 0 for t in TASKS])
DISTANCES = fields.DISTANCES


def responses(c, y):
    """Saturate per contact before summing. Zero remains zero."""
    sc, sy = np.sign(c), np.sign(y)
    return dict(CY=c*y, signCY=sc*y, CsignY=c*sy, signCsignY=sc*sy)


def validate_current(d, q, observed):
    # With n <= 192, each partial sum is bounded by 4096 * n³ * 255² * 1024 < 2^63.
    require(observed["n"] == d.n and len(observed["current"]) == 29, "preview observations")
    original = coefficient(d) @ (d.n*q-d.sx)
    require(original.tolist() == observed["current"], "preview current")
    return original


def archive(root):
    study = journal.fingerprint(root/"study.json")
    require(k.read(root/"study.json")["study"] == "H171", "study")
    def phase(role):
        folder = root/role
        meta, audit = (k.read(folder/f) for f in ("meta.json", "audit.json"))
        require(meta["protocol"] == audit["protocol"] == "H171" and meta["completed"]
                and audit["replayed"] and meta["role"] == audit["role"] == role
                and meta["study"] == study and audit["manifest_sha256"] == journal.fingerprint(folder/"meta.json"),
                "H171 manifest")
        return meta, audit

    train, before = phase("train")
    tests, after = phase("tests")
    require(tests["lessons"] == before["manifest_sha256"], "training origin")
    models = {}
    for arm, run in zip(lab.ARMS, train["runs"], strict=True):
        name = f"train/states/{arm}-0.nvm"
        require(run["arm"] == arm and run["save"] == name and
                run["after"] == before["endpoints"][name]["sha256"] == journal.fingerprint(root/name),
                "training state")
        d = memory(root/name)
        require(d.n == before["paths"][name]["observations"] == (96 if arm == "frozen" else 192)
                and 0 <= d.sx.min() <= d.sx.max() <= d.n*255
                and 0 <= d.sz.min() <= d.sz.max() <= d.n*1024
                and 0 <= d.sxz.min() <= d.sxz.max() <= d.n*255*1024, "training bounds")
        models[arm] = d

    folder = root/"tests"
    rows = checked_lines(folder/"journal.jsonl", tests["hashes"]["journal.jsonl"])
    frames, inputs, keys, measured = {}, {}, {}, {}
    for i, (run, case) in enumerate(zip(tests["runs"], lab.schedule(), strict=True)):
        batch = rows[6*i:6*i+6]
        duration_replay.validate(case, i, 6*i, run, batch)
        arm, task, cue = case.arm, case.task, case.cue
        old = f"train/states/{arm}-0.nvm"
        d = models[arm]
        require(run["old"] == old and run["before"] == before["endpoints"][old]["sha256"]
                and run["binary"] == "hold" and after["paths"][run["save"]]["observations"] == d.n
                and all(r["net"]["dendritic"]["n"] == d.n for r in batch), "fixed history")
        preview = batch[0]
        key = preview["image"], preview["sensor"]
        require(keys.setdefault(task, key) == key, "different preview for the same task")
        if task not in frames:
            frames[task] = sensor(folder, preview).sum(2, dtype=np.int16)
            inputs[task] = fields.encode(fields.counts(frames[task]))
        # In this lagged pathway the preview at slot 0 supplies the current at slot 1.
        current = validate_current(d, inputs[task], batch[1]["net"]["dendritic"])
        measured[arm, cue, task] = int(current[k.PORTS.index(cue)])
    require(len(measured) == 64 and len(rows) == 384, "preview coverage")
    provenance = dict(study=study, training=before["manifest_sha256"], tests=after["manifest_sha256"],
                      audits={p:journal.fingerprint(root/p/"audit.json") for p in ("train", "tests")},
                      observations={a:d.n for a, d in models.items()}, currents=len(measured)*29)
    return models, frames, np.stack([inputs[t] for t in TASKS]), measured, provenance


def score(values):
    """Two cues by eight tasks. A zero selects the slow rate, including in ablations."""
    require(values.shape == (2, 8), "cue and task coverage")
    correct = ((values >= 0) == COPY).reshape(2, 2, 4)
    words = {}
    for i, word in enumerate(("Please", "Kindly")):
        hits = correct[:, i].sum(1)
        words[word] = dict(by_cue=hits.tolist(), correct=int(hits.sum()), quartets=int((hits == 4).sum()))
    return dict(currents=values.tolist(), correct=int(correct.sum()), zeros=int((values == 0).sum()),
                quartets=int(correct.all(2).sum()), words=words)


def subsets(blocks):
    """Same nonempty distance mask for both axes, cues and tasks. No fitted choice."""
    width = len(DISTANCES)
    require(blocks.shape == (2, 8, 2, width), "ordered field dimensions")
    masks = (np.arange(1, 2**width)[:, None] >> np.arange(width)) & 1
    v = np.einsum("md,ctd->mct", masks, blocks.sum(2))
    require(np.array_equal(v[-1], blocks.sum((2, 3))), "full mask")
    ok = (v >= 0) == COPY
    # Distinguish the fixed zero gate from mere ordering or a common shifted threshold.
    copy, wait = v[:, :, 6], v[:, :, 7]
    return dict(masks=len(v), pair40_41=int(ok[:, :, 6:].all((1, 2)).sum()),
                ordered_both=int((copy > wait).all(1).sum()),
                common_threshold=int((copy.min(1) > wait.max(1)).sum()),
                please=int(ok[:, :, :4].all((1, 2)).sum()), kindly=int(ok[:, :, 4:].all((1, 2)).sum()),
                all_eight=int(ok.all((1, 2)).sum()))


def pair(blocks):
    """Contributions for varied, task 40 minus task 41."""
    details = {}
    for cue, sides in zip(CUES, blocks[:, 6:], strict=True):
        delta = sides[0]-sides[1]
        details[cue] = dict(task40=sides[0].tolist(), task41=sides[1].tolist(),
                            contrast=delta.tolist(), by_axis=delta.sum(1).tolist(),
                            by_distance=delta.sum(0).tolist(), total=int(delta.sum()))
    return details


def anchors(gray):
    """Independent 2×2 raster, bright outside the sensor. No off-screen anchor."""
    dark = np.pad((gray <= 71).astype(np.uint8), ((0, 1), (0, 1)))
    return dark[:-1, :-1]+2*dark[:-1, 1:]+4*dark[1:, :-1]+8*dark[1:, 1:]


def extent(mask):
    y, x = np.nonzero(mask)
    return dict(count=len(y), xyxy=[int(x.min()), int(y.min()), int(x.max()), int(y.max())] if len(y) else [])


def edge(a, b, d):
    """Recombine D96 anchors in count space. Both masks index the top of each pair."""
    i = len(DISTANCES)+DISTANCES.index(96)
    idx = slice(i*256, (i+1)*256)
    x, y = anchors(a), anchors(b)
    top, bottom = (x[:-96] != y[:-96]), (x[96:] != y[96:])
    ha, hb = fields.counts(a), fields.counts(b)
    base = fields.encode(hb)[idx]
    c = coefficient(d)[PORTS, idx]
    cases = {}
    for name, upper, lower in (("41", y, y), ("upper40", x, y), ("lower40", y, x), ("40", x, x)):
        hist = hb.copy()
        hist[idx] = np.bincount((16*upper[:-96]+lower[96:]).ravel(), minlength=256)
        if name in ("40", "41"):
            require(np.array_equal(hist[idx], (ha if name == "40" else hb)[idx]), "D96 count replay")
        q = fields.encode(hist)[idx]
        currents = {k:t.sum(1).tolist() for k, t in responses(c, d.n*q-d.sx[idx]).items()}
        cases[name] = dict(changed_bins=int((q != base).sum()), currents=currents)
    return dict(coordinates="inclusive xyxy at upper anchor for all pairs",
                pixels=extent(a != b), anchors=extent(x != y), upper=extent(top),
                lower=extent(bottom), both=extent(top & bottom), cases=cases)


def measure(root):
    models, frames, q, measured, provenance = archive(root)
    border = edge(frames[40], frames[41], models["varied"])
    results = {}
    for arm, d in models.items():
        c = coefficient(d)[PORTS, None, :]
        for name, terms in responses(c, d.n*q-d.sx).items():
            blocks = terms.reshape(2, 8, 2, len(DISTANCES), 256).sum(-1)
            totals = blocks.sum((2, 3))
            if name == "CY":
                require(totals.tolist() == [[measured[arm, h, t] for t in TASKS] for h in CUES],
                        "original cue currents")
            result = results.setdefault(name, dict(arms={}))
            result["arms"][arm] = dict(**score(totals), subsets=subsets(blocks))
            if arm == "varied":
                result["varied_pair"] = pair(blocks)
                for j, t in enumerate(("40", "41")):
                    require(border["cases"][t]["currents"][name] == blocks[:, 6+j, 1, DISTANCES.index(96)].tolist(),
                            "D96 current replay")
    for result in results.values():
        for key in ("correct", "quartets", "zeros"):
            result[key] = sum(v[key] for v in result["arms"].values())
    return dict(protocol="H173", source=journal.fingerprint(Path(__file__)), archive=provenance,
                criterion="local current >= 0 for copy, < 0 for wait, no motor replay",
                cues=CUES, tasks=TASKS, axes=["right", "down"], distances=DISTANCES,
                variants=results, varied_D96=border)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    require(not args.output.resolve().is_relative_to(args.archive.resolve()) and not args.output.exists(),
            "preserve archive and results")
    os.umask(0o077)
    result = measure(args.archive.resolve())
    with args.output.open("x") as stream:
        stream.write(journal.compact(result))
    for variant, data in result["variants"].items():
        print(variant, data["correct"], data["quartets"], data["arms"]["varied"]["subsets"])
