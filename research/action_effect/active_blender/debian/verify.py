"""Audit Debian hardware receipts and signed pulse equivalence without choosing actions."""

import argparse
import json
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from baby0.state import fingerprint
from baby0.vm import require
from neural_scaling import runner
from selectivity.tables import write

from . import capture


def compare(bundle):
    require(bundle["sources"] == capture.sources(), "capture dependencies changed")
    old = runner.load(capture.prior.ARCHIVE)
    require(all(bundle[name] == old[name] for name in ("iso", "qemu", "sensor", "phasic", "threshold")),
            "different hardware or sensors")
    screen = {r["pose"]: r["rgb"] for r in bundle["inputs"]}
    require(len(set(screen.values())) == len(bundle["inputs"]) == 5 and set(screen) == set(range(-2, 3)),
            "incomplete camera series")
    require(set(bundle["tonic"]) == set(screen.values()), "missing captured tonic input")
    effects = {tuple(r["pair"]): r for r in bundle["effects"]}
    rows, pose = [], 0
    used = set()
    for n, (key, r) in enumerate(zip(capture.ACTIONS, bundle["receipts"], strict=True), 1):
        next_pose = max(-2, min(2, pose + {"left": -1, "wait": 0, "right": 1}[key]))
        before, after = screen[pose], screen[next_pose]
        expected = {"key": key, "hardware": capture.KEYS[key]} if key != "wait" else None
        require(r["step"] == n and r["key"] == key and r["event"] == expected
                and r["reports"] == ([] if key == "wait" else [[key], []]) and r["elapsed_us"] > 0,
                "unexpected key receipt")
        require(r["before"] == before and r["after"] == after, "frame or keyboard direction mismatch")
        used.add((before, after))
        signals = effects[before, after]
        require((pose != next_pose) == (signals["pixels"] > 0), "invalid pixel activity")
        rows.append({"step": n, "key": key, "hardware": None if expected is None else expected["hardware"],
                     "pose": pose, "target": next_pose, "before": before, "after": after,
                     "pixels": signals["pixels"], "tonic": len(bundle["tonic"][after]),
                     "pulses": len(signals["pulse"]), "standard": len(signals["old"])})
        pose = next_pose
    require(pose == 0 and used == set(effects) and len(used) == len(bundle["effects"]),
            "missing or repeated pair field")
    directional = [(effects[screen[p], screen[p + 1]], effects[screen[p + 1], screen[p]])
                   for p in range(-2, 2)]
    opposite = sum(bool(a["pulse"]) and Counter((t, i ^ 1) for t, i in a["pulse"]) ==
                   Counter(map(tuple, b["pulse"])) for a, b in directional)
    summary = {"keys": sum(r["key"] != "wait" for r in rows), "steps": len(rows),
               "frames": len(screen), "distinct_tonic": len({runner.digest(v) for v in bundle["tonic"].values()}),
               "changes": sum(r["pixels"] > 0 for r in rows),
               "detected": sum(bool(r["pixels"] and r["pulses"]) for r in rows),
               "false_alarm": sum(not r["pixels"] and r["pulses"] > 0 for r in rows),
               "reversed": opposite, "undirected": len(directional)}
    return rows, summary


def verify_private(bundle, rendered, folder):
    from PIL import Image

    metadata = capture.metadata()
    require(metadata == {k: bundle[k] for k in metadata},
            "original binaries required for private sensor replay")
    require(fingerprint(rendered / "manifest.json") == bundle["manifest"] and
            capture.render_inputs(rendered) == bundle["inputs"], "changed render input")
    receipts = [json.loads(line) for line in (folder / "journal.jsonl").read_text().splitlines()]
    require(receipts == bundle["receipts"], "physical journal changed")
    frames = folder / "frames"
    for r in bundle["inputs"]:
        rgb = capture.lab.desktop.read_rgb(frames, r["rgb"])
        with Image.open(rendered / r["name"]) as source:
            require(source.tobytes() == rgb, "pixel mismatch between PNG and guest screendump")
    rebuilt = capture.prior.sensors(frames, receipts)
    require(all(bundle[k] == v for k, v in rebuilt.items()), "native receptor replay changed")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("write", "verify"))
    parser.add_argument("--private", type=Path)
    parser.add_argument("--rendered", type=Path)
    args = parser.parse_args()
    require(bool(args.private) == bool(args.rendered), "supply both private archives or neither")
    bundle = runner.load(capture.ARCHIVE)
    rows, summary = compare(bundle)
    if args.rendered:
        verify_private(bundle, args.rendered, args.private)
    path, result = capture.OUT / "steps.csv", capture.OUT / "summary.json"
    if args.command == "write":
        require(args.rendered, "verify pixels before generating public summary")
        write(path, rows)
        runner.save(result, summary)
    else:
        with TemporaryDirectory() as work:
            rebuilt = Path(work) / path.name
            write(rebuilt, rows)
            require(rebuilt.read_bytes() == path.read_bytes() and summary == runner.load(result),
                    "changed public summary")
    print(summary)


if __name__ == "__main__":
    main()
