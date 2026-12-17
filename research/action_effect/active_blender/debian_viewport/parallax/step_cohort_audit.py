"""Check native cohort routes and the budget-matched swapped receipt control."""

import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from baby0.state import fingerprint
from baby0.vm import require
from neural_scaling import runner

from . import step_forecast as study


def measure(binary, dataset, worlds, alternate):
    training = study.training_cases(dataset, worlds["source"])
    labels = worlds["heldout"]
    probes = [study.spec(row, dataset) for row in labels]
    apertures = study.anchors(labels, dataset)

    def assess(architecture):
        record = study.run_native(binary, architecture, "intact", training, probes)
        rows = []
        by_port = defaultdict(Counter)
        for label, probe in zip(labels, record["probes"], strict=True):
            result = study.read(probe["early"], label, dataset, apertures[study.pair_key(label)])
            rows.append(label | {"result": result, "routing": probe["cohort_audit"]})
            by_port[label["port2"]].update(probe["cohort_audit"])
        routes = Counter()
        for row in by_port.values():
            routes.update(row)
        multiple = routes["multi_route_carriers"]
        carriers = routes["active_carriers"]
        require(multiple <= carriers, "carrier accounting is inconsistent")
        return architecture, {"inventory": {k: record[k] for k in ("cells", "contacts", "regions")},
                              "native_sha256": runner.digest(record), "rows": rows, "pairs": study.pairs(rows),
                              "by_port": dict(by_port), "total": dict(routes),
                              "multi_route_carrier_fraction": multiple / carriers if carriers else None,
                              "multi_route_boundary_passed": 10 * multiple <= carriers}

    with ThreadPoolExecutor(max_workers=2) as workers:
        return dict(workers.map(assess, ("cohort", alternate)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("archive", "binary", "reference", "output"):
        parser.add_argument(f"--{arg}", type=Path, required=True)
    parser.add_argument("--verify-against", type=Path)
    parser.add_argument("--confirm-only-sha256")
    args = parser.parse_args()
    ref = runner.load(args.reference)
    signature = args.confirm_only_sha256 or ref["binary"]
    require(len(signature) == 64 and fingerprint(args.archive) == ref["archive"] and
            fingerprint(args.binary) == signature,
            "capture or binary differs from the blind primary runs")
    binary = args.binary.resolve()
    dataset = runner.load(args.archive)
    alternate = "cohort_confirm_only" if args.confirm_only_sha256 else "cohort_permuted"
    assays = measure(binary, dataset, study.prepare(dataset), alternate)
    require(all(report["inventory"] == ref["inventory"] for report in assays.values()), "unequal cohort inventories")
    rows = [{k: v for k, v in row.items() if k != "routing"} for row in assays["cohort"]["rows"]]
    require(runner.encode(rows) == runner.encode(ref["controls"]["intact"]["early"]["rows"]),
            "primary forecasts diverge with diagnostic extraction")
    output = {"archive": ref["archive"], "binary": signature, "assays": assays}
    if args.verify_against:
        require(runner.encode(output) == runner.encode(runner.load(args.verify_against)), "different cohort audit replay")
    require(not args.output.exists(), "preserve previous measurement")
    runner.save(args.output, output)
    for architecture, report in assays.items():
        print(architecture, Counter(p["verdict"] for p in report["pairs"]), report["total"], flush=True)


if __name__ == "__main__":
    main()
