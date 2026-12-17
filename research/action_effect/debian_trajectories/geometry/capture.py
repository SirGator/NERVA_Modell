"""Supply the same three unmodified RGB frames to each fixed-area receptor grid."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

from baby0.state import fingerprint
from baby0.vm import require
from context_desktop_loop import study as desktop
from ndm_desktop import model
from neural_scaling import runner

from .. import capture as physical
from .. import sensor

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[2]
RESULTS = HERE / "results"
GRIDS = ("8x8", "16x4", "4x16", "32x2", "2x32")
MANIFEST = sensor.RESULTS / "physical.json"
BASELINE = sensor.RESULTS / "pulses.json.gz"


def sources():
    files = (HERE / "PLAN.md", MANIFEST, BASELINE, LAB / "examples/baby1_sensor.rs",
             LAB / "sensor_adaptation/receptors.rs")
    return {str(p.relative_to(LAB)): fingerprint(p) for p in files}


def trajectory(frames, key, timeline):
    with TemporaryDirectory() as work:
        root = Path(work)
        paths = []
        for i, image in enumerate(timeline):
            path = root / f"{i}.rgb"
            path.write_bytes(desktop.read_rgb(frames, image))
            paths.append(str(path))
        variants = {}
        for shape in GRIDS:
            with model.connected(root, ["--geometry", shape]) as host:
                steps = [model.exchange(host.proc, p) for p in paths]
            variants[shape] = [
                {
                    kind: {mode: row[kind][mode] for mode in sensor.MODES}
                    for kind in ("actual", "repeat")
                }
                | {"changes": row["changes"]}
                for row in steps[1:]
            ]
    return {"branch": list(key), "variants": variants}


def measure(private):
    manifest = physical.verify(runner.load(MANIFEST))
    require(manifest["dimensions"] == [1280, 800], "wrong dimensions")
    require(manifest == runner.load(private / "manifest.json"), "unexpected RGB archive")
    model.BIN = sensor.BINARY.resolve(strict=True)
    metadata = {"binary": fingerprint(model.BIN), "sources": sources()}
    with ThreadPoolExecutor(max_workers=3) as pool:
        futures = [
            pool.submit(trajectory, private / key[0] / "frames", key, timeline)
            for key, timeline in sensor.branches(manifest)
        ]
        rows = [job.result() for job in futures]
    old = runner.load(BASELINE)
    require([{"branch": r["branch"], "responses": r["variants"]["8x8"]} for r in rows] ==
            old["records"], "historical 8x8 receptor outputs changed")
    require(metadata == {"binary": fingerprint(model.BIN), "sources": sources()},
            "sources changed during replay")
    return {**metadata, "records": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", required=True, type=Path)
    parser.add_argument("--output", type=Path, default=RESULTS)
    args = parser.parse_args()
    args.output.mkdir()
    bundle = measure(args.private)
    runner.save(args.output / "observations.json.gz", bundle)
    print(len(bundle["records"]), "trajectories per grid, 8x8 matches")


if __name__ == "__main__":
    main()
