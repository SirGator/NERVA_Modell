"""Run the predeclared darkness probes on saved copies, never the active guest."""

import argparse
import json
import os
import subprocess
import time
from itertools import islice
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image

from . import journal, open_line
from .live import physical_channels

BEGIN = 16
WINDOWS = 40
DURATIONS = (0, 5, 6)


def evaluate(rows, duration):
    if duration not in DURATIONS or len(rows) != WINDOWS:
        raise ValueError("unexpected follow-up schedule")
    end = BEGIN + duration
    removed = [contact for row in rows for contact in row["pruned"]]
    if len(removed) != len(set(removed)):
        raise ValueError("duplicate contact removal")
    return {
        "dark": duration,
        "silent_in_dark": sum(not r["action"] for r in rows[BEGIN:end]),
        "visual_in_dark": sum(r["visual"] for r in rows[BEGIN:end]),
        "first_output_after": next((i for i, r in enumerate(rows[end:]) if r["action"]), None),
        "removed": removed,
        "removal_windows": [r["i"] for r in rows if r["pruned"]],
        "formed": sum(r["formed"] for r in rows),
        "series": rows,
    }


def compare(arms):
    if [a["dark"] for a in arms] != list(DURATIONS):
        raise ValueError("missing dose")
    base, short, long = (a["series"] for a in arms)
    if base[:BEGIN] != short[:BEGIN] or short[: BEGIN + 5] != long[: BEGIN + 5]:
        raise ValueError("matched histories diverged before treatment")
    for arm in arms:
        arm["additional"] = sorted(set(arm["removed"]) - set(arms[0]["removed"]))
    return {"prediction": not arms[1]["additional"] and bool(arms[2]["additional"]), "arms": arms}


def replay(model, meta, images, black, duration):
    with journal.process(meta["config"], load_model=model) as (hdr, query, _):
        executed = journal.native_feedback(meta, hdr)
        blocked = meta["native"].get("last_blocked_motion")
        initial = hdr["initial"]["synapses"]
        rows = []
        for i, path in enumerate(images):
            frame = black if BEGIN <= i < BEGIN + duration else path
            r = query(journal.observation(frame, executed, blocked))
            executed, blocked = [], None
            initial += len(r["growth"]) - len(r["pruned"])
            if (
                r["identical"] is not True
                or r["end"] != (hdr["offset"] + i + 1) * 50000
                or r["synapses"] != initial
            ):
                raise ValueError("unverified probe or clock")
            rows.append(
                {
                    "i": i,
                    "visual": r["regions"][0][0],
                    "core": sum(g[0] for g in r["regions"][1:9]),
                    "action": bool(physical_channels(meta["mode"], hdr["keys"], r)),
                    "motor": r["regions"][9][0],
                    "pruned": r["pruned"],
                    "formed": len(r["growth"]),
                }
            )
    return evaluate(rows, duration)


def study(folder):
    meta = open_line.lineage(folder)
    if meta["apps"] != list(open_line.APPS) or meta["steps"] < WINDOWS:
        raise ValueError("expected the six-phase free desktop schedule")
    model = journal.native_input(folder, meta)
    result = {
        "journal": meta["journal_sha256"],
        "model": meta["native"]["sha256"],
        "offset": meta["native"]["offset"],
        "binary": meta["binary"],
        "phases": {},
    }
    with TemporaryDirectory() as tmp:
        black = Path(tmp) / "black.ppm"
        for phase in (1, 3):
            start = phase * meta["steps"]
            images = []
            for row in islice(journal.entries(folder), start, start + WINDOWS):
                if row["phase"] != phase or row["app"] != meta["apps"][phase]:
                    raise ValueError("unexpected image source")
                path = Path(tmp) / f"{row['i']}.ppm"
                journal.restore_frame(folder, row["image"], path)
                images.append(path)
            if len(images) != WINDOWS:
                raise ValueError("missing inputs")
            with Image.open(images[0]) as im:
                Image.new("RGB", im.size).save(black)
            result["phases"][meta["apps"][phase]] = compare(
                [replay(model, meta, images, black, d) for d in DURATIONS]
            )
    if journal.fingerprint(model) != result["model"]:
        raise ValueError("checkpoint changed")
    return result


def sealed(root, service, *, start=1):
    # The controller publishes each summary only after saving, validating and
    # synchronizing the guest. Keep the research results outside its directory.
    for i in range(start, 1000000):
        name = f"segment-{i:04d}"
        folder = root / name
        ready = root / f"{name}-summary.json"
        while not ready.is_file():
            if (
                not service
                or subprocess.run(
                    ["systemctl", "--user", "is-active", "--quiet", "--", service], check=False
                ).returncode
            ):
                if not ready.is_file():
                    return
            else:
                time.sleep(30)
        yield folder


def follow(root, output, service):
    root, output = root.resolve(), output.resolve()
    if output.is_relative_to(root) or not root.is_dir():
        raise ValueError("separate output and existing campaign required")
    output.mkdir(parents=True, exist_ok=True, mode=0o700)
    for folder in sealed(root, service):
        name = folder.name
        dest = output / f"{name}.json"
        if dest.exists():
            if (
                json.loads(dest.read_bytes())["model"]
                != open_line.lineage(folder)["native"]["sha256"]
            ):
                raise ValueError("different saved model")
            continue
        data = study(folder)
        journal.store(dest, data)
        print(
            name,
            data["offset"],
            {k: v["prediction"] for k, v in data["phases"].items()},
            flush=True,
        )


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--while-active", help="user service to follow for further sealed blocks")
    args = parser.parse_args()
    follow(args.root, args.output, args.while_active)
