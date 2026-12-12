"""H109. Independently paired sensory probes of archived demonstrations.

Use a release build of examples/visibility.rs. It has no motor decoder and
no guest connection. Only the original stream advances each reference.
"""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image

from observatory import journal
from .audit import require
from .terminal_audit import COMMANDS, N, pixels, read
from .terminal_balance import projection

STUDIES = {"prior": ("H105", "train"), "classic": ("H108", "classic"), "balance": ("H108", "balance")}


def prepare(folder, section):
    meta = read(folder/"meta.json")
    proof = read(folder/"audit.json")
    require(proof["replayed"] and proof["manifest_sha256"] == journal.fingerprint(folder/"meta.json")
            and meta["hashes"]["journal.jsonl"] == journal.fingerprint(folder/"journal.jsonl")
            and (meta["protocol"], meta["role"]) == STUDIES[section], "unverified section")
    runs = [r for r in meta["runs"] if r["arm"] != "free"]
    require(len(runs) == (8 if section == "balance" else 4) and all(r["count"] == 96 for r in runs),
            "unexpected number of branches")
    return runs


def masks(row, rgb, blank, glyphs):
    """PIL boxes are half open. The original filter was applied at recording time."""
    i = row["slot"]
    if i >= 6:
        return
    command = COMMANDS[row["task"]]
    require(row["role"] == "observe" and row["external"] == command[i:i+1] and not row["sent"],
            "external typing sequence")
    edit = rgb.copy()
    edit.paste(blank, (0, 80))
    yield "prompt", edit
    count = min(i, len(command)-1)
    if count:
        for j in range(count):
            cell = rgb.crop((381+10*j, 264, 391+10*j, 283)).tobytes()
            require(cell == glyphs.setdefault(command[j], cell) and 0 < sum(cell) < 190*3*51,
                    f"unexpected glyph {command[j]} at {row['i']}")
        edit = rgb.copy()
        edit.paste((0, 0, 0), (381, 264, 381+10*count, 283))
        yield "command", edit
    if 1 <= i < len(command):
        edit = rgb.copy()
        edit.paste((0, 0, 0), (381+10*(i-1), 264, 381+10*i, 283))
        yield "single"+str(i), edit
    if i >= len(command):
        edit = rgb.copy()
        edit.paste((0, 0, 0), (230, 283, 1032, 302))
        yield "answer", edit


def replay(engine, base, folder, run, rows, tmp, mult, blank, glyphs):
    parent = folder.parent if folder.name == "train" else base
    start, end = [parent/run[name] for name in ("old", "save")]
    require(journal.fingerprint(start) == run["before"] and journal.fingerprint(end) == run["after"],
            "state changed")
    probes = []
    with subprocess.Popen([engine, start, end], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          text=True) as proc:
        for local, row in enumerate(rows):
            require(row["i"] == run["first"]+local and row["slot"] == local%16 and
                    row["arm"] == run["arm"], "row order")
            rgb = Image.frombytes("RGB", (1280, 800), pixels(folder, row["sensor"]))
            rgb.save(tmp/"frame.ppm")
            edits = {}
            for key, alt in masks(row, rgb, blank, glyphs):
                dest = tmp/(key+".ppm")
                alt.save(dest)
                edits[key] = str(dest)
            print(journal.compact(dict(original=str(tmp/"frame.ppm"), edits=edits)), file=proc.stdin, flush=True)
            result = json.loads(proc.stdout.readline())
            require(result["tick"] == run["tick"]+32*(local+1) and len(result["events"]) == 32, "sensor time")
            for hits, b in zip(result["events"], row["net"]["bins"], strict=True):
                require(sum(n for c, n in hits) == b["visual"] and
                        sum(n*mult[c] for c, n in hits) == b["visual_arrivals"], "sensor or fan-out mismatch")
            if local%16 == 0:
                current = {}
                probes.append(dict(arm=row["arm"], episode=row["episode"], task=row["task"], i=row["i"],
                                   contrasts=current))
            for key, values in result["contrast"].items():
                require(key in current or key in edits, "unrequested contrast")
                if key not in edits:
                    require(not values["rates"] and values["l1_hz"] == 0, "edit after exposure")
                current.setdefault(key, []).append(dict(slot=row["slot"], **values))
        proc.stdin.close()
        require(proc.wait() == 0, "failed to reproduce the sensory checkpoint")
    return probes


def summary(episodes):
    grouped = {}
    for trial in episodes:
        command = COMMANDS[trial["task"]]
        for key, frames in trial["contrasts"].items():
            group = "single" if key.startswith("single") else key
            tags = [group]
            if group == "single":
                tags.append(command[int(key[-1])-1])
            start = frames[0]["slot"]
            first = {k: next(((v["slot"]-start)*32+v[k] for v in frames if v[k] is not None), None)
                     for k in ("first_raw", "first_signal")}
            require(len(frames) == 16-start and (first["first_signal"] is None or
                    first["first_raw"] is not None and first["first_raw"] <= first["first_signal"]),
                    "inconsistent contrast")
            for tag in tags:
                counts = grouped.setdefault(tag, Counter())
                counts["total"] += 1
                counts["rate"] += int(frames[0]["rates"] > 0)
                for k, tick in first.items():
                    counts[k+"_window"] += int(tick is not None and tick < 32)
                    counts[k+"_demo"] += int(tick is not None and tick < 32*(6-start))
                    counts[k+"_episode"] += int(tick is not None)
    return grouped


def audit(base, section, engine, output):
    folder = base.joinpath(*STUDIES[section])
    runs = prepare(folder, section)
    source = base/"H105/setup"
    entry = read(source/"meta.json")["entries"][0]
    bg = Image.frombytes("RGB", (1280, 800), pixels(source, entry["before"]))
    blank = bg.crop((0, 80, 1280, 135)).point([i//5 for i in range(256)]*3)
    mult = np.bincount(projection(np.arange(N))[0], minlength=256).tolist()
    episodes, glyphs = [], {}
    with TemporaryDirectory() as work, (folder/"journal.jsonl").open() as data:
        if section == "prior":
            for _ in range(192):
                next(data)
        for run in runs:
            rows = [json.loads(next(data)) for _ in range(96)]
            episodes.extend(replay(engine, base, folder, run, rows, Path(work), mult, blank, glyphs))
            print(section, run["arm"], run["part"], len(episodes), flush=True)
        require(not data.readline(), "unaccounted data")
    counts = summary(episodes)
    require(len(glyphs) == 5 and counts["single"]["total"] == 5*len(episodes)//2, "wrong letter sample")
    journal.store(output, dict(section=section, runs=len(runs), engine=journal.fingerprint(engine),
                  source=journal.fingerprint(folder/"meta.json"), episodes=episodes, counts=counts))
    print(journal.compact(counts), flush=True)


if __name__ == "__main__":
    os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("base", type=Path)
    cli.add_argument("section", choices=tuple(STUDIES))
    cli.add_argument("engine", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    audit(args.base.resolve(), args.section, args.engine.resolve(), args.output.resolve())
