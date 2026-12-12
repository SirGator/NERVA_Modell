"""H134. Full-screen signed change patterns and a bounded local contact rule.

No position, name, key target, task or phase enters the sensory or neural rule.
The audit reads previous actions from the *next* actual sensory input, including
the last pending copy after each checkpoint. It never writes into an archive.
"""
import argparse
from collections import Counter
import os
from pathlib import Path

import numpy as np
from observatory import journal
from .audit import require
from .binding_exposure import key_events
from .letter_optics import sensor
from .long_audit import checked_lines
from .terminal_audit import PORTS, read

K, D = len(PORTS), 1024
HISTORY = (("H120", "shift", 8), ("H124", "fast", 8),
           ("H128", "aligned", 16), ("H131", "poisson", 8))


def patterns(last, now):
    """All nonempty 3 by 3 receptive fields. Zero beyond each screen edge."""
    if last is None:
        return []
    delta = now.astype(np.int16)-last
    require(now.shape == last.shape and now.ndim == 2, "wrong screen")
    active = []
    for base, mask in ((0, delta >= 72), (512, delta <= -72)):
        # Sparse scatter from an event into the at most nine fields that see it.
        y, x = np.nonzero(mask)
        if not len(y):
            continue
        a = np.zeros((now.shape[0]+2, now.shape[1]+2), dtype=np.uint16)
        for i in range(9):
            a[y+2-i//3, x+2-i%3] |= 1 << i
        codes = a[1:-1, 1:-1]
        active.extend(base+int(i) for i in np.unique(codes[codes != 0]))
    return active


class Contacts:
    def __init__(self):
        self.w = np.zeros((K, D), dtype=np.int16)

    def advance(self, active, copied, learn=True):
        """Read before plasticity. The independent computation uses symmetric differences."""
        x = np.zeros(D, bool)
        x[active] = True
        conducting = self.w > 0
        drive = (int(x.sum())-16*np.count_nonzero(conducting != x, axis=1)).tolist()
        if learn and copied is not None:
            v = self.w[copied]
            v[:] = np.clip(v+np.where(x, 1, -1), 0, 4)
        return drive


def observe(model, active, copied, learn=True):
    before = model.w.copy()
    drive = model.advance(active, copied, learn)
    now = model.w
    count = lambda x: int(np.count_nonzero(x))
    return dict(active=active, drive=drive, fired=[i for i,v in enumerate(drive) if v >= 8],
                contacts=count(now), up=count(now > before), down=count(now < before),
                formed=count((now > 0) & (before == 0)), removed=count((now == 0) & (before > 0)))


def tape(root):
    previous, tick, old, image = [], 48, None, None
    for name, arm, n in HISTORY:
        folder = root.parent/name/"train"
        data, meta = read(folder/"audit.json"), read(folder/"meta.json")
        require(data["replayed"] and data["manifest_sha256"] == journal.fingerprint(folder/"meta.json")
                and meta["hashes"]["actions.jsonl"] == journal.fingerprint(folder/"actions.jsonl")
                and meta["study"] == journal.fingerprint(folder.parent/"study.json"), "unchecked input")
        runs = [r for r in meta["runs"] if r["arm"] == arm]
        require(len(runs) == 2, "archive parts")
        first = runs[0]["first"]
        rows = checked_lines(folder/"journal.jsonl", meta["hashes"]["journal.jsonl"],
                             keep=lambda i: first <= i < first+16*n)
        verify = key_events(folder)
        for part, run in enumerate(runs):
            require(run["tick"] == tick and run["previous"] == previous and run["first"] == first+part*8*n
                    and (old is None or old == run["before"])
                    and journal.fingerprint(folder.parent/run["old"]) == run["before"]
                    and journal.fingerprint(folder.parent/run["save"]) == run["after"], "disconnected branch")
            for r in rows[part*8*n:(part+1)*8*n]:
                verify(r)
                require(r["executed"] == previous and r["arm"] == arm and r["net"]["start"] == tick*10000+1
                        and r["net"]["end"] == (tick+32)*10000 and
                        r["net"]["bins"][0]["copy"] == [previous == [k] for k in PORTS], "copy or clock")
                rgb = sensor(folder, r)
                now = rgb.sum(2, dtype=np.uint16)
                yield name, r, patterns(image, now), PORTS.index(previous[0]) if previous else None
                previous, tick, image = r["sent"], tick+32, now
            old = run["after"]
            require(previous == run["pending"], "lost action")
    require(tick == 20528, "truncated input")


def audit(root):
    model, blank = Contacts(), Contacts()
    rows, last, totals = [], None, Counter()
    for name, r, active, copied in tape(root):
        result = observe(model, active, copied)
        totals[name] += 1
        if name == "H131" and last and last["external"] and last["external"] != ["ret"]:
            require(not r["executed"] and r["role"] == "observe" and last["after"] == r["image"]
                    and not observe(blank, active, copied, False)["fired"], "bad demonstration")
            target, = last["external"]
            rows.append(dict(i=r["i"], target=target, **result))
        last = r
    require(len(rows) == 20 and totals == dict(H120=128, H124=128, H128=256, H131=128), "incomplete")
    # Renaming all feedback afferents commutes with the independent local updates.
    shifts = [sum(len(t["fired"]) == 1 and (t["fired"][0]+s) % K == PORTS.index(t["target"])
                  for t in rows) for s in range(K)]
    return dict(protocol="H134", counts=totals, shifts=shifts, rows=rows,
                per_key={k: [([PORTS[i] for i in r["fired"]], len(r["active"])) for r in rows
                             if r["target"] == k] for k in "lspwd"},
                source=journal.fingerprint(Path(__file__)), plan=journal.fingerprint(Path(__file__).with_name("H134.md")))


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    require(not args.output.exists() and not args.output.resolve().is_relative_to(args.archive.resolve()), "private path")
    data = audit(args.archive.resolve())
    print(data["shifts"], data["per_key"], flush=True)
    journal.store(args.output, data)
