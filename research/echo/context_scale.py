"""E6. Compare nested processing populations on the same recorded inputs."""
import argparse
from collections import Counter
import json
from pathlib import Path
import random
import tempfile
import time

from observatory import journal
from .audit import require, verify_actions as audit_parent
from .run import BINARY, KEYS, circuit

WIDTHS = (0, 256, 1024, 4096, 16384)
WIRING = (91, 92, 93)
PHASES = ("shift", "zoom")
PRACTICE = 320
WINDOW = 50_000


def schedule(seed):
    rng = random.Random(seed)
    letters = rng.sample(KEYS, len(KEYS))
    fragments, targets = [], []
    for i in range(0, 24, 6):
        a, b, x, c, d, e = letters[i:i+6]
        fragments.extend([a+x+c, b+x+d, c+e, d+e])
        targets.extend([a+x+c+e, b+x+d+e])
    for epoch in range(8):
        for j, text in enumerate(rng.sample(fragments, len(fragments))):
            for slot, letter in enumerate(text):
                end = slot+1 == len(text)
                yield "practice", epoch*16+j, slot, letter, WINDOW-600*slot if end else 600, end
    for phase in PHASES:
        for j, text in enumerate(rng.sample(targets, len(targets))):
            for slot, span in enumerate([WINDOW, 600, 600, 600, 600, WINDOW-2400]):
                yield phase, j, slot, text[slot] if slot < len(text) else None, span, slot == 5


def calibration(parent):
    meta = json.loads((parent/"meta.json").read_text())
    require(meta.get("completed") and meta["seed"] in (7201,7207) and meta["depression"] == 0.0004,
            "need original E2a calibration")
    for name in ("journal.jsonl", "clock.jsonl", "guest.mp4", "actions.jsonl"):
        require(journal.fingerprint(parent/name) == meta["hashes"][name], name)
    rows = list(journal.entries(parent))
    audit_parent(parent, rows, meta)
    return rows[:208]


def screens(folder, rows, dest):
    images = {}
    dest.mkdir()
    for r in rows:
        for field in ("before","after","answer","base"):
            if field in r and r[field] not in images:
                path = dest / f"{len(images)}.ppm"
                journal.restore_frame(folder, r[field], path)
                images[r[field]] = path
    return images


def initialize(binary, initial, width, wiring, tau, rows, images):
    require(not initial.exists(), "initial state already present")
    with circuit(binary, depression=0.0004, save=initial, save_at=208,
                 width=(width,wiring,tau)) as (query, pid):
        for r in rows:
            net = query(images[r["before"]], images[r["after"]], r["port"])
            normalized = dict(net, neurons=net["neurons"]-width, synapses=net["synapses"]-3*width)
            require(normalized == r["net"], f"E2a changed at {r['i']}")
    return journal.fingerprint(initial)


def prepare(parent, initial, binary):
    with tempfile.TemporaryDirectory() as work:
        rows = calibration(parent)
        images = screens(parent, rows, Path(work)/"calibration")
        digest = initialize(binary, initial, 16384, 91, 300, rows, images)
    return dict(context=True, hidden=16384, wiring=91, motor_tau=300, initial=digest, restart_at=PRACTICE)
