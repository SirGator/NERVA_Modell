"""Verify native effect-driven choice on the previously used endpoint frames."""

import argparse
from collections import Counter
import json
from pathlib import Path
from random import Random
from subprocess import PIPE, Popen

from baby0.state import fingerprint
from baby0.vm import require
from neural_scaling import runner
from action_effect.active_blender.debian_viewport.parallax import prospective_choice as study


BINARY = "04233c5c35362c558295142eed2cc7bd9dd1ac1221a5080b6408efce4a1dd3a9"
ARMS = ("learned", "swapped", "frozen")
ACTIVE = (0, 1)


def acquire(binary, bundle, cases, arm):
    stimuli = bundle["stimuli"]
    episodes = []
    for seed in range(11041, 11044):
        order = [(case, port) for case in cases for port in ACTIVE]
        Random(seed).shuffle(order)
        for case, port in order:
            episodes.append({"a": stimuli[case["a"]], "b": stimuli[case["b"]], "c": stimuli[case["c"][port]],
                             "motor": 1 - port if arm == "swapped" else port})
    require(len(episodes) == 24 and Counter(row["motor"] for row in episodes) == {0: 12, 1: 12},
            "unequal acquisition input or motor dose")
    with Popen([binary, "--prospective-motor"], stdin=PIPE, stdout=PIPE, text=True) as host:
        def request(name, **values):
            host.stdin.write(json.dumps({"op": name, **values}) + "\n")
            host.stdin.flush()
            reply = json.loads(host.stdout.readline())
            require(reply["op"] == name, reply.get("message", "unexpected native reply"))
            return reply

        init = request("init", ports=list(ACTIVE), control="frozen" if arm == "frozen" else "intact", training=episodes)
        primary, cuts = [], []
        for case in cases:
            prefix = {key: stimuli[case[key]] for key in "ab"}
            original = request("probe", **prefix)
            cut = request("probe", **prefix, cut=True)
            require(original["completed"] == cut["completed"] == 24, "probe changed authoritative sequence")
            require(all(original["proposal"][key] == cut["proposal"][key] for key in ("prepared_us", "route_spikes")),
                    "contact cut altered native preparation or prospective evidence")
            require(original["proposal"]["prepared_us"] == [20_000,20_000,None,None]
                    and cut["proposal"]["quorum_us"] == [38_000,38_000,None,None]
                    and cut["proposal"]["action"] == "wait", "changed symmetric preparation or terminal motor control")
            primary.append(original["proposal"])
            cuts.append(cut["proposal"])

        ack_case = cases[0]
        issued = request("propose", a=stimuli[ack_case["a"]], b=stimuli[ack_case["b"]])
        require(issued["completed"] == 24 and issued["proposal"] == primary[0], "proposal differs from its fixed prefix probe")
        action = issued["proposal"]["action"]
        c = ack_case["b"] if action == "wait" else ack_case["c"][action]
        ack = request("feedback", motor=action, c=stimuli[c])
        require(ack["completed"] == 25 and ack["motor"] == action and
                ack["trace"]["copies"] == ([] if action == "wait" else [[20_000, action]]),
                "recorded continuation did not isolate the authoritative motor copy")
        host.stdin.close()
        require(host.wait(timeout=60) == 0, "native process exited unexpectedly")
    rows = []
    for case, command, cut in zip(cases, primary, cuts, strict=True):
        expected = "wait" if arm == "frozen" else case["effective_port"] ^ (arm == "swapped")
        rows.append({**case, "expected": expected, "proposal": command, "cut": cut,
                     "exact": command["action"] == expected})
    return {"init": init, "rows": rows, "ack": ack, "recorded_effect": c != ack_case["b"],
            "correct": sum(row["exact"] for row in rows)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("archive", "binary", "output"):
        parser.add_argument(f"--{field}", type=Path, required=True)
    parser.add_argument("--verify-against", type=Path)
    options = parser.parse_args()
    pins = ((options.archive, study.SOURCE_SHA), (options.binary, BINARY))
    require(all(fingerprint(path) == digest for path, digest in pins) and not options.output.exists(),
            "unexpected study archive, native binary or existing result")
    dataset = runner.load(options.archive)
    cases = study.fixtures(dataset, "source")
    results = {arm: acquire(options.binary.resolve(), dataset, cases, arm) for arm in ARMS}
    budgets = {tuple(result["init"][key] for key in ("cells", "contacts", "regions")) for result in results.values()}
    require(len(budgets) == 1, "native control changed anatomical budget")
    for case, a, b in zip(cases, results["learned"]["rows"], results["swapped"]["rows"], strict=True):
        swapped = b["proposal"]["route_spikes"]
        require(a["proposal"]["route_spikes"] == [swapped[1], swapped[0], *swapped[2:]],
                "opaque mapping swap changed prospective counts outside its motor binding")
        require(a["effective_port"] == b["effective_port"] == case["effective_port"], "changed physical mapping")
    result = {"archive": study.SOURCE_SHA, "binary": BINARY, "family": "source", "arms": results,
              "gate": all(arm["correct"] == len(cases) for arm in results.values())}
    require(all(fingerprint(path) == digest for path, digest in pins), "study inputs changed during replay")
    if options.verify_against:
        require(runner.encode(result) == runner.encode(runner.load(options.verify_against)), "different prospective replay")
    runner.save(options.output, result)
    for arm, status in results.items():
        print(arm, status["correct"], len(status["rows"]), [(v["proposal"]["action"], v["proposal"]["route_spikes"])
              for v in status["rows"]], status["recorded_effect"], flush=True)


if __name__ == "__main__":
    main()
