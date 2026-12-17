"""Probe location dependence at fixed trained weights with translated input addresses."""

import argparse
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path

from baby0.state import fingerprint
from baby0.vm import require
from neural_scaling import runner

from . import step_forecast as study

OFFSETS = (-3, -2, -1, 0, 1, 2, 3)
WIDTH, HEIGHT, CHANNELS = 32, 20, 6


def shifted(frame, rows):
    stride = WIDTH * CHANNELS
    return sorted((time, ((address // stride + rows) % HEIGHT) * stride + address % stride)
                  for time, address in frame)


def probe(binary, archive, reference):
    dataset = runner.load(archive)
    families = study.prepare(dataset)
    acquisition = study.training_cases(dataset, families["source"])
    labels = [row for row in families["heldout"] if abs(study.PORTS[row["port2"]]) == 2]
    tests = tuple(product(labels, OFFSETS))
    original_apertures = study.anchors(labels, dataset)
    existing = {tuple(row["steps"]) + (row["scene"],): row["result"]
                for row in reference["controls"]["intact"]["early"]["rows"]}
    payloads = []
    for label, amount in tests:
        frames = study.spec(label, dataset)
        payloads.append({key: shifted(frames[key], amount) for key in "abc"} | {"motor": frames["motor"]})
    record = study.run_native(binary, "cohort", "intact", acquisition, payloads)
    require(len(record["probes"]) == len(tests), "incomplete translated replay")
    unshifted = {tuple(label["steps"]) + (label["scene"],): native
                 for (label, amount), native in zip(tests, record["probes"], strict=True) if amount == 0}
    groups = defaultdict(Counter)
    results = []
    for (label, amount), native in zip(tests, record["probes"], strict=True):
        source = original_apertures[study.pair_key(label)]
        aperture = {key: point | {"y": point["y"] + 40 * amount} for key, point in source.items()}
        require(aperture["amber"]["x"] < aperture["cyan"]["x"] and
                all(100 < point["y"] < 700 for point in aperture.values()), "invalid comparison aperture")
        early, late = (study.read(native[part], label, dataset, aperture) for part in ("early", "late"))
        order = tuple(label["steps"]) + (label["scene"],)
        aperture_only = study.read(unshifted[order]["early"], label, dataset, aperture)
        native_only = study.read(native["early"], label, dataset, source)
        if not amount:
            require(early == existing[order], "zero-shift control diverged")
        group = groups[label["port2"], amount]
        group["cases"] += 1
        for stage, response in (("early", early), ("late", late),
                                ("aperture_only", aperture_only), ("native_only", native_only)):
            for name in ("amber", "cyan"):
                n = sum(response["counts"][name])
                group[f"{stage}_{name}_active"] += n > 0
                group[f"{stage}_{name}_spikes"] += n
        sign = 1 if study.PORTS[label["port2"]] < 0 else -1
        sites = {y: sum(s["x"] == 10 and s["y"] == y and s["direction"] == sign
                        for k in ("fast", "slow") for s in native["early"][k]) for y in (6, 10)}
        for y, count in sites.items():
            group[f"site_420_{40 * y + 20}_spikes"] += count
        results.append(label | {"raster_rows": amount, "early": early, "late": late,
                                "aperture_only": aperture_only, "native_only": native_only, "sites": sites})
    return {"native_sha256": runner.digest(record), "results": results,
            "by_port_and_offset": {f"{port}/{amount}": values for (port, amount), values in groups.items()}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("archive", "binary", "reference", "output"):
        parser.add_argument(f"--{arg}", type=Path, required=True)
    parser.add_argument("--verify-against", type=Path)
    args = parser.parse_args()
    reference = runner.load(args.reference)
    require(fingerprint(args.archive) == reference["archive"] and fingerprint(args.binary) == reference["binary"],
            "capture or binary differs from the blind primary runs")
    result = probe(args.binary.resolve(), args.archive, reference)
    if args.verify_against:
        require(runner.encode(result) == runner.encode(runner.load(args.verify_against)), "different synthetic replay")
    require(not args.output.exists(), "preserve previous measurement")
    runner.save(args.output, result)
    for key, row in result["by_port_and_offset"].items():
        print(key, dict(row), flush=True)


if __name__ == "__main__":
    main()
