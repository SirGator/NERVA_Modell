"""Inject matched sensor packets into frozen, unacknowledged historical states."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from multiprocessing import get_context
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory

from baby0.state import fingerprint
from baby0.vm import require
from baby1_action_copy import study
from baby1_copy.paired_debian import capture, relay
from baby1_copy.sensory_effect.analysis import spike_hash
from baby1_copy.sensory_effect.capture import PAIRED
from context_desktop_loop import study as desktop
from ndm_desktop import model
from neural_scaling import runner

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[1]
SIGNALS = HERE.parent / "sensory_effect/results/observations.json.gz"
ORIGINAL = HERE.parent / "paired_debian/relay_results/observations.json.gz"
BINARY = LAB / "target/release/examples/baby1_transport"
DOSES = ("early", "merged", "late")
STAGES = ("sensor", "relay", "receiver", "inhibition", "association", "motor", "effect")
FIRST = (0, 384, 768, 1152, 1248, 1504, 1567)
LAST = (384, 768, 1152, 1248, 1504, 1539, 1951)
NOISE = {"clean": 1, "j8": 8, "j40": 8, "common": 2}


def sources():
    return {str(p.relative_to(LAB)): fingerprint(p) for p in (SIGNALS, ORIGINAL, PAIRED, HERE / "PLAN.md")}


def panel():
    signals = runner.load(SIGNALS)["paired"]
    scenes = runner.load(PAIRED)["records"]
    index = {(r["tile"], r["pointer"], r["action"]): r for r in scenes}
    old = runner.load(ORIGINAL)["records"]
    require([(r["seed"], r["tile"], r["pointer"]) for r in old] == relay.design(),
            "wrong historical panel")
    for record in old:
        codes = {}
        for action in capture.ACTIONS:
            row = index[record["tile"], record["pointer"], action]
            require((row["before"], row["after"]) ==
                    (record["prior_rgb"], record["responses"][action]["image"]), "wrong image")
            codes[action] = signals[runner.digest([row["before"], row["after"]])][1]["actual"]
        yield record, codes


def offsets(noise, repeat, rng):
    if noise == "clean":
        return [0] * 3
    if noise == "common":
        return [(-40, 40)[repeat]] * 3
    radius = int(noise[1:])
    return [rng.randint(-radius, radius) for _ in range(3)]


def schedule(codes, seed):
    a, b = [codes[k]["residual_8"] for k in ("a", "b")]
    require(a == [[1175, 342], [1248, 344]] and
            b == [[1129, 342], [1217, 344], [2329, 342]] and not codes["wait"]["residual_8"],
            "not the measured pulse pair")
    rng = Random(seed)
    for noise, n in NOISE.items():
        for rep, action in product(range(n), ("a", "b")):
            jitter = offsets(noise, rep, rng)
            times = codes[action]["residual_8"][:2] + [b[2]]
            for dose in DOSES:
                count = 3 if dose == "late" else 2
                pulses = [[t + jitter[i], cell, 2.25 if i == 0 and dose == "merged" else 1.125]
                          for i, (t, cell) in enumerate(times[:count])]
                yield {"noise": noise, "rep": rep, "action": action, "dose": dose,
                       "pulses": sorted(pulses)}


def regions(response):
    return {name: [[t, i] for t, i in response["spikes"] if low <= i < high]
            for name, low, high in zip(STAGES, FIRST, LAST, strict=True)}


def quorum(motor):
    recruited = [set() for _ in range(7)]
    times = [None] * 7
    for t, i in motor:
        if i >= 1532:
            continue
        group = (i - 1504) // 4
        recruited[group].add(i)
        if times[group] is None and len(recruited[group]) >= 2:
            times[group] = t
    return times


def check_ref(record, replies):
    require(set(replies) == set(capture.ACTIONS), "missing original replay")
    for action, reply in replies.items():
        old = record["responses"][action]["result"]
        parts = regions(reply)
        for stage, spikes in parts.items():
            require(relay.code(old, stage, False) == len(spikes)
                    and relay.code(old, stage, True) == spike_hash(spikes),
                    f"historical {stage} mismatch")
        require(quorum(parts["motor"]) == old["quorum_us"], "motor mismatch")


def measure(source, index, record, codes):
    seed, tile, pointer = (record[k] for k in ("seed", "tile", "pointer"))
    model.BIN = BINARY.resolve(strict=True)
    with TemporaryDirectory() as work:
        root = Path(work)
        cut = root / "start.ndm"
        frames = source / capture.name(tile, pointer, "wait") / "frames"
        rgb = desktop.read_rgb(frames, record["prior_rgb"])
        with study.organism(root / "original", seed, "frozen") as host:
            require(host.step(rgb) == record["started"], "different initial response")
            require(host.save(cut) == record["state"], "different frozen state")
        with model.connected(root, [cut]) as host:
            legacy = {
                k: model.exchange(host.proc, [[t, i, 1.125] for t, i in data["contrast_1"]])
                for k, data in codes.items()
            }
            check_ref(record, legacy)
            wait = model.exchange(host.proc, [])
            noise_seed = 92700 + index
            trials = [{**slot, "reply": model.exchange(host.proc, slot["pulses"])}
                      for slot in schedule(codes, noise_seed)]
    return {"seed": seed, "tile": tile, "pointer": pointer, "noise_seed": noise_seed,
            "state": record["state"], "legacy": legacy, "wait": wait, "trials": trials}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", required=True, type=Path)
    parser.add_argument("--output", type=Path, default=HERE / "results")
    parser.add_argument("--workers", type=int, default=3, choices=range(1, 5))
    args = parser.parse_args()
    args.output.mkdir(parents=True)
    source = sources()
    build = [fingerprint(p) for p in (study.binary("frozen"), BINARY)]
    with ProcessPoolExecutor(max_workers=args.workers, mp_context=get_context("spawn")) as pool:
        jobs = [pool.submit(measure, args.private, i, r, c) for i, (r, c) in enumerate(panel())]
        results = [job.result() for job in jobs]
    require(build == [fingerprint(p) for p in (study.binary("frozen"), BINARY)], "changed binary")
    runner.save(args.output / "observations.json.gz",
                {"sources": source, "binaries": build, "records": results})
    print(len(results), "exact initial states,", sum(len(r["trials"]) for r in results), "probes")


if __name__ == "__main__":
    main()
