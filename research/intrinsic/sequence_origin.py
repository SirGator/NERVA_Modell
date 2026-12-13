"""H192. Independent one-process M replay and provenance of C/M visual contacts.

The H135 motor copy is credited at its arrival, including task boundaries.
H136 supplies recorded single-character transitions, not training labels.
"""
import argparse
from collections import Counter
import gzip
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from observatory import journal
from . import hundred, sequence_course as course, terminal_audit as k
from .audit import require
from .letter_optics import sensor
from .local_check import history
from .local_pattern import observe, patterns
from .long_audit import checked_lines
from .own_effect import local

ORIGINS = {"C":"coupled", "M":"muted"}
LETTERS = "lspz"
LESSONS = (("H156","matched",96), ("H171","varied",96), ("H176","A",48), ("H186","NN",48))


def archive(root, phase):
    folder = root/phase
    meta, audit = (k.read(folder/f) for f in ("meta.json", "audit.json"))
    require(meta["protocol"] == audit["protocol"] == root.name and meta["completed"] and audit["replayed"]
            and meta["role"] == audit["role"] == phase and meta["study"] == journal.fingerprint(root/"study.json")
            and audit["manifest_sha256"] == journal.fingerprint(folder/"meta.json"), "recording identity")
    return meta["runs"], audit, checked_lines(folder/"journal.jsonl", meta["hashes"]["journal.jsonl"])


def raster(folder, r):
    return sensor(folder, r).sum(2, dtype=np.int16)


def overlap(w, active):
    """All positive weights conduct, including those strengthened just once."""
    present = set(np.flatnonzero(w > 0))
    changed = set(active)
    require(len(changed) == len(active) and all(0 <= j < len(w) for j in active), "pattern IDs")
    drive = len(changed)-16*len(present ^ changed)
    return dict(contacts=len(present), active=len(changed), matching=len(present & changed),
                extra=len(present-changed), missing=len(changed-present), strengthened=int((w >= 2).sum()),
                drive=drive, fired=drive >= 8)


def templates(root):
    _, audit, rows = archive(root, "tests")
    output = {}
    for key in LETTERS:
        reference = []
        for r in rows:
            if r["slot"] == 1 and r["cue"] == [key]:
                a = rows[r["i"]-1]
                require(a["external"] == [key] and a["trial"] == r["trial"] and not r["executed"], "H136 demo")
                fields = patterns(raster(root/"tests", a), raster(root/"tests", r))
                require(fields == r["net"]["local"]["active"], "H136 transition")
                reference.append(fields)
        require(len(reference) == 4 and all(v == reference[0] for v in reference), "H136 template")
        output[key] = reference[0]
    return output, audit["manifest_sha256"]


def provenance(root, cues):
    runs, audit, rows = archive(root, "train")
    states, reports = {}, {}
    for branch, arm in ORIGINS.items():
        parts = [v for v in runs if v["arm"] == arm]
        require(len(parts) == 2, "H135 parts")
        start = parts[0]
        model, last, spikes = history(root/start["old"], start["tick"])
        pending = start["previous"]
        keys, arrivals, events = Counter(), Counter(), []
        for part, run in enumerate(parts):
            dest = root/run["save"]
            require(run["part"] == part and run["count"] == 64 and run["previous"] == pending
                    and run["before"] == journal.fingerprint(root/run["old"])
                    and (not part or run["before"] == parts[0]["after"])
                    and run["after"] == audit["endpoints"][run["save"]]["sha256"] == journal.fingerprint(dest),
                    "H135 chain")
            for r in rows[run["first"]:run["first"]+run["count"]]:
                require(r["arm"] == arm and r["executed"] == pending and
                        r["net"]["bins"][0]["copy"] == [pending == [p] for p in k.PORTS], "copy arrival")
                grid = raster(root/"train", r)
                active = patterns(last, grid)
                copied = k.PORTS.index(pending[0]) if pending else None
                if pending:
                    letter = pending[0]
                    before = overlap(model.w[copied], active)
                    arrivals.update(pending)
                response = observe(model, active, copied)
                require(dict(response, coupled=branch == "C") == r["net"]["local"], "H135 response")
                for p in response["fired"]:
                    spikes[p] += 1
                if pending:
                    events.append(dict(index=r["i"], slot=r["slot"], key=letter, boundary=r["slot"] == 0,
                                       confirmed=before["matching"], active=len(active),
                                       template=active == cues[letter] if letter in cues else None,
                                       fired=copied in response["fired"], formed=response["formed"],
                                       removed=response["removed"], up=response["up"], down=response["down"]))
                keys.update(r["sent"])
                last, pending = grid, r["sent"]
            tick = run["tick"]+32*run["count"]
            saved, final, counts = history(dest, tick)
            require(pending == run["pending"] and np.array_equal(last, final)
                    and np.array_equal(model.w, saved.w) and counts == spikes, "H135 endpoint")
        require(tick == course.START and arrivals+Counter(pending) == keys+Counter(start["previous"]),
                "pending key accounting")
        states[branch] = (dest, model.w > 0, last, pending, spikes)
        details = {}
        for key, fields in cues.items():
            seq = [v for v in events if v["key"] == key]
            details[key] = dict(sent=keys[key], arrivals=len(seq), exact=sum(v["template"] for v in seq),
                                reconfirmed=sum(v["confirmed"] > 0 for v in seq),
                                last=seq[-1] if seq else None, **overlap(model.w[k.PORTS.index(key)], fields))
        reports[branch] = dict(origin=run["after"], incoming=start["previous"], pending=pending,
                               sent=dict(keys), arrivals=dict(arrivals), events=events, letters=details)
    return states, reports, audit["manifest_sha256"]


def trace(path, digest):
    require(journal.fingerprint(path) == digest, "trace hash")
    with gzip.open(path, "rt") as stream:
        data = json.load(stream)
    require(len(data) == 288, "trace length")
    return data


def check_local(mask, previous, now, feedback, net):
    active = patterns(previous, now)
    copied = k.PORTS.index(feedback[0]) if feedback else None
    response = local(mask, active, copied)
    require(net["local"] == dict(response, active=active, contacts=int(mask.sum()), coupled=True,
                                  up=0, down=0, formed=0, removed=0), "fixed visual contacts")
    z = (2*mask[:, active].sum(1) > len(active)).astype(np.int64)
    require(z.tolist() == net["dendritic"]["excitation"] and
            net["bins"][0]["copy"] == [feedback == [p] for p in k.PORTS], "majority or physical copy")
    return response["fired"]


def replay(root, tmp, states, training):
    directory = root.parent
    m = training["results"]
    mlog = trace(root/"M.json.gz", m["trace"])
    h183, h186 = directory/"H183", directory/"H186"
    mm = k.read(h183/"training.json")
    clog = trace(h183/"MM.json.gz", mm["results"]["MM"]["trace"])
    prefix = k.read(h186/"prefix.json")
    require(mm["start"] == journal.fingerprint(states["C"][0]) and
            prefix["end"] == mm["results"]["MM"]["after"] == journal.fingerprint(h183/"MM.nvm")
            and prefix["observations"] == 240 and prefix["artifacts"]["start.nvm"] == journal.fingerprint(h186/"start.nvm")
            and training["reference"] == journal.fingerprint(h186/"study.json")
            and m["origin"]["sha256"] == journal.fingerprint(states["M"][0])
            and states["C"][3] == ["k"] and states["M"][3] == ["e"], "initial histories")
    binary = root/"majority"
    guard = hundred.budget(tmp, k.N, hundred.sizes(binary), m["peak"])
    save, ppm = tmp/"unbroken.nvm", tmp/"input.ppm"
    last = {b:v[2] for b, v in states.items()}
    spikes = {b:np.array(v[4]) for b, v in states.items()}
    actual, frames = [], []
    with hundred.process(binary, k.N, states["M"][0], save, expected_tick=course.START) as (info, query):
        for part, (name, arm, n) in zip(m["parts"], LESSONS, strict=True):
            folder = directory/name/"train"
            runs, audit, rows = archive(folder.parent, "train")
            run, = (r for r in runs if r["arm"] == arm)
            first = run["first"]
            require((part["archive"], part["arm"], part["manifest"], part["n"]) ==
                    (name, arm, audit["manifest_sha256"], len(frames)+n) and run["count"] == n
                    and run["tick"] == course.START+32*len(frames), "passive course order")
            if name == "H186":
                require(run["before"] == prefix["artifacts"]["start.nvm"] and run["save"] == course.ORIGINAL
                        and run["after"] == audit["endpoints"][run["save"]]["sha256"]
                        == journal.fingerprint(h186/run["save"]) == training["artifacts"]["C.nvm"], "NN identity")
            for r in rows[first:first+n]:
                i = len(frames)
                c = clog[i] if i < 240 else dict(index=r["i"], **r)
                v = mlog[i]
                feedback = {b:(state[3] if i == 0 else []) for b, state in states.items()}
                require(r["arm"] == arm and not r["sent"] and r["role"] == "observe"
                        and c["sensor"] == v["sensor"] == r["sensor"] and c["index"] == v["index"] == r["i"]
                        and c["executed"] == r["executed"] == feedback["C"]
                        and v["executed"] == feedback["M"], "same images, branch-specific feedback")
                journal.restore_frame(folder, r["sensor"], ppm)
                current = raster(folder, r)
                net = query(ppm, feedback["M"])
                require(k.h.exact(net, v["net"]), f"continuous replay {i}")
                fired = {}
                for b, response in (("C", c["net"]), ("M", net)):
                    cells = check_local(states[b][1], last[b], current, feedback[b], response)
                    fired[b] = cells
                    spikes[b][cells] += 1
                    last[b] = current
                frames.append(r["sensor"])
                actual.append(fired)
            print(name, arm, len(frames), flush=True)
    digest = journal.fingerprint(save)
    require(len(frames) == 288 and 0 < info["peak"] < guard["reserve"]
            and digest == training["artifacts"]["M.nvm"] == m["parts"][-1]["after"], "unbroken endpoint")
    for b in states:
        final, image, counts = history(root/f"{b}.nvm", course.END)
        require(np.array_equal(last[b], image) and np.array_equal(states[b][1], final.w > 0)
                and np.array_equal(spikes[b], counts), "local endpoint")
    return dict(continuous=digest, observations=len(frames), sensors=frames, fired=actual, peak=info["peak"],
                guard=guard, prefix=journal.fingerprint(h186/"prefix.json"), reference=journal.fingerprint(h186/"train/audit.json"))


def measure(root, tmp):
    training = k.read(root/"training.json")
    require(training["protocol"] == "H192" and training["end"] == course.END
            and training["source"] == journal.fingerprint(Path(course.__file__))
            and all(training["artifacts"][f] == journal.fingerprint(root/f)
                    for f in ("majority", "C.nvm", "M.nvm")), "sealed H192 training")
    cues, check = templates(root.parent/"H136")
    states, reports, origin = provenance(root.parent/"H135", cues)
    replayed = replay(root, tmp, states, training)
    return dict(protocol="H192", source=journal.fingerprint(Path(__file__)),
                training=journal.fingerprint(root/"training.json"), H135=origin, H136=check,
                origins=reports, replay=replayed)


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    root = args.archive.resolve()
    require(not args.output.exists() and not args.output.is_symlink() and
            not args.output.resolve().is_relative_to(root), "preserve archive and results")
    args.output.parent.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=args.output.parent) as wd:
        report = measure(root, Path(wd))
    data = journal.compact(report)
    with args.output.open("x") as stream:
        stream.write(data)
    print(report["replay"]["continuous"], journal.fingerprint(args.output))
