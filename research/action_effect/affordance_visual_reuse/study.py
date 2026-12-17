"""One-step appearance transfer after two complete, matched original-image exposure blocks."""

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from csv import DictReader
from itertools import islice, product
from pathlib import Path
from random import Random
from subprocess import PIPE, Popen
from tempfile import TemporaryDirectory
from time import monotonic

from baby0.vm import require
from ndm_desktop.model import exchange
from neural_scaling import runner
from temporal_access.study import checksum

from ..affordance_policy import study as base
from ..affordance_protection import study as protection
from ..affordance_transfer import capture as visual

HERE = Path(__file__).resolve().parent
LAB = HERE.parents[1]
OUT = HERE / "results"
ARCHIVE = OUT / "observations.json.gz"
SEEDS = range(95031, 95037)
LEARNERS = ("local_reserve", "standard")
CONTROLS = ("frozen", "copy_off", "uniform")
ARMS = (*LEARNERS, *CONTROLS)
APPEARANCES = ("original", "palette", "shift")
STAGES = ("before", "after")
BINARY_HASH = "b6665d83e8f2382bbbe882f06c9dbc45c46355d0b794aa0ce5f46b22b3f4830f"
CROSSWALK = visual.OUT / "states.csv"


def sources():
    files = (HERE / "PLAN.md", Path(__file__), Path(base.__file__), Path(protection.__file__),
             Path(visual.__file__), CROSSWALK, visual.ARCHIVE, base.CORPUS, base.STATE_TABLE)
    return {str(p.relative_to(LAB)): checksum(p) for p in files}


def fixtures():
    measured = {"original": base.load_fixture()}
    measured.update((view, visual.load_fixture(view)) for view in APPEARANCES[1:])
    start, tonic, transitions = measured["original"]
    with base.STATE_TABLE.open() as file:
        labels = {row["screen"]: row["state"] for row in DictReader(file)}
    require(set(labels) == set(tonic) and len(tonic) == 21, "incomplete original")
    mapped = {"original": {h: h for h in tonic}, "palette": {}, "shift": {}}
    with CROSSWALK.open() as file:
        for row in DictReader(file):
            view, origin = row["variant"], row["original"]
            require(view in APPEARANCES[1:] and labels[origin] == row["state"]
                    and origin not in mapped[view], "ambiguous external correspondence")
            mapped[view][origin] = row["screen"]
    for view in APPEARANCES[1:]:
        initial, codes, effects = measured[view]
        mapping = mapped[view]
        require(set(mapping) == set(tonic) and set(mapping.values()) == set(codes)
                and mapping[start] == initial and len(codes) == 21, "unequal view set")
        for (prior, key), (target, _) in transitions.items():
            require(effects[mapping[prior], key][0] == mapping[target],
                    "physical transition differed across appearances")
    return measured, mapped, labels


def schedule(seed, tonic):
    rows = list(islice(protection.nominal_schedule(seed, tonic), 168))
    require(len(rows) == 168 and all(phase == "original" for phase, *_ in rows),
            "exposure must be original")
    pairs = [(image, key) for _, image, key, _ in rows]
    require(set(pairs[:84]) == set(pairs[84:]) == set(product(tonic, base.ACTIONS)),
            "incomplete original coverage")
    return pairs


def uniform(seed, originals):
    rng = Random(seed ^ 0x6E34BA18)
    return {key: rng.choice(base.ACTIONS) for key in sorted(originals)}


def run_case(seed, arm, binary, measured, mapped):
    started = monotonic()
    _, original, transitions = measured["original"]
    images = sorted(original)
    mode = "local" if arm in LEARNERS else arm
    strategy = arm if arm in LEARNERS else "standard"
    with TemporaryDirectory(prefix="reader-visual-") as work, Popen(
        [binary], stdin=PIPE, stdout=PIPE, cwd=work
    ) as proc:
        def request(kind, **kwargs):
            if kind == "init":
                kwargs["effect_protection"] = strategy
            reply = exchange(proc, {"op": kind, **kwargs})
            require(reply.get("op") == kind, f"unexpected native reply: {reply}")
            return reply

        def probes(index):
            panel = {}
            for view in APPEARANCES:
                codes = measured[view][1]
                for origin in images:
                    image = mapped[view][origin]
                    response = request("probe", tonic=codes[image])
                    require(response["opportunity"] == index, "probe advanced the parent")
                    panel[image] = response
            require(len(panel) == 63, "duplicated image")
            return panel

        init, motor = base.native_policy(request, seed, mode)
        before = probes(1)
        exposures = []
        for n, (image, action) in enumerate(schedule(seed, original), 1):
            proposal, _ = motor.propose(original[image], n)
            if n == 1:
                require(proposal == {**before[image], "op": "propose"},
                        "probing changed native state before training")
            delivered = base.ACTIONS.index(action)
            target, pulses = transitions[image, action]
            reply = motor.feedback(delivered, pulses, n)
            exposures.append({
                "n": n, "image": image, "delivered": action, "target": target,
                "pulse_count": len(pulses), "proposed": protection.key_for(proposal["action"]),
                "changes": proposal["changes"], "observations": len(reply["observations"]),
                "proposal_digest": runner.digest(proposal), "receipt_digest": runner.digest(reply),
            })
        after = probes(169)
        proc.stdin.close()
        require(proc.wait(timeout=10) == 0, "native host did not terminate")
    print(seed, arm, "complete", round(monotonic() - started, 1), "s", flush=True)
    return {"seed": seed, "arm": arm, "init": init, "groups": motor.groups,
            "exposures": exposures, "before": before, "after": after}


def measure(binary):
    require(checksum(binary) == BINARY_HASH, "unexpected host binary")
    files = sources()
    measured, mapped, _ = fixtures()
    cases = list(product(SEEDS, ARMS[:-1]))
    histories = {}
    with ThreadPoolExecutor(max_workers=8) as pool:
        jobs = {pool.submit(run_case, s, m, binary, measured, mapped): (s, m) for s, m in cases}
        for job in as_completed(jobs):
            histories[jobs[job]] = job.result()
    require(files == sources() and checksum(binary) == BINARY_HASH, "inputs changed")
    return {"sources": files, "host": BINARY_HASH, "histories": [histories[c] for c in cases],
            "uniform": {str(s): uniform(s, measured["original"][1]) for s in SEEDS}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("record", "replay"))
    parser.add_argument("--binary", type=Path, required=True)
    args = parser.parse_args()
    require((args.command == "replay") == ARCHIVE.exists(), "preserve original histories")
    started = monotonic()
    bundle = measure(args.binary.resolve(strict=True))
    if args.command == "record":
        OUT.mkdir(exist_ok=True)
        runner.save(ARCHIVE, bundle)
    else:
        require(bundle == runner.load(ARCHIVE), "native replay changed")
    print(args.command, "complete", round(monotonic() - started, 1), "s")


if __name__ == "__main__":
    main()
