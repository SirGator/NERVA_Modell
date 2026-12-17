"""Reconstruct the physical exposure and keep every public test pair independent of private files."""

import argparse
import gzip
import json
from hashlib import sha256
from pathlib import Path
from subprocess import check_output
from tempfile import TemporaryDirectory

from baby0.vm import require
from neural_scaling import runner
from temporal_access.study import checksum

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
WARM = RESULTS / "exposure.json.gz"
TEST = RESULTS / "tests.json.gz"
SEEDS = (95601, 95602)
KEYS = ("left", "right")
SENSOR = "dd16fc8aa05193d8affd4fe963b08bd624d86b7c6c46d514dc1d172fbc2b2db0"
SOURCES = {
    "debian_choice/results/observations.json.gz": "452a4b6f00af03005d40164ae6f464382f2b6e8fd80fec0eaffc0378c18b3d36",
    "debian_choice/retina32/results/stimuli.json": "23194fd330f9c91df3a0429180567e749c63d7bd60bf54da2ba02144f394d9b4",
    "debian_choice/retina32/results/observer.json": "2ece55d3c2483475a948bde4da173b4ee990888271aec6e521a09b8c2d30523a",
    "local_motion/results/stimuli.json": "d515ddd2f14de3ec0e3305d7fe2b0faea5feee8cc795637cc3c49644311a16eb",
    "local_motion/results/observer.json": "e25cceebc5fcb3de2923ac870c111e93a980c20cf8e8a41a08beb649f7f743e3",
}


def codes(sensor, root, seed, rows):
    """New export directly from the actual guest screendumps in acquisition order."""
    frames = root / f"{seed}-gated" / "frames"
    with TemporaryDirectory() as work:
        paths = []
        for key in [rows[0]["before"]] + [row["after"] for row in rows]:
            raster = gzip.decompress((frames / (key + ".rgb.gz")).read_bytes())
            require(sha256(raster).hexdigest() == key and len(raster) == 1280 * 800 * 3, "guest RGB mismatch")
            path = Path(work) / (key + ".rgb")
            path.write_bytes(raster)
            paths.append(json.dumps(str(path)))
        stream = "\n".join(paths) + "\n"
        reply = check_output([sensor, "--retina", "32x20"], input=stream.encode(), timeout=45)
    return [json.loads(line)["actual"]["contrast_1"] for line in reply.splitlines()]


def physical(root, sensor, guest, reference):
    warm = []
    for seed in SEEDS:
        lap, = [s for s in guest["sessions"] if s["seed"] == seed and s["arm"] == "gated"]
        raw = lap["rows"][:16]
        tonic = codes(sensor, root, seed, raw)
        previous = raw[0]["before"]
        for n, (r, a, b) in enumerate(zip(raw, tonic[:-1], tonic[1:], strict=True), 1):
            motor = KEYS.index(r["key"])
            require(r["step"] == n and previous == r["before"] and r["after"] != previous and
                    r["reports"] == [[r["key"]], []] and r["event"] == {"key": r["key"], "hardware": 113 + motor}
                    and r["receipt"]["copy"] == [[46000, motor]], "unverified guest action")
            require(a == reference[r["before"]] and b == reference[r["after"]], "retinal response changed")
            warm.append({"seed": seed, "step": n, "motor": motor, "hardware": 113 + motor,
                         "before_sha256": r["before"], "after_sha256": r["after"], "before": a, "after": b})
            previous = r["after"]
    return {"sources": SOURCES, "sensor": SENSOR, "rows": warm}


def panels(data):
    require(all(checksum(data / path) == digest for path, digest in SOURCES.items()), "unverified source")
    tests, reference = [], {}
    for family in ("debian_choice/retina32", "local_motion"):
        folder = data / family / "results"
        samples, labels = (runner.load(folder / name)["rows"] for name in ("stimuli.json", "observer.json"))
        for r, label in zip(samples, labels, strict=True):
            if r["split"] == "pilot":
                continue
            require(all(label[k] == v for k, v in r.items() if k not in ("before", "after")), "unmatched test")
            if family == "local_motion":
                require(r["split"] == "holdout" and abs(r["pose"]) == 2, "wrong withheld subset")
                panel = "wait" if r["key"] == "wait" else r["condition"]
            else:
                panel = "blocked" if label["blocked"] else "guest"
                for side in ("before", "after"):
                    require(reference.setdefault(r[side + "_sha256"], r[side]) == r[side], "unequal code")
            motor = None if r["key"] == "wait" else KEYS.index(r["key"])
            tests.append({**r, "panel": panel, "truth": label["retinal_direction"], "motor": motor})
    return {"sources": SOURCES, "rows": tests}, reference


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("record", "verify"))
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--private", type=Path)
    parser.add_argument("--sensor", type=Path)
    args = parser.parse_args()
    require(bool(args.private) == bool(args.sensor), "both private files and sensor required")
    tests, reference = panels(args.data)
    guest = runner.load(args.data / "debian_choice/results/observations.json.gz")
    if args.sensor:
        warm = physical(args.private, args.sensor, guest, reference)
        if args.command == "record":
            require(checksum(args.sensor) == SENSOR and not (WARM.exists() or TEST.exists()), "preserve pin")
            RESULTS.mkdir(exist_ok=True)
            runner.save(WARM, warm)
            runner.save(TEST, tests)
        require(warm == runner.load(WARM), "physical exposure replay mismatch")
    require(args.sensor or args.command == "verify", "record requires new optical export")
    require(tests == runner.load(TEST), "test panels changed")
    for row in runner.load(WARM)["rows"]:
        lap, = [s for s in guest["sessions"] if s["seed"] == row["seed"] and s["arm"] == "gated"]
        action = lap["rows"][row["step"] - 1]
        require(action["event"]["hardware"] == row["hardware"] == 113 + row["motor"] and all(
            action[k] == row[k + "_sha256"] and row[k] == reference[action[k]] for k in ("before", "after")),
            "warmup differs from public images or motor receipts")
    print("verified 32 matched learning exposures and 96 guest plus 48 held-out probes")


if __name__ == "__main__":
    main()
