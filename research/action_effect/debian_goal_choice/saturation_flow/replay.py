"""Reissue all archived motor requests. Optionally recompute raw RGB sensor inputs."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from contextlib import ExitStack
from multiprocessing import get_context
from pathlib import Path
from tempfile import TemporaryDirectory

from baby0.vm import require
from neural_scaling import runner

from . import analysis, capture as run
from .capture import live, room


def repeat(session, private):
    seed = session["seed"]
    if private:
        require(live.journal(private, seed) == session, "private journal differs")
        frames = private / str(seed) / "frames"
    tones, effects = {}, {}
    decisions = experiences = receipts = 0
    with TemporaryDirectory() as work, ExitStack() as stack:
        for record in session["records"]:
            kind = record["kind"]
            if kind == "start":
                letter, arm = record["letter"], record["arm"]
                host = None
            if kind == "graph":
                host, inventory = run.connect(stack, Path(work) / f"{letter}-{arm}", seed, arm)
                require(inventory == record["initial"], "native inventory changed")
            if kind == "experience":
                computed = run.pretrain(host, record)
                require(all(record[k] == v for k, v in computed.items()), "pre-exposure changed")
                experiences += 1
            if kind == "proposal":
                if private:
                    key = record["before"]
                    if key not in tones:
                        tones[key] = room.tonic(frames, key, key)
                    require(tones[key] == record["tonic"], "changed tonic signal")
                if host:
                    proposal = live.stream(host, "propose", tonic=record["tonic"])
                    require(proposal == record["native"], "changed motor proposal")
                    decisions += 1
            if kind in ("idle", "physical"):
                if private:
                    pair = record["before"], record["after"]
                    if pair not in effects:
                        rgb = [room.desktop.read_rgb(frames, key) for key in pair]
                        effects[pair] = room.feedback(*rgb)
                    require(all(record[k] == v for k, v in effects[pair].items()), "changed effect")
                physical = record
            if kind == "receipt" and host:
                require(run.feedback(host, physical) == record["native"], "changed neural response")
                receipts += 1
            if kind == "end":
                stack.close()
    print(seed, "exact", experiences, "pre-exposures", decisions, "decisions", receipts,
          "feedback", len(tones), "distinct private pre-images", len(effects), "RGB pairs", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path)
    opt = parser.parse_args()
    saved = runner.load(run.ARCHIVE)
    analysis.summarize(saved)
    with ProcessPoolExecutor(max_workers=3, mp_context=get_context("spawn")) as workers:
        jobs = [workers.submit(repeat, session, opt.private) for session in saved["sessions"]]
        for job in jobs:
            job.result()


if __name__ == "__main__":
    main()
