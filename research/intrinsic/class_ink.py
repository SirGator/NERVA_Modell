"""H102 partner-text ablation on completed classroom branches, without a guest.

The only changed values are text pixels in confirmed partner bubbles, before
the standard brightness transform. Responses and motor echoes are replayed
from the actual episode. After the first different decision the subsequent
history is imposed and cannot describe a new autonomous conversation.
"""
import argparse
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image

from observatory import classroom, journal, partner, reply_pixels
from . import class_audit as audit, class_scale as c, exposure, hundred_audit as h
from .audit import require


PAPER = (241, 236, 248)


def erase(rgb):
    """Match the original detector by body hash. Reject ambiguous purple bands."""
    require(rgb.dtype == np.uint8 and rgb.shape == (800, 1280, 3), "expected full RGB")
    known = Counter(b.signature for b in reply_pixels.bubbles(rgb) if b.role == "reply")
    padding = rgb[194:648, [47, 48, 163, 164, 839, 840]]
    purple = np.all(padding == PAPER, axis=2).sum(axis=1) >= 5
    edges = np.flatnonzero(np.diff(np.r_[False, purple, False])) + 194
    altered, bands = rgb.copy(), []
    for lo, hi in edges.reshape(-1, 2):
        body = rgb[lo:hi, 178:836]
        changed = np.any(body != PAPER, axis=2)
        if not changed.any():
            continue
        signature = sha256(body.tobytes()).digest()
        require(known[signature] > 0 and lo > 194 and
                np.all(body >= (16, 43, 60)) and np.all(body <= PAPER),
                "uncertain reply band or unexpected non-text pixels")
        known[signature] -= 1
        altered[lo:hi, 178:836][changed] = PAPER
        bands.append([int(lo), int(hi)])
    require(not any(known.values()), "unaccounted partner text")
    return altered, bands


def ablate(folder, rows, tmp):
    # This independently verifies each original frame and its recorded
    # filtered counterpart before constructing any alternative input.
    originals = audit.sensor_images(folder, rows, tmp, True)
    variants, diagnostics = {}, {}
    for key, observed in originals.items():
        with Image.open(tmp/(key+".ppm")) as source:
            raw = np.asarray(source)
        altered, bands = erase(raw)
        full = tmp/("blank-"+key+".ppm")
        target = tmp/("control-"+key+".ppm")
        Image.fromarray(altered).save(full, format="PPM")
        exposure.filter_frame(full, target)
        with Image.open(observed) as actual, Image.open(target) as changed:
            control = np.asarray(changed)
            require(np.array_equal(altered//5, control), "filter disagreement")
            sensor = int(np.any(control != np.asarray(actual), axis=2).sum())
        pixels = int(np.any(raw != altered, axis=2).sum())
        require(0 <= sensor <= pixels and bool(bands) == bool(pixels), "mask bounds")
        variants[key] = target
        diagnostics[key] = dict(pixels=pixels, sensor_pixels=sensor, reply_bands=bands,
                                alternative_ppm_sha256=journal.fingerprint(target))
    return variants, [dict(window=i, **diagnostics[r["image"]]) for i, r in enumerate(rows, 1)]


def first_change(rows, nets, field):
    """One-based window and substep. Time is simulation time, never observer time."""
    for window, (row, net) in enumerate(zip(rows, nets, strict=True), 1):
        for sub, (x, y) in enumerate(zip(row["net"]["bins"], net["bins"], strict=True), 1):
            if x[field] != y[field]:
                at = net["start"]-1+sub*10_000
                return dict(window=window, substep=sub, tick=at//10_000, model_us=at,
                            observed=x[field], control=y[field])
    return None


def compare(rows, nets, masks):
    original = "".join((r["sent"] or ["-"])[0] for r in rows)
    masked = "".join((net["keys"] or ["-"])[0] for net in nets)
    choice = next((i for i, (x, y) in enumerate(zip(original, masked, strict=True), 1)
                   if x != y), None)
    affected = [b["window"] for b in masks if b["sensor_pixels"]]
    require(len(rows) == len(masks) == 16, "expected all 16 windows")
    for i, (row, net) in enumerate(zip(rows, nets, strict=True), 1):
        if not affected or i < affected[0]:
            require(h.exact(row["net"], net), "divergence before the first changed sensor input")
    first = {k: first_change(rows, nets, k) for k in ("visual", "signature", "core", "motor_arrivals", "motor")}
    if choice is not None:
        require(first["motor"] and first["motor"]["window"] <= choice, "choice without changed pulses")
    # 'signature' is a finite diagnostic digest, 'core' the eight regional
    # spike counts. Neither is a complete observation of all per-cell states.
    return dict(observed=original, control=masked, affected=affected, masks=masks,
                changed_pixels=sum(b["pixels"] for b in masks),
                changed_sensor_pixels=sum(b["sensor_pixels"] for b in masks),
                first=first, first_choice=choice,
                first_choice_model_us=nets[choice-1]["end"] if choice else None,
                comparable_through_window=choice or len(rows),
                first_ten=dict(observed=original[:10], control=masked[:10],
                               observed_groups=original[:10].replace("-", "").startswith("ddddadad"),
                               control_groups=masked[:10].replace("-", "").startswith("ddddadad"),
                               observed_extra=original[:10].replace("-", "")[8:],
                               control_extra=masked[:10].replace("-", "")[8:],
                               all_choices_preserved=original[:10] == masked[:10]),
                different_choices=[i for i, (x, y) in enumerate(zip(original, masked, strict=True), 1)
                                   if x != y])


def run(root, binary, trial):
    fork = c.Fork(trial, "correct")
    folder = root/fork.name
    meta = c.read(folder/"meta.json")
    require(meta.get("completed") and meta["protocol"] == "H102" and meta["attenuate"] is True,
            "only completed H102 correct classrooms")
    # The series index may still be open. Use the sealed classroom manifest
    # and its recorded parent only, never the active series or a guest.
    parent = Path(meta["parent"])
    original = c.read(parent/"meta.json")
    dims = h.sizes(binary)
    require(original["protocol"] == "H100" and original["seed"] == c.SEED and original["dims"] == dims
            and original["plan"] == list(map(list, h.plan())), "H100 definition")
    sources = {p.name: journal.fingerprint(p) for p in (Path(classroom.__file__), Path(partner.__file__))}
    expected = dict(protocol="H102", binary=journal.fingerprint(binary), parent=str(parent),
                    iso=original["iso"], sources=sources)
    audit.files_and_clock(folder, expected, fork, meta, 0, meta["budget"]["previous_peak"])
    old, echo, prior = audit.parent_state(root, expected, fork, meta)
    start_hash = journal.fingerprint(old)
    require(start_hash == c.read(parent/"audit.json")["states"][old.name], "wrong initial checkpoint")
    rows = h.lines(folder/"journal.jsonl")
    audit.controls(fork, meta, rows, h.lines(folder/"actions.jsonl"), echo, prior)
    events = h.lines(folder/"dialogue.jsonl")
    teaching = audit.teaching(folder, fork, meta, rows, events[0]["port"])
    with TemporaryDirectory() as work:
        paths, masks = ablate(folder, rows, Path(work))
        budget = h.budget(folder, fork.cells, dims, 0)
        nets = []
        prev, ever = prior["core"], prior["ever"]
        with h.process(binary, fork.cells, old, expected_tick=fork.tick) as (info, query):
            for i, r in enumerate(rows):
                net = query(paths[r["image"]], r["executed"])
                alternative = dict(r, net=net, sent=net["keys"], motor=net["motor"])
                prev, ever = h.check_net(alternative, fork.tick+4*i, prev, ever)
                nets.append(net)
    require(info["peak"] < budget["reserve"], "replay memory reserve exceeded")
    return dict(name=fork.name, cells=fork.cells, initial_sha256=start_hash,
                manifest_sha256=journal.fingerprint(folder/"meta.json"), binary=expected["binary"],
                filter_sha256=journal.fingerprint(Path(exposure.__file__)), peak_bytes=info["peak"],
                visible_replies=teaching["visible"], fallback=teaching["fallback"],
                **compare(rows, nets, masks))


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("binary", type=Path)
    parser.add_argument("--trial", type=int, choices=tuple(c.TRIALS))
    args = parser.parse_args()
    trials = c.TRIALS if args.trial is None else [args.trial]
    print(json.dumps(dict(protocol="H102-ink", source_sha256=journal.fingerprint(Path(__file__)),
                          feedback="recorded throughout", windows="one-based",
                          runs=[run(args.folder.resolve(), args.binary.resolve(), i) for i in trials]),
                     allow_nan=False))
