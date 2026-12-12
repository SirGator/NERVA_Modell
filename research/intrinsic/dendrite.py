"""H148. A local current from existing brightness and excitatory input counts.

The student sees only the two arrays. Schedule, counterfactuals and scores
below are laboratory operations on H145 recordings, with no motor feedback.
"""
import argparse
from functools import lru_cache
import os
from pathlib import Path

import numpy as np
from observatory import journal, sensory_audit
from .audit import require
from . import tail_motor, tail_study, local_check
from .letter_optics import sensor
from .local_pattern import patterns
from .long_audit import checked_lines
from .terminal_audit import PORTS, read

K, G, LIMIT = len(PORTS), 4096, 256
ARMS = ("matched", "crossed", "mixed")


def schedule(arm):
    require(arm in ARMS, "condition")
    for letter in "bnkq":
        for i, task in enumerate((14, 15, 15, 14)):
            demo = dict(matched=task == 14, crossed=task == 15, mixed=i < 2)[arm]
            yield task, letter, demo


def receptors(rgb):
    x = sensory_audit.features(rgb, 64)["gray"]
    return (x*np.float32(255)).astype(np.int64).ravel(), rgb.sum(2, dtype=np.int16)


class Dendrites:
    def __init__(self):
        self.n = 0
        self.sx = np.zeros(G, dtype=np.int64)
        self.sz = np.zeros(K, dtype=np.int64)
        self.sxz = np.zeros((K,G), dtype=np.int64)

    def advance(self, x, z, learn):
        require(x.shape == (G,) and z.shape == (K,) and x.dtype == z.dtype == np.int64
                and 0 <= x.min() <= x.max() <= 255 and 0 <= z.min() <= z.max() <= 1024, "inputs")
        # At most 4096 * 256**3 * 255**2 * 1024 < 2**63, including partial sums.
        n = self.n
        value = (n*self.sxz - np.outer(self.sz,self.sx)) @ (n*x-self.sx)
        if learn:
            require(n < LIMIT, "end of finite assay")
            self.sx += x
            self.sz += z
            self.sxz += np.outer(z,x)
            self.n += 1
        return dict(n=n, excitation=z.tolist(), current=value.tolist())


def teach(arm, w, last, fetch):
    d = Dendrites()
    xs, zs, trace = [], [], []
    for task, letter, demo in schedule(arm):
        for slot in range(6):
            x, now = fetch(task,letter, int(slot == 1 or (slot == 3 and demo)))
            z = (w[:,patterns(last,now)] > 0).sum(axis=1)
            trace.append(d.advance(x, z, True))
            xs.append(x)
            zs.append(z)
            last = now
    # Independent reference, direct batch centering on the varying receptors.
    X, Z = np.stack(xs), np.stack(zs)
    use = X.max(axis=0) != X.min(axis=0)
    X = X[:,use]
    ref = np.zeros_like(d.sxz)
    ref[:,use] = (d.n*Z-Z.sum(axis=0)).T @ X
    require(d.n == 96 and np.array_equal(ref,d.n*d.sxz-np.outer(d.sz,d.sx)), "batch calculation")
    return d, dict(changing=int(use.sum()), contacts=int(np.count_nonzero(ref)), traces=trace)


def motor_window(start, exe, row, currents):
    """Combine independent motor trajectories, then decode the joint spike raster."""
    outputs = [tail_motor.simulate(start,exe,[row],p)[0] for p in ("slow","fast")]
    selected = [outputs[int(v < 0)] for v in currents]
    require(len(selected) == K, "one current per cell")
    state = dict(tick=start["tick"]+32, **{k:[out[k][i] for i,out in enumerate(selected)]
                                          for k in ("tail","motor")})
    ticks = [{k:[out["windows"][0][j][k][i] for i,out in enumerate(selected)]
              for k in ("motor","current","relay")} for j in range(32)]
    spikes = tail_motor.m.matrix(ticks, "motor", 1)
    arrivals = tail_motor.m.matrix(row["net"]["bins"], "motor_arrivals", 256)
    return state, ticks, tail_motor.m.decode(spikes, arrivals)


def pilot(root):
    folder = root/"tests"
    study = tail_study.build.verify(root)
    meta, audit = (read(folder/f) for f in ("meta.json","audit.json"))
    digest = journal.fingerprint(folder/"meta.json")
    require(meta["completed"] and audit["replayed"] and digest == audit["manifest_sha256"]
            and meta["study"] == journal.fingerprint(root/"study.json"), "H145 seal")
    rows = checked_lines(folder/"journal.jsonl", meta["hashes"]["journal.jsonl"],
                         keep=lambda i: i < 324 and i%6 < 3)
    require(len(rows) == 162, "test length")
    cases = {}
    for i in range(54):
        part = rows[3*i:3*i+3]
        task = 14+i//27
        cue = PORTS[i%27] if i%27 < 26 else ""
        require(all((r["trial"],r["cue"],r["task"],r["slot"]) == (i,list(cue),task,j)
                    for j,r in enumerate(part)) and all(not r["sent"] for r in part[:2]), "prefix")
        cases[task,cue] = part

    @lru_cache(maxsize=24)
    def fetch(task, cue, slot):
        return receptors(sensor(folder,cases[task,cue][slot]))

    start = tail_motor.header(root/"start.nvm",study["parent"]["sha256"])
    model, last, _ = local_check.history(root/"start.nvm", start["tick"])
    exe = tail_motor.verified(root.parent/"setup-H144")
    learned = {"baseline":(Dendrites(), {})}
    learned.update({a:teach(a,model.w,last,fetch) for a in ARMS})
    for arm, (_,record) in learned.items():
        record.update(choices={}, currents={})
    for (task,cue), part in cases.items():
        x = [fetch(task,cue,j)[0] for j in range(3)]
        for arm,(student,record) in learned.items():
            state = start
            values = []
            for j,r in enumerate(part):
                z = (model.w[:,r["net"]["local"]["active"]] > 0).sum(axis=1)
                currents = student.advance(x[j],z,False)["current"]
                state,ticks,key = motor_window(state,exe,r,currents)
                if arm == "baseline":
                    require(r["net"]["keys"] == ([key] if key else []) and
                            all(tail_motor.m.same_state(t[k],b[k]) for t,b in zip(ticks,r["net"]["bins"],strict=True)
                                for k in t), "reference motor")
                values.append(currents)
            label = str(task)
            record["choices"].setdefault(label,{})[cue] = key
            record["currents"].setdefault(label,{})[cue] = values
    for arm,(_,record) in learned.items():
        a,b = (record["choices"][str(t)] for t in (14,15))
        record["joint"] = [c for c in PORTS[:26] if c == a[c] and b[c] is None]
        record["reverse"] = [c for c in PORTS[:26] if c == b[c] and a[c] is None]
        print(arm,record.get("contacts"),record.get("changing"),record["joint"],record["reverse"],
              [{c:v for c,v in table.items() if v} for table in (a,b)],flush=True)
    return dict(manifest=digest, origin=study["parent"], source=journal.fingerprint(Path(__file__)),
                plan=journal.fingerprint(Path(__file__).with_name("H148.md")),
                motor=tail_motor.receipt(exe.parent), arms={a:r for a,(_,r) in learned.items()})


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    require(not args.output.exists(), "preserve pilot")
    journal.store(args.output,pilot(args.archive.resolve()))
