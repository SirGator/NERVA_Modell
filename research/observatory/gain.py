"""Fixed visual history, distributed readout, unchanged seven-channel decoder."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
import gzip
from itertools import product
import json
import os
from pathlib import Path
import tempfile

from . import journal, probes, scale

GAINS = {"original": 1.0, "half": 0.5, "normalized": 8 / 36, "eighth": 1 / 8}


def initial_contacts(header):
    """Count all core-to-motor edges, including those outside the display sample."""
    groups = header["groups"]
    routes = header["initial"]["routes"]
    if len(groups) != 11 or groups[9] != 7 or len(routes) != len(groups)**2:
        raise ValueError("expected eight core regions and seven navigation outputs")
    total = sum(routes[i * len(groups) + 9][0] for i in range(1, 9))
    per_key, extra = divmod(total, groups[9])
    # Equal-sized, disjoint pools are tested independently in distributed_io.rs.
    if extra or per_key == 0 or total > sum(groups[1:9]) - header["inhibitory"]:
        raise ValueError("inconsistent distributed motor pool")
    return per_key


def decisions(rows):
    result = Counter()
    keys = Counter()
    for r in rows:
        counts = r["motor"]
        maximum = max(counts)
        if len(counts) != 7 or maximum > 5 or min(counts) < 0:
            raise ValueError("outside the navigation profile")
        if maximum < 3:
            label = "weak"
        elif counts.count(maximum) > 1:
            label = "tied"
            result["at_ceiling"] += maximum == 5
        else:
            label = "decided"
            keys.update(r["keys"])
        if (label == "decided") != bool(r["keys"]):
            raise ValueError("decoder and motor counts disagree")
        result[label] += 1
    return dict(result, channels=len(keys), actions=keys)


def run(folder, novel, target, jobs, by_contacts=False):
    os.umask(0o077)
    target.mkdir()
    with tempfile.TemporaryDirectory() as temp:
        req, rows, meta = scale.paired_inputs(temp, folder, novel)
        cfg = meta["config"]
        if cfg["keyboard"] != "navigation" or cfg["resolution"] != 16 or not cfg["rgb"]:
            raise ValueError("expected 16x16 RGB and navigation")
        report = dict(binary=journal.fingerprint(probes.BINARY), observer=journal.fingerprint(),
                      journal=meta["journal_sha256"],
                      stimuli=[Path(p).stem for p in req["stimuli"]], horizon=req["horizon"], runs={})

        def one(seed, profile):
            tag = f"{seed}-{profile}"
            settings = dict(cfg, seed=seed, cells=256 if seed <= 44 else 4096,
                            distributed=True, verify=False)
            with journal.process(settings) as (header, _, _):
                contacts = initial_contacts(header)
            settings["motor_scale"] = 8 / contacts if by_contacts else GAINS[profile]
            details = probes.trial(target, tag, dict(req, settings=settings, regions=False), rows)
            if details["summary"][0]["synapses"] != header["initial"]["synapses"]:
                raise ValueError("observer and intervention disagree on initial size")
            details.update(contacts=contacts, motor_scale=settings["motor_scale"])
            with gzip.open(target / (tag + ".json.gz")) as file:
                records = json.load(file)
            details["readout"] = decisions(r for record in records for r in record["prefix"])
            for p, r in zip(details["summary"], records, strict=True):
                for key in ("motor", "keys"):
                    if p[key]["cut"]:
                        raise ValueError("a visual difference survived the sensory block")
                    p[key]["separated"] = sum(x > 0 for x in scale.margins(r["panel"]["intact"], key))
            return tag, details

        with ThreadPoolExecutor(max_workers=jobs) as pool:
            profiles = ["contacts"] if by_contacts else GAINS
            tasks = [pool.submit(one, *params) for params in product(range(42, 48), profiles)]
            for future in as_completed(tasks):
                key, trial = future.result()
                report["runs"][key] = trial
                journal.store(target / "report.json", report)
                print(key, trial["readout"], flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("novel", type=Path)
    parser.add_argument("target", type=Path)
    parser.add_argument("--jobs", type=int, default=3)
    parser.add_argument("--by-contacts", action="store_true",
                        help="additional control with 8 divided by measured initial sources per key")
    args = parser.parse_args()
    run(args.folder, args.novel, args.target, args.jobs, args.by_contacts)
