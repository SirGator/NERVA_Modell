"""Run the predefined motor controls on the regular desktop observer, without a guest."""

import gzip
import json
import subprocess
import sys
import zlib
from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory

from sensory_model.build import REVISION
from sensory_model.visual_frame import SCREEN_SHA256, stimulus
from sensory_organization.trials import digest, read, write

SEEDS = range(32100, 32112)
CASES = tuple(product(SEEDS, (16, 64), (False, True)))
STOPS = (200, 1200)
LOOK = 72
PACKET = 20
ARMS = ("intact", "motor_homeostasis_50", "motor_homeostasis_35", "current_1")
# Fields moved to the journal by live.py, plus the paired-observer check.
META = (
    "keys",
    "motor",
    "start",
    "end",
    "model_us",
    "spikes",
    "active",
    "synapses",
    "increase",
    "decrease",
    "movement",
    "inhibitory",
    "regions",
    "homeostasis",
    "copies",
    "feedback",
    "identical",
)
RESULT = Path(__file__).with_name("motor-input.json.gz")


def packed(lines):
    """Measure lossless detail records only, excluding images, host clocks and disk overhead."""
    from compression import zstd

    if len(lines) != PACKET or any(not v or b"\n" in v for v in lines):
        raise ValueError("invalid detail packet")
    joined = b"\n".join(lines) + b"\n"
    block = zstd.compress(joined, level=3)
    gz = gzip.compress(joined, 1, mtime=0)
    singles = [gzip.compress(v, 1, mtime=0) for v in lines]
    if (
        zstd.decompress(block) != joined
        or gzip.decompress(gz) != joined
        or any(gzip.decompress(a) != b for a, b in zip(singles, lines, strict=True))
    ):
        raise ValueError("lossy detail packet")
    return {
        "sha256": sha256(joined).hexdigest(),
        "raw": len(joined),
        "individual": sum(map(len, singles)),
        "gzip": len(gz),
        "zstd": len(block),
    }


def experience(config, frame, start, end, feedback, source, destination):
    from . import journal

    previous = feedback
    packets, windows, data = [], [], []
    with journal.process(config, load_model=source, save_model=destination) as (header, query, _):
        if (
            header["window_us"] != 50_000
            or header.get("offset", 0) != start
            or header.get("structure_at", 0) != start
            or header.get("framework_revision") != REVISION
            or header["groups"][9] != 105
            or len(set(header["keys"])) != 105
        ):
            raise ValueError("wrong observer revision, layout or continuation")
        for i in range(start, end):
            row = query(journal.observation(frame, previous, None))
            fields = {k: row.pop(k) for k in META}
            if (
                fields["start"] != 1 + 50_000 * i
                or fields["end"] != (i + 1) * 50_000
                or fields["identical"] is not True
            ):
                raise ValueError("clock or unobserved twin differs")
            previous = fields["keys"]
            windows.append(
                [
                    sum(r[0] for r in fields["regions"][1:9]),
                    sum(fields["motor"]),
                    previous,
                    len(row["growth"]),
                    len(row["pruned"]),
                ]
            )
            data.append(journal.compact(row).encode())
            if len(data) == PACKET:
                packets.append(packed(data))
                data = []
    if data:
        raise ValueError("unexpected partial packet")
    return {
        "start": start,
        "end": end,
        "previous": feedback,
        "windows": windows,
        "packets": packets,
        "checkpoint": journal.fingerprint(destination),
        "keys": header["keys"],
    }


def probe(binary, settings, images, checkpoint):
    from . import journal

    command = {
        "settings": settings,
        "checkpoint": str(checkpoint),
        "stimuli": list(map(str, images)),
        "pending": [],
        "horizon": LOOK,
        "current_recovery": [1.0],
        "motor_homeostasis_input_rates": [50.0, 35.0],
    }
    raw = json.loads(subprocess.check_output([binary], input=journal.compact(command), text=True))
    if raw["sham"] != raw["intact"]:
        raise ValueError("sham differs from the frozen reference")
    targets = raw["intact"]["targets"]
    for k in ARMS:
        if not raw[k]["valid"] or raw[k]["targets"] != targets:
            raise ValueError("starting weights or cell state differ")
    return {
        "native": digest(raw),
        "targets": targets,
        "changed": raw["current_1"]["changed_motor_currents"],
        "responses": {k: raw[k]["responses"] for k in ARMS},
    }


def simulate(case, folder, paths, engines):
    from .partition_replay import configuration

    seed, resolution, distributed = case
    config = configuration("cortical", "native", resolution) | {
        "seed": seed,
        "distributed": distributed,
    }
    path = folder / f"{seed}-{resolution}-{int(distributed)}.json.gz"
    if not path.exists():
        checkpoints = []
        with TemporaryDirectory(dir=folder) as td:
            start, previous, source = 0, [], None
            for end in STOPS:
                dest = Path(td) / f"{end}.nvm"
                run = experience(config, paths[0], start, end, previous, source, dest)
                run["panel"] = probe(engines[1], config, paths, dest)
                checkpoints.append(run)
                previous, source, start = run["windows"][-1][2], dest, end
        write(path, {"origins": engines[0], "config": config, "checkpoints": checkpoints})
    row = read(path)
    if row["origins"] != engines[0] or row["config"] != config:
        raise ValueError("different engine, settings or input in the cache")
    return row


def origins(binary, dark):
    from compression import zstd

    from . import journal

    return {
        "observer": journal.fingerprint(),
        "probe": journal.fingerprint(binary),
        "framework": REVISION,
        "vga": SCREEN_SHA256,
        "dark": sha256(dark).hexdigest(),
        "python": sys.version.split()[0],
        "zlib": zlib.ZLIB_RUNTIME_VERSION,
        "zstd": zstd.zstd_version,
    }


def frames():
    pixels = stimulus()
    header = b"P6\n640 400\n255\n"
    if not pixels.startswith(header) or len(pixels) != len(header) + 640 * 400 * 3:
        raise ValueError("unexpected VGA dimensions")
    return pixels, header + bytes(640 * 400 * 3)


def run(folder, jobs):
    from . import journal

    binary = journal.BINARY.with_name("motor_mass")
    folder.mkdir(parents=True, exist_ok=True)
    pixels, dark = frames()
    engines = origins(binary, dark), binary
    with TemporaryDirectory(dir=folder) as td:
        paths = Path(td) / "vga.ppm", Path(td) / "dark.ppm"
        paths[0].write_bytes(pixels)
        paths[1].write_bytes(dark)
        with ThreadPoolExecutor(max_workers=jobs) as pool:
            for n, result in enumerate(
                pool.map(lambda case: simulate(case, folder, paths, engines), CASES), 1
            ):
                print(n, len(CASES), result["config"]["seed"], flush=True)
    if origins(binary, dark) != engines[0]:
        raise ValueError("executables changed")
    return [read(folder / f"{s}-{r}-{int(d)}.json.gz") for s, r, d in CASES]


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("result", type=Path)
    parser.add_argument("--jobs", type=int, choices=range(1, 13), default=4)
    args = parser.parse_args()
    rows = run(args.folder, args.jobs)
    from .audit_motor_input import audit

    audit(rows)
    write(args.result, rows)
