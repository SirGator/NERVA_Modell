"""Technical checks without fitting or decoding."""

import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from link_learning.schedule import request
from link_learning.study import BIN
from neural_scaling import runner as lab
from temporal_access.study import checksum


def pilot(path):
    lab.BIN = BIN
    job, _ = request(83000, 8300, "learn")
    original, cost = lab.execute(job)
    print(cost, flush=True)
    lab.BIN = BIN.with_name("timing_links")

    def trial(stage):
        policy, spread = stage
        out, resources = lab.execute(
            {"job": job, "policy": policy, "spread": spread, "src": original["src"]}
        )
        print(stage, resources, flush=True)
        return dict(
            policy=policy,
            spread=spread,
            output=lab.digest(out),
            reference=lab.digest(out["reference"]),
            adjustments=sum(out["adjustments"]),
            **resources,
        )

    with ThreadPoolExecutor(4) as pool:
        data = list(
            pool.map(trial, [("fixed", 0), ("fixed", 300), ("ledger", 300), ("adaptive", 300)])
        )
    lab.save(
        path,
        {
            "original": lab.digest(original),
            "cost": cost,
            "original_binary": checksum(BIN),
            "binary": checksum(lab.BIN),
            "data": data,
        },
    )
    if (
        data[0]["reference"] != lab.digest(original)
        or data[1]["reference"] != data[2]["reference"]
        or not data[-1]["adjustments"]
    ):
        raise ValueError("pilot mismatch")


if __name__ == "__main__":
    pilot(Path(sys.argv[1]))
