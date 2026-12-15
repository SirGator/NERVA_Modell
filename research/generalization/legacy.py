"""Frozen H275. Measure a motor projection at identical times on independent restarts."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from intrinsic import debian_development as lab, tolerance_build
from intrinsic.exposure import filter_frame
from intrinsic.hundred import process
from intrinsic.terminal_audit import N
from observatory import journal
from .debian import verify


def run(origin, folder, out, jobs):
    model = origin / "H275"
    iso = tolerance_build.verify(model)["iso"]
    if verify(folder)["iso"] != iso:
        raise ValueError("unmatched ISO")
    out.mkdir(mode=0o700)
    rows = list(map(json.loads, (folder / "journal.jsonl").read_text().splitlines()))
    frames = list(dict.fromkeys(frame for row in rows for frame in row["frames"]))

    def observe(frame):
        with TemporaryDirectory() as work:
            raw = Path(work) / "raw.ppm"
            sensor = Path(work) / "sensor.ppm"
            journal.restore_frame(folder, frame, raw)
            filter_frame(raw, sensor)
            with process(model / "joined", N, model / "course.nvm", expected_tick=lab.START) as (_, query):
                result = query(sensor, [])
            return dict(frame=frame, motor=[v for b in result["bins"] for v in b["motor_arrivals"]],
                        binding=result["binding"]["fired"], keys=result["keys"])

    with (out / "motor.jsonl").open("x") as log, ThreadPoolExecutor(max_workers=jobs) as pool:
        for record in pool.map(observe, frames):
            print(journal.compact(record), file=log, flush=True)
    journal.store(out / "meta.json", dict(observer=journal.fingerprint(model / "joined"),
                  state=journal.fingerprint(model / "course.nvm"), inputs=journal.fingerprint(folder / "meta.json"),
                  output=journal.fingerprint(out / "motor.jsonl")))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("origin", "folder", "out"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--jobs", type=int, default=2)
    run(**vars(parser.parse_args()))
