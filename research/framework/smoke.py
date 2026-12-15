"""Small fixed journals captured from the pre-framework CPU executables."""

import json
import subprocess
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from neural_scaling import replay, runner
from neural_scaling.run_small import sanity

# Compare the entire JSON-lines stream, including responses to intermediate steps.
JOURNALS = {
    "morphogenesis": [
        dict(op="start", seed=117, layout="local", fast=False),
        dict(op="window", plastic=True, visual={"1016": 4, "18": 2}, motor=1),
        dict(op="window", plastic=False, visual={"1016": 4}),
        dict(op="inspect"),
        dict(op="extend"),
        dict(op="interrupt_return"),
        dict(op="topology"),
    ],
    "sensory_field": [
        dict(
            op="start",
            setup=dict(
                seed=777,
                width=3,
                height=2,
                compact=False,
                regulated=True,
                afferent_learning=True,
                wide=False,
                branches=True,
                drive=2.0,
            ),
        ),
        dict(
            op="step",
            stimulus=dict(changes=[[2, [255, 255, 255]], [4, [3, -120, 0]]], compact=[]),
            motor=1,
            plastic=True,
        ),
        dict(op="rest", consolidate=True),
        dict(op="inspect"),
        dict(op="extend"),
        dict(op="step", motor=1, plastic=False),
        dict(op="interrupt", descending=True),
        dict(op="inspect"),
    ],
}
EXPECTED = {
    "morphogenesis": "9ce69168e9177652731e57b69caa1c78e908aaa8a83faeef4e019c168b396b8b",
    "sensory_field": "ad43601b5ccaf93103c555ed4eacd9da26bf28b2a8f694c633900b700ff3945b",
}


def fingerprint(executable, requests):
    data = b"".join(json.dumps(item, sort_keys=True).encode() + b"\n" for item in requests)
    output = subprocess.run(
        [executable], input=data, stdout=subprocess.PIPE, check=True, timeout=60
    ).stdout
    if len(output.splitlines()) != len(requests):
        raise ValueError(f"{executable.name} incomplete journal")
    return sha256(output).hexdigest()


def main():
    for name, requests in JOURNALS.items():
        actual = fingerprint(runner.BIN.parent / name, requests)
        if actual != EXPECTED[name]:
            raise ValueError(f"{name} journal mismatch {actual}")
        print(name, actual)
    # Afferent state and the native checkpoint are both covered by the LR-0074 oracle.
    case = runner.load(runner.ROOT / "manifests/runs.json.gz")["small"]
    with TemporaryDirectory() as work:
        folder = Path(work) / "small"
        runner.stage(folder, case["manifest"]["specs"], 1)
        replay.confirm(folder, case["expected"])
        sanity(folder)
    print("LR-0074 checkpoint and gain OK")


if __name__ == "__main__":
    main()
