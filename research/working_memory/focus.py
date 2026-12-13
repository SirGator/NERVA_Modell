"""Camera experiment. Only contrast is used for centering after a request."""

import argparse
import json
from pathlib import Path
import random
import time
import numpy as np
from .adapt import samples
from .capture import process
from .model import quantize, traces
from .stimuli import CUES, Display, digest, pairs, plan, read, require, write

HEADER = b"P6\n1280 800\n255\n"


def center(ppm):
    from PIL import Image

    require(ppm.startswith(HEADER), "expected camera frame")
    image = Image.frombytes("RGB", (1280, 800), ppm[len(HEADER) :])
    box = image.getbbox()
    if box is None:
        return ppm
    left, top, right, bottom = box
    view = Image.new("RGB", image.size)
    view.paste(image, (640 - (left + right) // 2, 400 - (top + bottom) // 2))
    return HEADER + view.tobytes()


SEEDS = {991: 9901, 1001: 9911, 1003: 9912, 1005: 9913}


def protocol(core=991):
    rng = random.Random(SEEDS[core])
    words = pairs(rng, 60, list(range(3, 9)))
    previous = {t["word"] for part in ("old", "test", "large") for t in plan(part)["tasks"]}
    if core == 991:
        require(len(set(words)) == 60 and not previous.intersection(words), "overlap in focus test")
    jobs = [(i, c, face) for i in range(len(words)) for c in CUES for face in ("mono", "sans")]
    rng.shuffle(jobs)
    tasks = []
    frames = []
    for i, c, face in jobs:
        word = words[i]
        start = len(frames)
        wait = (8, 12, 16)[i % 3]
        for s in word + " " * wait + c + " " * 10:
            x, y = (
                (rng.choice([-12, -8, 8, 12]), rng.choice([-10, -7, 7, 10])) if s != " " else (0, 0)
            )
            frames.append([s, x, y, face])
        tasks.append(
            dict(
                index=i,
                start=start,
                word=word,
                hint=c,
                cue=start + len(word) + wait,
                end=len(frames),
                face=face,
            )
        )
    return dict(n=100000, core=core, tasks=tasks, frames=frames)


def prepare(history, lesson, out):
    base = read(history / "alternatives.json")
    joint = base["retain8"]
    with np.load(history / "prior.npz", allow_pickle=False) as data:
        gram = np.linalg.inv(data["population_p"])
        # If W solves G W = X'Y then summing the first 29 columns
        # of G W gives X' times the non-blank indicator. No old images.
        before = gram @ data["population_w"][:, :29].sum(axis=1)
    x, y = samples(lesson, joint, "population", "lesson")
    x = x / 256
    rhs = 4.5 * x.T @ (y != 29) - before
    weight = np.linalg.solve(gram + 4.5 * x.T @ x, rhs)
    gate = quantize(weight[:, None])[0][0]
    spec = dict(
        gate=gate.tolist(),
        initial=base["initial"]["population"],
        only=base["only8"]["population"],
        joint=joint["population"],
    )
    write(out / "division.json", spec)
    write(out / "plan.json", protocol())
    print("gate", int(abs(gate).sum()), "frames", len(protocol()["frames"]), flush=True)


def present(display, frame):
    s, x, y, face = frame
    return display[face].render(s, x, y)


def observe(binary, folder, out):
    spec = read(folder / "plan.json")
    require(spec == protocol(spec["core"]), "wrong focus stream")
    display = {f: Display(f) for f in ("mono", "sans")}
    start = time.monotonic()
    probes = 0
    temp = out.with_suffix(".part")
    require(not out.exists(), "existing log")
    with (
        temp.open("x") as f,
        process(binary, spec["n"], spec["core"], folder, refocus=center) as step,
    ):
        for i, frame in enumerate(spec["frames"], 1):
            ppm = present(display, frame)
            row = step(ppm)
            row["image"] = digest(ppm)
            require(
                ("probe" in row) == (row["survey"]["kind"] != row["survey"]["joint"]),
                "wrong request",
            )
            probes += int("probe" in row)
            print(json.dumps(row, separators=(",", ":")), file=f)
            if i % 500 == 0 or i == len(spec["frames"]):
                print(i, probes, round(time.monotonic() - start, 2), flush=True)
    temp.rename(out)


def controls(binary, folder, observed, out):
    spec = read(folder / "plan.json")
    active = []
    eligible = []
    for i, row in enumerate(traces(observed)):
        if "probe" in row:
            active.append(i)
        if min(row["survey"]["kind"], row["survey"]["joint"]) < 29:
            eligible.append(i)
    require(set(active).issubset(eligible), "request on double blank")
    selected = sorted(random.Random(9902).sample(eligible, len(active)))
    display = {f: Display(f) for f in ("mono", "sans")}
    for tag, indices, adjust in (("repeat", active, False), ("random", selected, True)):
        path = out / (tag + ".jsonl")
        require(not path.exists(), "existing control")
        tmp = path.with_suffix(".part")
        with tmp.open("x") as f, process(binary, spec["n"], spec["core"] + 1) as step:
            for i in indices:
                ppm = present(display, spec["frames"][i])
                if adjust:
                    ppm = center(ppm)
                row = step(ppm)
                row.update(image=digest(ppm), index=i)
                print(json.dumps(row, separators=(",", ":")), file=f)
        tmp.rename(path)
        print(tag, len(indices), flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    subs = p.add_subparsers(dest="action", required=True)
    definitions = (
        (prepare, "history lesson out"),
        (observe, "binary folder out"),
        (controls, "binary folder observed out"),
    )
    for fn, names in definitions:
        sub = subs.add_parser(fn.__name__)
        for name in names.split():
            sub.add_argument(name, type=Path)
    opt = vars(p.parse_args())
    {f.__name__: f for f, _ in definitions}[opt.pop("action")](**opt)
