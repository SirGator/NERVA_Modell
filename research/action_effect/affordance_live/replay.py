"""Reissue actual image-derived requests and independently run the published table replay."""

import argparse
import json
from concurrent.futures import ProcessPoolExecutor
from contextlib import ExitStack
from multiprocessing import get_context
from pathlib import Path
from tempfile import TemporaryDirectory

from baby0.vm import require
from neural_scaling import runner

from . import analysis, capture as run
from .capture import policy


def replay(session, binary, private, compare_table):
    seed = session["seed"]
    if private:
        path = private / str(seed)
        journal = [json.loads(line) for line in (path / "journal.jsonl").read_text().splitlines()]
        require(journal == session["records"], "journal differs")
        physical = [row for row in journal if row["kind"] in ("prepare", "idle", "physical")]
        sensor = run.fixture.sensors(path / "frames", physical)
        effects = {tuple(p["pair"]): p for p in sensor["effects"]}
    rows, histories = [], {}
    count = 0
    with TemporaryDirectory() as work, ExitStack() as stack:
        for record in session["records"]:
            kind = record["kind"]
            if kind == "arm":
                mode = record["mode"]
            if kind == "init":
                init, host = stack.enter_context(run.motor(Path(work) / mode, seed, mode, binary))
                require(init == record["graph"], "native inventory changed")
                rows = []
            if kind == "decision":
                decision = record
                if host:
                    proposal, _ = host.propose(record["tonic"], record["step"])
                    require(proposal == record["proposal"], "native proposal changed")
            if kind == "physical":
                measurement = record
            if kind == "response":
                if private:
                    before, after = measurement["before"], measurement["after"]
                    require(sensor["tonic"][before] == decision["tonic"], "tonic RGB replay changed")
                    signals = effects[before, after]
                    require(all(signals[k] == record[k] for k in ("old", "pulse", "pixels")),
                            "effect RGB replay changed")
                if host:
                    result = host.feedback(run.deliver(measurement), record["pulse"], record["step"])
                    require(result == record["receipt"], "native feedback changed")
                    count += 1
                rows.append(analysis.compressed(decision, measurement, record))
                if record["step"] == run.design(seed)[1]:
                    stack.close()
                    histories[mode] = {"seed": seed, "mode": mode, "init": init, "rows": rows}
    print(seed, count, "native proposals and receipts exact", "with private RGB" if private else "",
          flush=True)
    if seed != run.CHECK and compare_table:
        inputs = policy.load_fixture()
        for mode, measured in histories.items():
            reference = policy.history(seed, mode, *inputs, binary)
            require(reference == measured, "static table does not reproduce live history")
        print(seed, len(histories), "laps exact in independent table-driven replay", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path)
    parser.add_argument("--binary", type=Path, required=True)
    parser.add_argument("--compare-table", action="store_true")
    args = parser.parse_args()
    binary = args.binary.resolve(strict=True)
    saved = runner.load(run.ARCHIVE)
    analysis.summarize(saved)
    pilot = runner.load(run.PILOT)
    with ProcessPoolExecutor(max_workers=4, mp_context=get_context("spawn")) as workers:
        jobs = [workers.submit(replay, session, binary, args.private, args.compare_table)
                for session in saved["sessions"] + pilot["sessions"]]
        for job in jobs:
            job.result()


if __name__ == "__main__":
    main()
