"""H186. Predict signed currents from the eight setup frames and three frozen endpoints.

Only H186 training and calibration files enter this calculation. The interaction
is (NN - WW) at normal spacing minus (NN - WW) at wide spacing. Contributions
to twice the interaction are integers, including for one-sided sign ties.
"""
import argparse
import os
from pathlib import Path

import numpy as np
from observatory import journal
from . import spacing_study as lab, terminal_audit as k
from .audit import require
from .learning_lag import coefficient
from .order_replay import memory
from .ordered_fields import DISTANCES
from .panel_memory import advance
from .repeat_lesson import image

TASKS = tuple(base+i for base in lab.BASES for i in range(4))
CHANNELS = tuple(f"{direction}{d}" for direction in "RD" for d in DISTANCES)
G, K, N = 256*len(CHANNELS), len(k.PORTS), 288
BOUND = N*N*255  # binary excitation and a previous input in 0..255
require(16*G*BOUND < 2**63, "signed interaction bound")


def interaction(cn, cw, dn, dw):
    """d = sign(N*q_normal-SX) - sign(N*q_wide-SX) at each arm's own SX."""
    for v, limit in ((cn, BOUND), (cw, BOUND), (dn, 2), (dw, 2)):
        require(v.shape == (G,) and v.dtype == np.int64 and np.all((-limit <= v) & (v <= limit)),
                "interaction input")
    nn, ww = cn*dn, cw*dw
    change = nn-ww
    coeff = (cn-cw)*(dn+dw)
    center = (cn+cw)*(dn-dw)
    require(np.array_equal(2*change, coeff+center), "contact interaction")

    def totals(index):
        return dict(NN=int(nn[index].sum()), WW=int(ww[index].sum()), interaction=int(change[index].sum()),
                    twice_coeff=int(coeff[index].sum()), twice_center=int(center[index].sum()))

    result = totals(slice(None))
    channels = {key:totals(slice(i*256, (i+1)*256)) for i, key in enumerate(CHANNELS)}
    for key, value in result.items():
        require(sum(v[key] for v in channels.values()) == value, "channel accounting")
    return dict(result, channels=channels)


def lookup(record, arm, task):
    require(arm in lab.TRAIN and task in TASKS, "unknown H186 condition")
    return record["currents"][arm]["signed"][TASKS.index(task)]


def analyze(q, models):
    require(q.shape == (8, G) and q.dtype == np.int64 and 0 <= q.min() <= q.max() <= 255
            and set(models) == set(lab.TRAIN), "condition coverage")
    c, s, currents = {}, {}, {}
    for arm in lab.TRAIN:
        d = models[arm]
        require(d.n == N, "training length")
        # Validate checkpoint bounds without updating the counters. MM also
        # bounds each excitation by one, so sxz and sx-sxz are complementary.
        advance(d, q[0], np.zeros(K, dtype=np.int64), False)
        require(np.all(d.sz <= N) and np.all(d.sxz <= d.sx)
                and np.all(d.sx-d.sxz <= 255*(N-d.sz[:, None])), "binary history bounds")
        c[arm] = coefficient(d)
        s[arm] = np.sign(N*q-d.sx)
        currents[arm] = dict(signed=(s[arm] @ c[arm].T).tolist())

    result = dict(currents=currents, interaction=[], reverse=[])
    for i, task in enumerate(TASKS):
        for cue in "pz":
            j = k.PORTS.index(cue)
            nn, rr = (lookup(result, arm, task)[j] for arm in ("NN", "RR"))
            result["reverse"].append(dict(task=task, cue=cue, NN=nn, RR=rr, delta=nn-rr,
                                          NN_slow=nn >= 0, RR_slow=rr >= 0, switch=(nn >= 0) != (rr >= 0)))
            if i < 4:
                wide = TASKS[i+4]
                pair = interaction(c["NN"][j], c["WW"][j],
                                   s["NN"][i]-s["NN"][i+4], s["WW"][i]-s["WW"][i+4])
                for arm in ("NN", "WW"):
                    require(pair[arm] == lookup(result, arm, task)[j]-lookup(result, arm, wide)[j],
                            "interaction versus separate predictions")
                result["interaction"].append(dict(tasks=[task, wide], cue=cue, **pair))
    return result


def predict(root):
    study = k.read(root/"study.json")
    meta = k.read(root/"train/meta.json")
    prefix = k.read(root/"prefix.json")
    require(study["study"] == meta["protocol"] == prefix["protocol"] == "H186"
            and meta["role"] == "train" and meta["completed"]
            and meta["study"] == journal.fingerprint(root/"study.json")
            and meta["setup"] == study["setup"] == journal.fingerprint(root/"setup/meta.json")
            and meta["lessons"] == study["training"] == journal.fingerprint(root/"prefix.json")
            and prefix["observations"] == 240 and prefix["artifacts"] == study["artifacts"]
            and all(study["artifacts"][b] == journal.fingerprint(root/b)
                    for b in ("start.nvm", "majority", "signed")), "training receipt")
    setup, _ = lab.setup(root)
    views = {}
    for entry in setup["entries"]:
        t = entry["index"]
        if t in TASKS:
            require(t not in views and entry["image"] == study["images"][str(t)], "preview identity")
            raw = k.pixels(root/"setup", entry["image"]).translate(k.ATTENUATE)
            gray = np.frombuffer(raw, np.uint8).reshape(800, 1280, 3).sum(2, dtype=np.int16)
            views[t] = image(gray)
    require(sorted(views) == list(TASKS), "test previews")
    models = {}
    for i, (arm, run) in enumerate(zip(lab.TRAIN, meta["runs"], strict=True)):
        dest = f"train/states/{arm}-0.nvm"
        require(run["arm"] == arm and run["first"] == 48*i and run["count"] == 48 and not run["pending"]
                and run["tick"] == lab.START and run["binary"] == "majority" and run["old"] == "start.nvm"
                and run["before"] == study["artifacts"]["start.nvm"] and run["save"] == dest
                and run["after"] == journal.fingerprint(root/dest), "training endpoint")
        models[arm] = memory(root/dest)
    return dict(protocol="H186", training=journal.fingerprint(root/"train/meta.json"),
                source=journal.fingerprint(Path(__file__)), study=meta["study"], setup=meta["setup"],
                tasks=list(TASKS), **analyze(np.stack([views[t] for t in TASKS]), models))


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    root = args.archive.resolve()
    require(not args.output.exists() and not args.output.is_symlink() and
            not args.output.resolve().is_relative_to(root), "preserve archive and prediction")
    record = predict(root)
    data = journal.compact(record)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x") as stream:
        stream.write(data)
    print(journal.fingerprint(args.output))
    for arm in lab.TRAIN:
        for cue in "pz":
            values = [lookup(record, arm, t)[k.PORTS.index(cue)] for t in TASKS]
            print(arm, cue, "".join("+" if v >= 0 else "-" for v in values), values)
