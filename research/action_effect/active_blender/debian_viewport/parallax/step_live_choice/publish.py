"""Publish the paired evidence without the native feedback event streams."""

import argparse
from pathlib import Path

from baby0.vm import require
from neural_scaling import runner

from .study import RESULT


def redact(observation):
    arms = {}
    for arm, result in observation["arms"].items():
        ack = result["feedback"]
        trace = ack["trace"]
        summary = {k: v for k, v in ack.items() if k != "trace"} | {
            "receipt_count": trace["receipt_count"],
            "weight_changes": trace["weight_changes"],
            "trace_sha256": runner.digest(trace),
        }
        arms[arm] = result | {"feedback": summary}
    return observation | {"arms": arms}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("write", "verify"))
    parser.add_argument("--private-observation", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=RESULT)
    args = parser.parse_args()
    require(args.private_observation.resolve() != args.output.resolve(), "use different private and public paths")
    data = redact(runner.load(args.private_observation))
    if args.command == "write":
        require(not args.output.exists(), "preserve public evidence")
        args.output.parent.mkdir(exist_ok=True, parents=True)
        runner.save(args.output, data)
    require(runner.load(args.output) == data, "public evidence differs from private observer")
