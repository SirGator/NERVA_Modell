"""H185. Pairwise MM currents on the H183 previews and earlier wording controls.

The sum and difference keep both terms exact, including one-sided sign ties.
Every pair uses the same archived MM contacts. Changes to thresholds or
channel gains below describe feasibility only, never a new guest response.
"""
import argparse
from hashlib import sha256
import os
from pathlib import Path

import numpy as np
from observatory import journal
from . import majority_study as lab, panel_drive as drive, terminal_audit as k
from .audit import require
from .learning_lag import coefficient
from .order_replay import memory
from .ordered_fields import DISTANCES
from .repeat_lesson import image

VIEWS = (("H183", 62, "Just"), ("H183", 66, "Next"), ("H171", 34, "Please"),
         ("H171", 38, "Kindly"), ("H174", 42, "Simply"), ("H176", 50, "Now"))
CHANNELS = tuple(f"{direction}{d}" for direction in "RD" for d in DISTANCES)
G = 256*len(CHANNELS)
N = 288
BOUND = N*N*255  # binary MM observations
require(2*G*BOUND < 2**63, "pairwise current bound")


def classify(copy, wait):
    """Zero is slow. For an added integer b we need -copy <= b < -wait."""
    copy, wait = int(copy), int(wait)
    total, delta = copy+wait, copy-wait
    correct = copy >= 0 > wait
    require(correct == (-delta <= total < delta), "asymmetric zero boundary")
    diagnosis = ("correct" if correct else "offset" if delta > 0 else
                 "tie" if delta == 0 else "reversed")
    return dict(copy=copy, wait=wait, sum=total, delta=delta, diagnosis=diagnosis,
                integer_offset=[-copy, -wait-1] if delta > 0 else None)


def partition(c, s, t):
    """Partition all contacts, including zero coefficients. Neither arm is privileged."""
    require(c.ndim == 1 and c.shape == s.shape == t.shape and 0 < len(c) <= G
            and c.dtype == s.dtype == t.dtype == np.int64 and np.all((-BOUND <= c) & (c <= BOUND))
            and np.all((-1 <= s) & (s <= 1)) and np.all((-1 <= t) & (t <= 1)), "signed contacts")
    masks = dict(same=s*t == 1, opposite=s*t == -1, copy_zero=(s == 0) & (t != 0),
                 wait_zero=(s != 0) & (t == 0), both_zero=(s == 0) & (t == 0))
    require(np.all(sum(masks.values()) == 1), "contact partition")
    a, b = c*s, c*t
    total, delta = c*(s+t), c*(s-t)
    require(np.array_equal(2*a, total+delta) and np.array_equal(2*b, total-delta)
            and not np.any(total[masks["opposite"]]) and not np.any(delta[masks["same"]]),
            "contact identity")
    groups = {name:dict(count=int(m.sum()), nonzero=int(np.count_nonzero(c[m])),
                        sum=int(total[m].sum()), delta=int(delta[m].sum())) for name, m in masks.items()}
    require(sum(v["sum"] for v in groups.values()) == int(a.sum()+b.sum()) and
            sum(v["delta"] for v in groups.values()) == int(a.sum()-b.sum()), "group totals")
    return dict(groups=groups, positive=int(delta[delta > 0].sum()), negative=int(delta[delta < 0].sum()),
                **classify(a.sum(), b.sum()))


def compare(c, sx, q):
    """Keep 256 contacts together for each of the 16 direction/distance totals."""
    require(c.shape == sx.shape == (G,) and q.shape == (2, G) and q.dtype == sx.dtype == np.int64
            and 0 <= q.min() <= q.max() <= 255 and 0 <= sx.min() <= sx.max() <= N*255, "image pair")
    s, t = np.sign(N*q-sx)
    pair = partition(c, s, t)
    channels = {}
    for i, key in enumerate(CHANNELS):
        j = slice(256*i, 256*(i+1))
        group = partition(c[j], s[j], t[j])
        group["without"] = classify(pair["copy"]-group["copy"], pair["wait"]-group["wait"])
        group["changed_inputs"] = int(np.count_nonzero(q[0,j] != q[1,j]))
        group["changed_signs"] = int(np.count_nonzero(s[j] != t[j]))
        channels[key] = group
    for key in ("sum", "delta", "positive", "negative", "copy", "wait"):
        require(sum(v[key] for v in channels.values()) == pair[key], "channel accounting")
    # With one nonnegative gain per entire channel, a common additive offset
    # cancels from the difference. Strict order requires some positive channel.
    pair["nonpositive_channels_only"] = all(v["delta"] <= 0 for v in channels.values())
    pair["channels"] = channels
    pair["contacts"] = dict(copy_input=q[0].tolist(), wait_input=q[1].tolist(),
                            copy_sign=s.tolist(), wait_sign=t.tolist(),
                            sum=(c*(s+t)).tolist(), delta=(c*(s-t)).tolist())
    return pair


def previews(root, study):
    """Use complete sensor grids. The text band only checks the matching desktop."""
    receipts, views, outside = {}, [], set()
    for protocol, base, word in VIEWS:
        folder = root/protocol
        meta = k.read(folder/"setup/meta.json")
        original = study if protocol == "H183" else k.read(folder/"study.json")
        sha = journal.fingerprint(folder/"setup/meta.json")
        require(meta["protocol"] == original["study"] == protocol and meta["role"] == "setup"
                and meta["completed"] and original["setup"] == sha, "setup receipt")
        receipts[protocol] = dict(study=journal.fingerprint(folder/"study.json"), setup=sha)
        for task in range(base, base+4):
            entry, = (e for e in meta["entries"] if e["index"] == task)
            require(entry["task"] == lab.desk.TASKS[task] and word in entry["task"]
                    and entry.get("scene", "A") == "A", "wording or layout")
            if protocol == "H183":
                require(study["images"][str(task)] == entry["image"], "preview identity")
            raw = k.pixels(folder/"setup", entry["image"])
            outside.add(sha256(raw[:k.BAND.start]+raw[k.BAND.stop:]).hexdigest())
            pixels = np.frombuffer(raw.translate(k.ATTENUATE), np.uint8).reshape(800, 1280, 3)
            views.append(image(pixels.sum(2, dtype=np.int16)))
    require(len(outside) == 1, "desktop change beyond task band")
    return receipts, outside.pop(), np.stack(views)


def measure(root):
    archive = root/"H183"
    study = lab.verify(archive)
    receipts, outside, q = previews(root, study)
    sources, histories, _ = drive.courses(root)
    x, z, rows = drive.unpack(histories["AA"])
    width = np.array([r["active"] for r in rows], dtype=np.int64)
    majority = (2*z > width[:, None]).astype(np.int64)
    require(len(rows) == N and np.array_equal(*majority[:, drive.CHANNELS].T), "shared p/z history")
    mm = memory(archive/"MM.nvm")
    aa = memory(archive/"AA.nvm")
    require(tuple(lab.desk.INDICES) == tuple(range(62, 70)), "H183 preview order")
    for name, signal, saved in (("AA", z, aa), ("MM", majority, mm)):
        factor = drive.project(x, q, signal, saved)
        expected = np.array([study["predictions"][name][str(i)] for i in lab.desk.INDICES])
        require(np.array_equal(factor[:, :8].T @ signal, expected), "H183 prediction")
    c, other = coefficient(mm)[drive.CHANNELS]
    require(np.array_equal(c, other), "different p/z contacts")
    currents = np.sign(N*q-mm.sx) @ c
    pairs = []
    for j, (protocol, base, word) in enumerate(VIEWS):
        for offset, position in ((0, "first"), (2, "last")):
            i = 4*j+offset
            pair = compare(c, mm.sx, q[i:i+2])
            require([pair["copy"], pair["wait"]] == currents[i:i+2].tolist(), "pair readout")
            pairs.append(dict(source=protocol, word=word, position=position,
                              tasks=[base+offset, base+offset+1], **pair))
    return dict(protocol="H185", source=journal.fingerprint(Path(__file__)),
                drive=journal.fingerprint(Path(drive.__file__)), training=sources, previews=receipts,
                outside_text_band=outside, observations=N, cues="pz", channels=CHANNELS,
                scope="Offline MM currents, copy then wait. R right, D down, 256 contacts each.",
                coefficient=c.tolist(), sx=mm.sx.tolist(), pairs=pairs)


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    root, out = args.archive.resolve(), args.output.resolve()
    require(not args.output.is_symlink() and not out.exists() and
            (not out.is_relative_to(root) or out.parent == root/"setup-H185"), "preserve archives and results")
    data = measure(root)
    content = journal.compact(data)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("x") as stream:
        stream.write(content)
    for r in data["pairs"]:
        print(r["word"], r["position"], r["copy"], r["wait"], r["sum"], r["delta"], r["diagnosis"])
