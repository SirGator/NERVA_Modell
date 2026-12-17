"""Cross-version replay of the archived G runs with the default Baby-1 host."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

from baby0.state import fingerprint
from baby0.vm import require
from baby1_native import study as original
from context_desktop_loop import study as desktop
from ndm_desktop import model
from neural_scaling import runner

from .study import HISTORY, LAB


def replay(record, root):
    name = desktop.name(record["seed"], record["context"], record["arm"])
    old = root / name
    branch = record["branch"]
    checkpoints = {
        "restart": record["restart"],
        "branch": branch["state"],
        "final": record["final"],
    }
    for kind, expected in checkpoints.items():
        require(fingerprint(old / f"{kind}.ndm") == expected, f"{name}: {kind} input")

    def frame(key):
        return desktop.read_rgb(old / "frames", key)

    with TemporaryDirectory() as work:
        work = Path(work)
        stream = ["--stream", str(record["seed"]), str(record["sensor"]), record["arm"]]
        for offset, stop, args, kind in (
            (0, desktop.RESTART, stream, "restart"),
            (desktop.RESTART, desktop.STEPS, ["--resume", old / "restart.ndm"], "final"),
        ):
            with model.connected(work, args) as host:
                for row in record["rows"][offset:stop]:
                    reply = host.step(frame(row["before"]))
                    require(reply == row["result"], f"{name}: step {reply['step']}")
                    if reply["step"] == branch["step"]:
                        require(host.save(work / "fork.ndm") == branch["state"], f"{name}: fork")
                require(host.save(work / f"{kind}.ndm") == checkpoints[kind], f"{name}: {kind}")

        row = record["rows"][branch["step"] - 1]
        for side, key in (("live", "after"), ("previous", "before")):
            with model.connected(work, ["--resume", old / "branch.ndm"]) as host:
                require(host.step(frame(row[key])) == branch[side], f"{name}: {side}")
        with model.connected(work, ["--resume", old / "final.ndm"]) as host:
            require(host.save(work / "roundtrip.ndm") == record["final"], f"{name}: final resume")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", required=True, type=Path)
    parser.add_argument("--binary", type=Path, default=LAB / "target/release/examples/baby1_native")
    parser.add_argument("--workers", type=int, choices=range(1, 5), default=3)
    args = parser.parse_args()
    model.BIN = args.binary.resolve(strict=True)
    records = runner.load(HISTORY)["records"]
    original.summarize(records)
    root = args.private.resolve(strict=True)
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = [pool.submit(replay, r, root) for r in records]
        for future in futures:
            future.result()
    print(f"{len(records)} G runs: {len(records)*desktop.STEPS} steps, "
          f"{3*len(records)} matching checkpoints, {2*len(records)} fork responses")


if __name__ == "__main__":
    main()
