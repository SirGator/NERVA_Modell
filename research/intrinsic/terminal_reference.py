"""H105 electrical control from the same H103 parent. No guest or live actions."""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from observatory import journal
from .audit import require
from .exposure import filter_frame
from .hundred import budget, process, sizes
from .terminal_build import N, PARENT


def cells(path):
    with path.open("rb") as stream:
        stream.seek(8)
        skip = int.from_bytes(stream.read(4), "little")
        stream.seek(12 + skip)
        data = stream.read()
    require(len(data) == N*44+8, "payload length")
    return data[:-8]


def check(archive, out):
    study = json.loads((out/"study.json").read_text())
    parent = archive/"H100/states/2-1.nvm"
    require(journal.fingerprint(parent) == PARENT, "parent changed")
    for k, digest in study["artifacts"].items():
        require(journal.fingerprint(out/k) == digest, "artifact changed")
    setup = json.loads((out/"setup/meta.json").read_text())
    with TemporaryDirectory() as work:
        tmp = Path(work)
        journal.restore_frame(out/"setup", setup["entries"][0]["image"], tmp/"screen.ppm")
        image = tmp/"sensor.ppm"
        filter_frame(tmp/"screen.ppm", image)
        observed = []
        peak = 0
        for key, start, repeats in (("affine", parent, 8), ("keys", out/"start.nvm", 1)):
            binary = (archive if key == "affine" else out)/key
            budget(out, N, sizes(binary), peak)
            with process(binary, N, start, tmp/key, expected_tick=48) as (info, query):
                data = []
                for action in ([], ["a"], ["d"]):
                    for step in range(repeats):
                        bins = query(image, [] if step else action)["bins"]
                        for b in bins:
                            for field in ("motor", "motor_arrivals", "us"):
                                del b[field]
                            require(not any(b["copy"][2:]), "uncommanded copy")
                            b["copy"] = b["copy"][:2]
                        data.extend(bins)
                observed.append(data)
            peak = max(peak, info["peak"])
        require(len(observed[0]) == 96 and observed[0] == observed[1], "different core response")
        require(cells(tmp/"affine") == cells(tmp/"keys"), "terminal state differs")
    journal.store(out/"reference.json", dict(ticks=96, identical_bytes=44*N, peak=peak,
                  study=journal.fingerprint(out/"study.json"), setup=journal.fingerprint(out/"setup/meta.json")))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("out", type=Path)
    args = cli.parse_args()
    check(args.archive.resolve(), args.out.resolve())
