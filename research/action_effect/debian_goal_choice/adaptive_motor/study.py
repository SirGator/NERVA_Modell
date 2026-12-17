"""Paired physical feedback replay through one native contextual motor circuit."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from itertools import product
from pathlib import Path
from random import Random
from subprocess import PIPE, Popen
from tempfile import TemporaryDirectory

from baby0.vm import require
from ndm_desktop.model import exchange
from neural_scaling import runner
from temporal_access.study import checksum

from ..intrinsic_native import study as driver


HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
ARCHIVE = RESULTS / "observations.json.gz"
BINARY = HERE.parents[2] / "target/release/nerva-contextual-motor"
CORPUS = HERE.parent / "saturation/results/observations.json.gz"
DETAILS = HERE.parent / "saturation_detail/results/observations.json.gz"
SEEDS = range(94051, 94063)
MODES = ("local", "frozen", "copy_off", "legacy", "late")
CONTEXTS = ("a", "b")
BACKGROUNDS = ("pattern", "light")
BLOCKS = 9
OPPOSITE = {"a": "b", "b": "a"}


def stimuli():
    originals = runner.load(CORPUS)["data"]["records"]
    packets = {tuple(r["pair"]): r["calibrated_8"] for r in runner.load(DETAILS)["audit"]["pairs"]}
    stimuli = {}
    tonic = {}
    for row in originals:
        condition = row["scene"], row["context"], row["action"]
        data = (row["pulses"]["before"]["contrast_1"], packets[row["before"], row["after"]])
        require(stimuli.setdefault(condition, data) == data, "archived repeated pulses differed")
        require(tonic.setdefault(condition[:2], data[0]) == data[0], "pre-action sensor code under action changed")
    return stimuli, tonic


def audit_proposal(row, groups):
    votes = {}
    for key, ports in groups.items():
        seen = set()
        votes[key] = None
        for time, port in row["spikes"]:
            if port in ports:
                seen.add(port)
                if len(seen) == 6:
                    votes[key] = time
                    break
    found = sorted((value, key) for key, value in votes.items() if value is not None)
    action = "wait" if len(found) == 0 or (len(found) == 2 and found[1][0] - found[0][0] < 390) else found[0][1]
    require(row["quorum_us"] == votes and row["action"] == action, "unsupported native decision")


def measure(case, data, tonic):
    seed, mode = case
    groups = driver.binding(seed, "intrinsic")
    rng = Random(seed ^ 0xA488C0)
    with TemporaryDirectory(prefix="nerva-motor-replay-") as temp, Popen([BINARY], stdin=PIPE, stdout=PIPE, cwd=temp) as proc:
        def request(kind, **kwargs):
            reply = exchange(proc, {"op": kind, **kwargs})
            require(reply["op"] == kind, f"unexpected {kind} reply: {reply}")
            return reply

        def probe(scene, context):
            reply = request("probe", tonic=tonic[scene, context])
            audit_proposal(reply, groups)
            return {"scene": scene, "context": context, **reply}

        init = request("init", seed=seed, mode=mode, motor_groups=groups)
        pre = [probe(scene, context) for scene, context in product(BACKGROUNDS, CONTEXTS)]
        acquisition = []
        for block in range(1, BLOCKS + 1):
            for context, action in rng.sample(list(product(CONTEXTS, repeat=2)), 4):
                tonic_pulses, effect = data["pattern", context, action]
                proposed = request("propose", tonic=tonic_pulses)
                audit_proposal(proposed, groups)
                receipt = request("feedback", motor=action, pulses=effect)
                require(receipt["motor"] == action and receipt["opportunity"] == proposed["opportunity"], "lost actuation")
                require(len(receipt["motor_copy"]) == (0 if mode == "copy_off" else 1), "unexpected native copy")
                acquisition.append({"block": block, "context": context, "physical_action": action, "proposal": proposed, "receipt": receipt})
        post = [probe(scene, context) for scene, context in product(BACKGROUNDS, CONTEXTS)]
        require(post == [probe(scene, context) for scene, context in product(BACKGROUNDS, CONTEXTS)], "read-only probes mutated the parent")
        proc.stdin.close()
        require(proc.wait(timeout=10) == 0, "native model did not exit cleanly")
    return {"seed": seed, "mode": mode, "init": init, "pre": pre, "post": post, "acquisition": acquisition}


def record():
    data, tonic = stimuli()
    files = (BINARY, CORPUS, DETAILS, Path(__file__), HERE / "PLAN.md", *(HERE / "src").glob("*.rs"))
    hashes = {p.name: checksum(p) for p in files}
    with ThreadPoolExecutor(max_workers=4) as pool:
        histories = list(pool.map(lambda case: measure(case, data, tonic), product(SEEDS, MODES)))
    require(hashes == {p.name: checksum(p) for p in files}, "experiment inputs changed")
    return {"hashes": hashes, "histories": histories}


def summary(bundle):
    counts = Counter()
    for run in bundle["histories"]:
        mode = run["mode"]
        require(len(run["acquisition"]) == 4 * BLOCKS, "missing experience")
        require(mode not in ("frozen", "copy_off") or not any(r["proposal"]["changes"] for r in run["acquisition"]), "weight drift without local experience")
        for phase in ("pre", "post"):
            for trial in run[phase]:
                key = mode, phase, trial["scene"], trial["context"]
                action = trial["action"]
                counts[*key, "useful"] += action == OPPOSITE[trial["context"]]
                counts[*key, "ineffective"] += action == trial["context"]
                counts[*key, "wait"] += action == "wait"
                counts[*key, "brake_own"] += trial["brakes"][trial["context"]] > 0
                counts[*key, "brake_other"] += trial["brakes"][OPPOSITE[trial["context"]]] > 0
        for trial in run["acquisition"]:
            useful = trial["physical_action"] == OPPOSITE[trial["context"]]
            effect = bool(trial["receipt"]["observations"])
            counts[mode, "delivery", "pattern", "both", "true_effect"] += useful and effect
            counts[mode, "delivery", "pattern", "both", "false_effect"] += not useful and effect
    def correct(mode, scene):
        return sum(counts[mode, "post", scene, context, "useful"] for context in CONTEXTS)
    def gate(scene):
        score = correct("local", scene)
        return (score >= 18 and all(counts["local", "post", scene, c, "useful"] >= 8 for c in CONTEXTS) and
                all(score >= correct(mode, scene) + 6 for mode in ("frozen", "copy_off")))
    return {"passed": gate("pattern"), "heldout_passed": gate("light"), "histories":len(bundle["histories"]), "rows": [
        {"mode": m, "phase": p, "scene": s, "context": c, "measure": k, "count": v}
        for (m, p, s, c, k), v in sorted(counts.items())
    ]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("record", "replay", "verify"))
    mode = parser.parse_args().mode
    if mode == "record":
        RESULTS.mkdir(exist_ok=True)
        require(not ARCHIVE.exists(), "record would replace an earlier result")
        bundle = record()
        result = summary(bundle)
        runner.save(ARCHIVE, bundle)
        runner.save(RESULTS / "summary.json", result)
    else:
        bundle = runner.load(ARCHIVE)
        result = summary(bundle)
        require(result == runner.load(RESULTS / "summary.json"), "summary differs")
        if mode == "replay":
            require(record() == bundle, "continuous history differs on replay")
    print(f"{result['histories']} histories, Pattern gate {result['passed']}, Light transfer gate {result['heldout_passed']}")


if __name__ == "__main__":
    main()
