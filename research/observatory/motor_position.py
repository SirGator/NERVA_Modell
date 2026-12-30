"""Replay a whole minute without interruption, then cross stimulus position and brightness."""

import json
from argparse import ArgumentParser
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory

from sensory_organization.trials import digest, read, write

from . import audit_motor_input as audit
from . import motor_input as study

RESULT = Path(__file__).with_name("motor-position.json.gz")
LOCATIONS = ("vga", "x", "y", "xy")
IMAGES = LOCATIONS + tuple(name + "_half" for name in LOCATIONS)


def stimuli():
    original, black = study.frames()
    prefix = original[:15]
    rows = [original[i : i + 1920] for i in range(len(prefix), len(original), 1920)]
    images = {}
    for location in LOCATIONS:
        lines = rows[200:] + rows[:200] if "y" in location else rows
        pixels = b"".join(row[960:] + row[:960] if "x" in location else row for row in lines)
        images[location] = prefix + pixels
        images[location + "_half"] = prefix + pixels.translate(bytes(k // 2 for k in range(256)))
    return {k: images[k] for k in IMAGES} | {"black": black}


def verify_continuation(whole, segments):
    a, b = segments
    if (
        whole["start"] != 0
        or whole["previous"] != []
        or whole["end"] != b["end"]
        or whole["keys"] != b["keys"]
        or whole["checkpoint"] != b["checkpoint"]
        or any(whole[k] != a[k] + b[k] for k in ("windows", "packets"))
    ):
        raise ValueError("uninterrupted history differs from the split run")


def match(panel, old):
    if any(panel[k] != old[k] for k in ("targets", "changed")):
        raise ValueError("different initial motor state")
    if set(panel["responses"]) != set(study.ARMS) or any(
        panel["responses"][k][0] != old["responses"][k][0] for k in study.ARMS
    ):
        raise ValueError("unshifted stimulus differs")


def simulate(record, folder, paths, binary):
    cfg = record["config"]
    end = record["checkpoints"][-1]
    path = folder / f"{cfg['seed']}.json.gz"
    if not path.exists():
        with TemporaryDirectory(dir=folder) as td:
            checkpoint = Path(td) / "final.nvm"
            whole = study.experience(cfg, paths["vga"], 0, study.STOPS[-1], [], None, checkpoint)
            verify_continuation(whole, record["checkpoints"])
            original = study.probe(binary, cfg, (paths["vga"], paths["black"]), checkpoint)
            if original != end["panel"]:
                raise ValueError("reference or black replay differs")
            panel = study.probe(binary, cfg, [paths[k] for k in IMAGES], checkpoint)
            match(panel, original)
        write(
            path,
            {
                "seed": cfg["seed"],
                "history": digest(whole),
                "reference": digest(original),
                "panel": panel,
                "images": {k: sha256(p.read_bytes()).hexdigest() for k, p in paths.items()},
            },
        )
    return read(path)


def run(rows, folder, jobs):
    from . import journal

    folder.mkdir(parents=True, exist_ok=True)
    binary = journal.BINARY.with_name("motor_mass")
    frames = stimuli()
    if study.origins(binary, frames["black"]) != rows[0]["origins"]:
        raise ValueError("use the same builds and codecs for the continuous replay")
    with TemporaryDirectory(dir=folder) as td:
        paths = {}
        for name, value in frames.items():
            paths[name] = Path(td) / f"{name}.ppm"
            paths[name].write_bytes(value)
        with ThreadPoolExecutor(max_workers=jobs) as pool:
            result = list(pool.map(lambda row: simulate(row, folder, paths, binary), rows))
    if study.origins(binary, frames["black"]) != rows[0]["origins"]:
        raise ValueError("engine changed during replay")
    return result


def temporal_control(left, right):
    """Post hoc comparisons, each separated by half a probe in time, within and across inputs."""
    half = study.LOOK // 2

    def distance(a, b):
        disagreements = sum(set(p["keys"]) != set(q["keys"]) for p, q in zip(a, b, strict=True))
        x, y = (Counter(k for item in arm for k in item["keys"]) for arm in (a, b))
        return disagreements, sum(abs(x[k] - y[k]) for k in x.keys() | y.keys())

    out = {}
    for name, pairs in (
        ("within", ((left, left), (right, right))),
        ("across", ((left, right), (right, left))),
    ):
        measures = [distance(a[:half], b[half:]) for a, b in pairs]
        out[name + "_mismatch"] = sum(n for n, _ in measures)
        out[name + "_key_distance"] = sum(n for _, n in measures) / study.LOOK
    return out


def compare(rows, data):
    hashes = {k: sha256(v).hexdigest() for k, v in stimuli().items()}
    starts = {}
    for seed, record, item in zip(study.SEEDS, rows, data, strict=True):
        a, b = record["checkpoints"]
        joined = {k: a[k] for k in ("start", "previous", "keys")} | {
            "checkpoint": b["checkpoint"],
            "end": b["end"],
            "windows": a["windows"] + b["windows"],
            "packets": a["packets"] + b["packets"],
        }
        if (
            seed != item["seed"]
            or record["config"]["seed"] != seed
            or hashes != item["images"]
            or item["reference"] != digest(b["panel"])
            or item["history"] != digest(joined)
        ):
            raise ValueError("unmatched history, input, seed or reference")
        panel = item["panel"]
        audit.fingerprint(panel["native"])
        match(panel, b["panel"])
        details = {name: audit.responses(panel, b["keys"], name, IMAGES) for name in IMAGES}
        for name, seq in zip(IMAGES, panel["responses"]["intact"], strict=True):
            control = panel["responses"]["intact"][0]
            details[name]["temporal"] = temporal_control(control, seq)
            details[name]["other_keys"] = sum(
                sorted(p["keys"]) != sorted(q["keys"]) for p, q in zip(seq, control, strict=True)
            )
        starts[seed] = details
    result = {}
    for name in IMAGES:
        group = [v[name] for v in starts.values()]
        gains = [
            v[name]["fixed"]["outputs"] - v["vga"]["fixed"]["outputs"] for v in starts.values()
        ]
        result[name] = {
            "fixed_differences": gains,
            "temporal": {
                k: (sum if k.endswith("_mismatch") else median)(r["temporal"][k] for r in group)
                for k in group[0]["temporal"]
            },
            "larger_distance": sum(
                r["temporal"]["across_key_distance"] > r["temporal"]["within_key_distance"]
                for r in group
            ),
            "other_keys": sum(g["other_keys"] for g in group),
            "different_g35_g50": sum(g["g35_vs_g50"]["keys"] for g in group),
            "gains_g35_g50": [g["g35_vs_g50"]["gain"] for g in group],
            **{
                arm: {k: median(g[arm][k] for g in group) for k in group[0][arm]}
                for arm in audit.LABELS
            },
        }
    return {"summary": result, "starts": starts}


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=study.RESULT)
    parser.add_argument("--archive", type=Path, default=RESULT)
    parser.add_argument("--simulate", type=Path, metavar="CACHE")
    parser.add_argument("--jobs", type=int, choices=range(1, 13), default=3)
    parser.add_argument("--starts", action="store_true")
    args = parser.parse_args()
    base = read(args.source)
    audit.audit(base)
    rows = [r for r in base if r["config"]["resolution"] == 64 and r["config"]["distributed"]]
    data = read(args.archive) if args.simulate is None else run(rows, args.simulate, args.jobs)
    report = compare(rows, data)
    if args.simulate is not None:
        write(args.archive, data)
    print(json.dumps(report if args.starts else report["summary"], indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
