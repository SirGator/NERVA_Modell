"""H177. Compare H176 training orders on recorded pairs and the twelve setup previews.

All differences are BA minus AB. The intermediate courses change lists of
observations offline. No motor response or later image is inferred from them.
"""
import argparse
from functools import lru_cache
import os
from pathlib import Path
from typing import NamedTuple

import numpy as np
from observatory import journal
from . import panel_desk as desk, panel_memory, terminal_audit as k
from .audit import require
from .learning_lag import coefficient
from .letter_optics import sensor
from .local_check import history
from .local_pattern import patterns
from .long_audit import checked_lines
from .order_replay import memory
from .repeat_lesson import image, same

ARMS = ("AA", "AB", "BB", "BA")
TRAIN = ("A", "B", *ARMS)
TASKS = tuple(range(50, 62))
CUES = "pz"


class Block(NamedTuple):
    x: np.ndarray  # previous image, starting at the saved incoming image
    z: np.ndarray  # excitation at the current image
    end: np.ndarray  # final image, first available to the following block


class Counts(NamedTuple):
    n: int
    sx: np.ndarray
    sz: np.ndarray
    sxz: np.ndarray


def count(d, block):
    """Batch update independent of the window-wise replay."""
    x, z = block.x, block.z
    require(len(x) == len(z) > 0, "unequal observations")
    return Counts(d.n+len(x), d.sx+x.sum(0), d.sz+z.sum(0), d.sxz+z.T@x)


def change(d, e):
    """Exact change even if both marginals vary, including their cross term."""
    require(d.n == e.n, "unequal courses")
    dx, dz = e.sx-d.sx, e.sz-d.sz
    dc = (d.n*(e.sxz-d.sxz) - np.outer(d.sz, dx)
          - np.outer(dz, d.sx) - np.outer(dz, dx))
    require(np.array_equal(dc, coefficient(e)-coefficient(d)), "covariance correction")
    return dc, -dx


def contrast(values):
    return values["AB"]+values["BA"]-values["AA"]-values["BB"]


def stages(prior, blocks):
    """Replace the incoming x, then the entry z, then the remaining recorded pairs."""
    a, b = blocks["A"], blocks["B"]
    v = a.x[0]
    require(np.array_equal(v, b.x[0]), "different initial image")
    first = {s:count(prior, blocks[s]) for s in "AB"}
    require(first["A"].n == first["B"].n, "unequal initial blocks")
    require(same(count(first["A"], b), count(first["B"], a)), "umordnung")
    lag, entry, full = {}, {}, {}
    for arm in ARMS:
        i, j = arm
        ref, run = blocks[j], blocks[arm]
        require(run.x.shape == ref.x.shape and run.z.shape == ref.z.shape and
                np.array_equal(run.x[0], blocks[i].end), "missing input across block boundary")
        x = np.concatenate((run.x[:1], ref.x[1:]))
        z = np.concatenate((run.z[:1], ref.z[1:]))
        lag[arm] = count(first[i], Block(x, ref.z, ref.end))
        entry[arm] = count(first[i], Block(x, z, ref.end))
        full[arm] = count(first[i], run)

    # CheckPanelCourse.tausch and kontrast_C/Y concern only the first stage.
    ab = lag["AB"]
    dc, dy = change(ab, lag["BA"])
    expected = (np.outer(ab.n*a.z[0]-ab.sz, b.end-v)
                + np.outer(ab.n*b.z[0]-ab.sz, v-a.end))
    require(np.array_equal(dc, expected) and np.array_equal(dy, a.end-b.end), "tausch")
    dx, dz = first["A"].sx-first["B"].sx, first["A"].sz-first["B"].sz
    expected = 2*np.outer(dz, dx)+np.outer(dz-ab.n*(a.z[0]-b.z[0]), a.end-b.end)
    require(np.array_equal(contrast({s:coefficient(d) for s,d in lag.items()}), expected)
            and not contrast({s:d.sx for s,d in lag.items()}).any(), "course contrast")
    return dict(lag=lag, entry=entry, full=full)


def magnitude(x):
    return dict(changed=int(np.count_nonzero(x)), l1=int(np.abs(x).sum()))


def compare(courses, queries, ports):
    """Separate the two boundaries from the interior on identical queries in all arms."""
    statistics, values = {}, {}
    last_c = last_y = last_i = 0
    for name, models in courses.items():
        c = {a:coefficient(d) for a,d in models.items()}
        y = {a:d.n*queries-d.sx for a,d in models.items()}
        s = {a:np.sign(v) for a,v in y.items()}
        currents = {a:s[a]@c[a].T for a in ARMS}
        dc, dy = change(models["AB"], models["BA"])
        require(np.all(y["BA"]-y["AB"] == dy), "center correction")
        delta = currents["BA"]-currents["AB"]
        # Apply the change in C first, then the change in sign(Y). Their sum is exact.
        covariance = s["AB"]@dc.T
        center = (s["BA"]-s["AB"])@c["BA"].T
        require(np.array_equal(delta, covariance+center), "signed current correction")
        statistics[name] = dict(C=magnitude(dc), Y=magnitude(dy), step_C=magnitude(dc-last_c),
                                step_Y=magnitude(dy-last_y), contrast_C=magnitude(contrast(c)),
                                contrast_Y=magnitude(contrast(y)[0]))
        values[name] = dict(currents={a:v[:, ports] for a,v in currents.items()},
                            delta=delta[:, ports], step=(delta-last_i)[:, ports],
                            covariance=covariance[:, ports], center=center[:, ports],
                            contrast=contrast(currents)[:, ports])
        last_c, last_y, last_i = dc, dy, delta
    return statistics, values


def archive(root):
    folder = root/"train"
    study, meta = k.read(root/"study.json"), k.read(folder/"meta.json")
    require(study["study"] == meta["protocol"] == "H176" and meta["role"] == "train"
            and meta["completed"] and meta["study"] == journal.fingerprint(root/"study.json")
            and meta["lessons"] == study["training"]
            and meta["setup"] == study["setup"] == journal.fingerprint(root/"setup/meta.json"), "H176 identities")
    rows = checked_lines(folder/"journal.jsonl", meta["hashes"]["journal.jsonl"])
    require(len(rows) == 6*48, "training coverage")
    states = {"":("start.nvm", study["artifacts"]["start.nvm"])}
    require(journal.fingerprint(root/"start.nvm") == states[""][1], "prior digest")
    prior = memory(root/"start.nvm")
    require(prior.n == 192, "initial history")

    @lru_cache(maxsize=48)
    def frame(raw, key):
        gray = sensor(folder, dict(image=raw, sensor=key)).sum(2, dtype=np.int16)
        return gray, image(gray)

    blocks, saved, repeats, scenes = {}, {}, {}, {}
    for i, (arm, run) in enumerate(zip(TRAIN, meta["runs"], strict=True)):
        old, before = states[arm[:-1]]
        dest = root/run["save"]
        require((run["arm"],run["first"],run["count"],run["old"],run["before"],run["binary"]) ==
                (arm,48*i,48,old,before,"balanced") and run["save"] == f"train/states/{arm}-0.nvm"
                and run["tick"] == study["parent"]["tick"]+(len(arm)-1)*48*32
                and journal.fingerprint(dest) == run["after"], "block origin or endpoint")
        states[arm] = run["save"], run["after"]
        d = memory(root/old)
        model, last, _ = history(root/old, run["tick"])
        x = image(last)
        xs, zs, inputs, plan = [], [], [], []
        for j, r in enumerate(rows[48*i:48*i+48]):
            slot, cue = j%6, "bn"[j//24]
            task = r["task"]
            if slot == 0:
                plan.append((task, cue))
            demo = ([cue], ["backspace"])[slot%2] if slot < 2 or (slot < 4 and task%2 == 0) else []
            require(r["arm"] == arm and r["slot"] == slot and r["cue"] == [cue]
                    and r["trial"] == 8*i+j//6 and r["role"] == "observe"
                    and plan[-1] == (task, cue) and desk.layout(task) == arm[-1] and task < 50
                    and r["external"] == demo and not r["sent"] and not r["executed"], "instruction history")
            now, q = frame(r["image"], r["sensor"])
            active = patterns(last, now)
            z = (model.w[:,active] > 0).sum(axis=1, dtype=np.int64)
            require(active == r["net"]["local"]["active"] and
                    panel_memory.advance(d, x, z, True) == r["net"]["dendritic"], "local observation")
            xs.append(x)
            zs.append(z)
            inputs.append(r["sensor"])
            last, x = now, q
        base = 38 if arm[-1] == "A" else 46
        require(sorted(plan) == [(t,h) for t in range(base,base+4) for h in "bn"]
                and [[t,[h],t%2 == 0] for t,h in plan] == study["lessons"][arm], "lesson coverage")
        saved[arm] = memory(dest)
        final, raster, _ = history(dest, run["tick"]+48*32)
        require(same(d, saved[arm]) and np.array_equal(raster, last)
                and np.array_equal(final.w, model.w), "checkpoint mismatch")
        blocks[arm] = Block(np.stack(xs), np.stack(zs), x)
        scenes[arm] = plan, inputs
        if arm in ARMS:
            ref = blocks[arm[-1]]
            baseline, sensors = scenes[arm[-1]]
            require(plan == baseline, "changed lesson order")
            repeats[arm] = dict(sensor_changes=[j for j in range(48) if inputs[j] != sensors[j]],
                                entry_x=magnitude(xs[0]-ref.x[0]), entry_z=magnitude(zs[0]-ref.z[0]),
                                inner_x=magnitude(blocks[arm].x[1:]-ref.x[1:]),
                                inner_z=magnitude(blocks[arm].z[1:]-ref.z[1:]))
    frame.cache_clear()
    return prior, blocks, saved, repeats


def previews(root):
    setup = k.read(root/"setup/meta.json")
    require(setup["protocol"] == "H176" and setup["completed"], "setup recording")
    views = {}
    for entry in setup["entries"]:
        t = entry["index"]
        require(t in desk.INDICES and entry["task"] == desk.TASKS[t] and entry["scene"] == desk.layout(t),
                "setup task")
        if t in TASKS:
            raw = k.pixels(root/"setup",entry["image"]).translate(k.ATTENUATE)
            gray = np.frombuffer(raw,np.uint8).reshape(800,1280,3).sum(2,dtype=np.int16)
            views[t] = image(gray)
    require(sorted(e["index"] for e in setup["entries"]) == sorted(desk.INDICES), "setup coverage")
    return np.stack([views[t] for t in TASKS])


def measure(root):
    prior, blocks, saved, repeats = archive(root)
    courses = stages(prior, blocks)
    for arm, d in courses["full"].items():
        require(d.n == 288 and same(d, saved[arm]), "batch reconstruction")
    statistics, values = compare(courses, previews(root), [k.PORTS.index(h) for h in CUES])
    results = []
    for i, t in enumerate(TASKS):
        for j, cue in enumerate(CUES):
            item = dict(task=t, scene=desk.layout(t), cue=cue)
            for name, table in values.items():
                currents = {a:int(v[i,j]) for a,v in table["currents"].items()}
                item[name] = dict(currents=currents, switch=(currents["BA"] >= 0) != (currents["AB"] >= 0),
                                  **{key:int(v[i,j]) for key,v in table.items() if key != "currents"})
            results.append(item)
    return dict(protocol="H177", source=journal.fingerprint(Path(__file__)),
                study=journal.fingerprint(root/"study.json"),
                training=journal.fingerprint(root/"train/meta.json"), setup=journal.fingerprint(root/"setup/meta.json"),
                order="BA minus AB", observations=288, repeats=repeats, statistics=statistics, results=results)


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    require(not args.output.resolve().is_relative_to(args.archive.resolve()) and not args.output.exists(),
            "preserve archive and results")
    report = measure(args.archive.resolve())
    with args.output.open("x") as stream:
        stream.write(journal.compact(report))
    print(report["repeats"])
    for stage, stats in report["statistics"].items():
        print(stage, stats, "sign changes", sum(r[stage]["switch"] for r in report["results"]))
