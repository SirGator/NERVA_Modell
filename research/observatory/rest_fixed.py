"""Exploratory plastic vs frozen replay on the selected scale and constant input history."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from itertools import product
import json
from pathlib import Path

from . import journal, rest_test, silence


def compare(source, report):
    selection = rest_test.calibration(report)
    meta = journal.validated(source)
    if (selection["checked_runs"] != len(silence.SEEDS)*len(silence.MASSES)
            or selection["journal"] != meta["journal_sha256"] or selection["binary"] != meta["binary"]
            or meta["binary"] != journal.fingerprint() or meta["config"] != rest_test.paced_test.CONFIG
            or meta["parent"] or meta["observations"] != 96):
        raise ValueError("use the full original calibration archive, input journal and model")
    mass = selection["selected"]

    def trial(case):
        seed, plastic = case
        settings = dict(meta["config"], motor_scale=mass/102, seed=seed, plastic=plastic,
                        verify=False, bare=True)
        with journal.process(settings) as (_, query, _):
            rows = [dict(keys=r["keys"], motor=r["motor"]) for _, r in
                    journal.replay(source, query, substitute=True)]
        if plastic:
            reference = json.loads((report.parent/f"{seed}-{mass}.json").read_text())
            if rows != reference["rows"]:
                raise ValueError("selected trajectory failed to reproduce")
        return dict(seed=seed, plastic=plastic, blocks=silence.blocks(rows),
                    **rest_test.block(rows), rows=rows)

    with ThreadPoolExecutor(max_workers=6) as pool:
        return dict(calibration=selection, trials=list(pool.map(trial, product(silence.SEEDS, (True, False)))))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--report", type=Path, required=True)
    print(json.dumps(compare(**vars(parser.parse_args())), indent=2, allow_nan=False))
