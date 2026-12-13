"""H182. Reconstruct the H176 context histories and vary only the excitation statistic.

All variants use the original 288 previous images and twelve H176 setup previews.
They are offline contact calculations. No later network state or key is predicted.
"""
import argparse
from functools import lru_cache
import os
from pathlib import Path

import numpy as np
from observatory import journal
from . import order_study, panel_memory, panel_study, variety_study
from .audit import require
from .learning_lag import coefficient
from .letter_optics import sensor
from .local_check import history
from .local_pattern import patterns
from .long_audit import checked_lines
from .order_replay import memory
from .panel_boundary import ARMS, TRAIN, CUES, TASKS, Counts, previews
from .repeat_lesson import image, same
from .terminal_audit import PORTS, read

CHANNELS = [PORTS.index(h) for h in CUES]
KINDS = ("transition", "onset", "erase", "empty")
LETTERS = "bnkq"


def kind(slot, previous, letter, active):
    """Labels for attribution only. A task boundary can also be visually empty."""
    if not slot:
        require(not previous, "unfinished demonstration")
        return "transition" if active else "empty"
    require(previous in ([], [letter], ["backspace"]) and bool(previous) == bool(active),
            "unexpected visible change within a lesson")
    if not active:
        return "empty"
    return "onset" if previous == [letter] else "erase"


def endpoint(x, z, saved):
    require(len(x) == len(z) and same(Counts(len(x), x.sum(0), z.sum(0), z.T @ x), saved),
            "different cumulative context counters")


def archive(root, protocol, study_module, selected):
    folder = root/protocol
    train = folder/"train"
    study, meta, audit = (read(p) for p in (folder/"study.json", train/"meta.json", train/"audit.json"))
    hashes = dict(study=journal.fingerprint(folder/"study.json"), train=journal.fingerprint(train/"meta.json"),
                  audit=journal.fingerprint(train/"audit.json"), start=journal.fingerprint(folder/"start.nvm"))
    require(protocol == study["study"] == meta["protocol"] == audit["protocol"]
            and meta["role"] == audit["role"] == "train" and meta["completed"] and audit["replayed"]
            and hashes["study"] == meta["study"] and hashes["train"] == audit["manifest_sha256"]
            and hashes["start"] == study["artifacts"]["start.nvm"], "archive identity")
    if protocol != "H156":
        hashes["setup"] = journal.fingerprint(folder/"setup/meta.json")
        require(hashes["setup"] == study["setup"] == meta["setup"]
                and meta["lessons"] == study["training"], "training origin")
    records = checked_lines(train/"journal.jsonl", meta["hashes"]["journal.jsonl"])

    @lru_cache(maxsize=32)
    def frame(raw, key):
        gray = sensor(train, dict(image=raw, sensor=key)).sum(2, dtype=np.int16)
        return gray, image(gray)

    blocks, saved = {}, {}
    hashes["endpoints"] = {}
    for arm in selected:
        run, = (r for r in meta["runs"] if r["arm"] == arm)
        start, length, tick = run["first"], run["count"], run["tick"]
        old = f"train/states/{arm[0]}-0.nvm" if arm in ARMS else "start.nvm"
        origin = hashes["endpoints"][arm[0]] if arm in ARMS else hashes["start"]
        dest = f"train/states/{arm}-0.nvm"
        plan = list(study_module.lessons(arm))
        require(length == len(plan)*6 == (48 if protocol == "H176" else 96)
                and run["old"] == old and origin == run["before"] and run["binary"] == "balanced"
                and run["save"] == dest and run["after"] == journal.fingerprint(folder/dest), "course chain")
        hashes["endpoints"][arm] = run["after"]
        model, last, _ = history(folder/old, tick)
        d = memory(folder/old)
        require(tick == 24624+32*d.n, "clock at entry")
        contacts = model.w > 0
        x, previous = image(last), []
        block = []
        for i, r in enumerate(records[start:start+length]):
            slot = i % 6
            task, cue, again = plan[i//6]
            require(r["arm"] == arm and r["task"] == task and r["slot"] == slot and r["cue"] == cue
                    and r["role"] == "observe" and not r["sent"]
                    and r["external"] == order_study.teacher(cue, again, slot)
                    and r["executed"] == (["k"] if protocol == "H156" and not i else []), "lesson")
            now, current = frame(r["image"], r["sensor"])
            active = patterns(last, now)
            a = len(active)
            pixels = int(np.count_nonzero(np.abs(now-last) >= 72))
            z = contacts[:, active].sum(1, dtype=np.int64)
            drive = 32*z-16*contacts.sum(1)-15*a
            for key in r["executed"]:  # H156 starts with a pending efference copy.
                drive[PORTS.index(key)] -= 128
            fired = np.flatnonzero(drive >= 8).tolist()
            local = r["net"]["local"]
            require(bool(a) == bool(pixels) and active == local["active"] and drive.tolist() == local["drive"]
                    and fired == local["fired"], "local pattern response")
            # H156 originally used the current image. Its H165 continuation used the previous one.
            actual = current if protocol == "H156" else x
            require(panel_memory.advance(d, actual, z, True) == r["net"]["dendritic"], "original observation")
            row = dict(source=protocol, arm=arm, index=r["i"], slot=slot, letter=cue[0],
                       kind=kind(slot, previous, cue[0], a), pixels=pixels, active=a, fired=fired)
            block.append((x, z, row))
            last, x, previous = now, current, r["external"]
        final, raster, _ = history(folder/dest, tick+length*32)
        saved[arm] = memory(folder/dest)
        require(len(block) == length and np.array_equal(last, raster) and np.array_equal(model.w, final.w)
                and same(d, saved[arm]), "recorded endpoint")
        blocks[arm] = block
    return study, hashes, blocks, saved


def unpack(block):
    x, z, rows = zip(*block)
    return np.stack(x), np.stack(z), rows


def courses(root):
    _, first, a, _ = archive(root, "H156", order_study, ("matched",))
    mid, second, b, _ = archive(root, "H171", variety_study, ("varied",))
    last, third, c, saved = archive(root, "H176", panel_study, TRAIN)
    path = root/"setup-H165/core/summary.json"
    lag = read(path)
    require(lag["protocol"] == "H165" and lag["training"] == first["train"] == mid["training"]
            and mid["history"] == journal.fingerprint(path) and lag["endpoints"]["matched"] == second["start"]
            and second["endpoints"]["varied"] == third["start"] and last["training"] == second["train"]
            and last["history"] == second["audit"], "cross-study history")
    early = a["matched"]
    common = early+b["varied"]
    endpoint(*unpack(early)[:2], memory(root/"H171/start.nvm"))
    endpoint(*unpack(common)[:2], memory(root/"H176/start.nvm"))
    for arm in "AB":
        endpoint(*unpack(common+c[arm])[:2], saved[arm])
    branches = {arm:common+c[arm[0]]+c[arm] for arm in ARMS}
    sources = dict(H156=first, H165=mid["history"], H171=second, H176=third)
    return sources, branches, saved


def variants(z, active, fired):
    """No slot, cue, task, correctness or position enters these transformations."""
    width = active[:, None]
    require(z.ndim == 2 and z.dtype == np.int64 and active.dtype == np.int64 and fired.dtype == np.bool_
            and active.shape == fired.shape == (len(z),) and np.all((0 <= z) & (z <= width))
            and np.all(active <= 1024), "excitation bounds")
    # any_fire pools the entire local population and is a nonlocal control only.
    # width_inhibited retains the existing width inhibition before the size penalty.
    return dict(raw=z, positive=(z > 0).astype(np.int64), majority=(2*z > width).astype(np.int64),
                any_fire=np.broadcast_to(fired[:, None], z.shape).astype(np.int64),
                width_inhibited=np.maximum(0, 32*z-15*width),
                excess=np.maximum(0, 2*z-width), rounded=np.maximum(0, z-width//2),
                fire_gated=z*fired[:, None])


def project(x, q, z, saved):
    """Per-sample factor. Its product with excitation must reproduce all signed currents."""
    endpoint(x, z, saved)
    n = len(x)
    require(0 < n <= 288 and x.dtype == q.dtype == np.int64 and x.shape[1:] == q.shape[1:]
            and x.ndim == 2 and x.shape[1] <= 4096 and 0 <= min(x.min(), q.min())
            and max(x.max(), q.max()) <= 255, "input bounds")
    # Also bounds the width-inhibited control, including partial sums.
    require(n*n*255*4096*32*1024 < 2**63, "current bound")
    sign = np.sign(n*q-saved.sx)
    factor = (n*x-saved.sx) @ sign.T
    require(np.array_equal(z.T @ factor, coefficient(saved) @ sign.T), "slot decomposition")
    return factor


def score(currents):
    """Agreement of current signs only. Zero selects slow decay."""
    require(currents.shape == (2, 12), "preview coverage")
    slow = currents >= 0
    correct = slow == (np.array(TASKS) % 2 == 0)
    groups = correct.reshape(2, 3, 4)
    return dict(currents=dict(zip(CUES, currents.tolist())), slow=int(slow.sum()), zero=int((currents == 0).sum()),
                hits=int(correct.sum()), quartets=int(groups.all(2).sum()),
                scenes={h:dict(hits=int(g.sum()), quartets=int(g.all(1).sum()))
                        for h, g in zip("ABC", groups.transpose(1, 0, 2))})


def spread(v):
    return [int(np.min(v)), int(np.max(v))] if len(v) else []


def branch(block, saved, q):
    x, z, rows = unpack(block)
    require(len(rows) == 288 and z.shape == (288, len(PORTS)), "complete course")
    active = np.array([r["active"] for r in rows], dtype=np.int64)
    fired = np.array([bool(r["fired"]) for r in rows])
    signals = variants(z[:, CHANNELS], active, fired)
    factor = project(x, q, z, saved)
    kinds = np.array([r["kind"] for r in rows])
    letters = np.array([r["letter"] for r in rows])
    pixels = np.array([r["pixels"] for r in rows])
    modes = {}
    sign = np.sign(saved.n*q-saved.sx)
    for name, signal in signals.items():
        currents = signal.T @ factor
        alternative = saved.n*(signal.T @ x)-np.outer(signal.sum(0), saved.sx)
        require(np.array_equal(currents, alternative @ sign.T), "transformed contact sum")
        delta = (signal[:, 0]-signal[:, 1])[:, None]*factor
        require(np.array_equal(delta.sum(0), currents[0]-currents[1]), "p minus z")
        modes[name] = dict(**score(currents), delta=delta.sum(0).tolist(),
                           by_slot=[delta[i::6].sum(0).tolist() for i in range(6)],
                           by_kind={k:delta[kinds == k].sum(0).tolist() for k in KINDS})
        if name == "raw":
            raw_delta = delta.tolist()
    stats = {}
    for k in KINDS:
        mask = kinds == k
        stats[k] = dict(count=int(mask.sum()), pixels=spread(pixels[mask]), active=spread(active[mask]),
                        fired=int(fired[mask].sum()), positive_cells=spread((z[mask] > 0).sum(1)),
                        raw_range=[spread(s) for s in signals["raw"][mask].T],
                        accepted={name:(v[mask] > 0).sum(0).tolist() for name, v in signals.items()})

    # Diagnostic subtraction only. Never remove an x or change n, SX or the query.
    erase = kinds == "erase"
    influence = {}
    for letter in (*LETTERS, "all"):
        mask = erase if letter == "all" else erase & (letters == letter)
        effect = dict(count=int(mask.sum()), active=spread(active[mask]),
                      excitation=np.unique(signals["raw"][mask], axis=0).tolist())
        for name, signal in signals.items():
            removed = signal[mask].T @ factor[mask]
            full = signal.T @ factor
            reduced = full-removed
            effect[name] = dict(accepted=(signal[mask] > 0).sum(0).tolist(), removed=removed.tolist(),
                                flips=int(((full >= 0) != (reduced >= 0)).sum()), without=score(reduced))
        influence[letter] = effect
    details = [dict(**r, raw=signals["raw"][i].tolist(), factor=factor[i].tolist(),
                    delta=raw_delta[i]) for i, r in enumerate(rows)]
    supports = [np.flatnonzero(row).tolist() for row in np.unique(z[active > 0] > 0, axis=0)]
    return dict(observations=len(rows), endpoint_verified=True, stats=stats, modes=modes, erasures=influence,
                nonempty_supports=supports,
                majority_without_erase_equals_any_fire=np.array_equal(
                    signals["majority"]*(~erase[:, None]), signals["any_fire"]), rows=details)


def measure(root):
    sources, histories, saved = courses(root)
    q = previews(root/"H176")
    return dict(protocol="H182", source=journal.fingerprint(Path(__file__)), sources=sources,
                tasks=TASKS, channels=CUES, difference="p minus z", observations=288,
                scope="Offline signed currents on H176 setup previews. No VM responses.",
                arms={arm:branch(histories[arm], saved[arm], q) for arm in ARMS})


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    root, out = args.archive.resolve(), args.output.resolve()
    require(not args.output.is_symlink() and not out.exists() and
            (not out.is_relative_to(root) or out.parent == root/"setup-H182"), "preserve archives and results")
    report = measure(root)
    data = journal.compact(report)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("x") as stream:
        stream.write(data)
    for arm, result in report["arms"].items():
        print(arm, {k:v["hits"] for k, v in result["modes"].items()})
