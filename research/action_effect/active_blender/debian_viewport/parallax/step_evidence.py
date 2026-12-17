"""Compare local evidence policies on the existing physical step-size assay."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from baby0.state import fingerprint
from baby0.vm import require
from neural_scaling import runner

from . import step_forecast as study

ARMS = (("negative_on_absence", "intact"), ("confirm_only", "intact"), ("three_state", "intact"),
        ("three_state", "frozen"), ("three_state", "cut_receipt"))


def compare(binary, dataset, reference, confirmation=False):
    families = study.prepare(dataset, allow_observed_prefix_mismatch=confirmation)
    training = study.training_cases(dataset, families["source"])
    labels = families["heldout"]
    probes = [study.spec(row, dataset) for row in labels]
    apertures = study.anchors(labels, dataset)

    def run(arm):
        learning, control = arm
        no_c = [trace | {"c": None} for trace in probes] if arm == ("three_state", "intact") else []
        record = study.run_native(binary, "cohort", control, training, probes + no_c, evidence=learning)
        require(len(record["training"]) == len(training) and len(record["probes"]) == len(probes) + len(no_c),
                "incomplete evidence replay")
        return arm, record

    with ThreadPoolExecutor(max_workers=len(ARMS)) as workers:
        native = dict(workers.map(run, ARMS))
    budgets = {tuple(record[k] for k in ("cells", "contacts", "regions")) for record in native.values()}
    require(len(budgets) == 1, "evidence conditions use unequal budgets")
    (cells, contacts, regions), = budgets
    output = {}
    for (learning, control), record in native.items():
        rows, routes, changes = [], Counter(), Counter()
        primaries = record["probes"][:len(probes)]
        for label, probe in zip(labels, primaries, strict=True):
            aperture = apertures[study.pair_key(label)]
            result = study.read(probe["early"], label, dataset, aperture)
            observed = study.read(probe["late"], label, dataset, aperture)
            rows.append(label | {"result": result, "observed": observed, "cohort": probe["cohort_audit"]})
            routes.update(probe["cohort_audit"])
        for exposure in record["training"]:
            changes["changed_weights"] += exposure["weight_changes"]
            changes.update(exposure["local_evidence"])
        if not confirmation and (learning, control) == ("negative_on_absence", "intact"):
            heldout = reference["assays"]["cohort"]["rows"]
            require(all(r["result"] == h["result"] and
                        all(r["cohort"][key] == value for key, value in h["routing"].items())
                        for r, h in zip(rows, heldout, strict=True)), "matched legacy condition changed acquisition")
        if (learning, control) == ("three_state", "intact"):
            for primary, withheld in zip(primaries, record["probes"][len(probes):], strict=True):
                require(primary["forecast"] == withheld["forecast"] and
                        primary["early"] == withheld["early"] and not withheld["outcome"],
                        "forecast depended on the later image")
        scored = study.pairs(rows)
        multiple, total = routes["multi_route_carriers"], routes["active_carriers"]
        by_depth = {depth: sum(row["scene"] == depth and row["verdict"] == "larger" and
                               row.get("prefix_exact", True) for row in scored)
                    for depth in study.DEPTHS}
        output[f"{learning}/{control}"] = {"rows": rows, "pairs": scored, "by_depth": by_depth,
                                           "routing": dict(routes), "learning": dict(changes),
                                           "multi_route_fraction": multiple / total if total else None,
                                           "gate": min(by_depth.values()) >= 6 and 10 * multiple <= total,
                                           "native_sha256": runner.digest(record)}
        if confirmation:
            output[f"{learning}/{control}"]["observational_pairs"] = [row for row in scored if not row["prefix_exact"]]
    return {"inventory": {"cells": cells, "contacts": contacts, "regions": regions}, "arms": output}


def confirmation_corpus(original, new):
    require(len(new["triples"]) == 32 and all(r["family"] == "confirmation" for r in new["triples"]),
            "incomplete independent confirmation family")
    data = {"triples": [r for r in original["triples"] if r["family"] == "source"] +
                      [r | {"family": "heldout"} for r in new["triples"]]}
    for key in ("stimuli", "coarse", "panels"):
        require(not (set(original[key]) & set(new[key])), "confirmation reuses captured RGB")
        data[key] = original[key] | new[key]
    for key in ("stimuli", "coarse"):
        old, fresh = (study.forecast.picture_sets(corpus[key].values()) for corpus in (original, new))
        require(not (old[0] & fresh[0] or old[1] & fresh[1]), "confirmation reuses captured sensor codes")
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("archive", "binary", "reference", "output"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    parser.add_argument("--binary-sha256", required=True)
    parser.add_argument("--confirmation-archive", type=Path)
    parser.add_argument("--confirmation-sha256")
    parser.add_argument("--verify-against", type=Path)
    opts = parser.parse_args()
    old = runner.load(opts.reference)
    binary = opts.binary.resolve()
    require(len(opts.binary_sha256) == 64 and fingerprint(binary) == opts.binary_sha256 and
            fingerprint(opts.archive) == old["archive"] and not opts.output.exists(),
            "changed archive or binary, or result exists")
    dataset = runner.load(opts.archive)
    if opts.confirmation_archive:
        require(opts.confirmation_sha256 and fingerprint(opts.confirmation_archive) == opts.confirmation_sha256,
                "confirmation archive has a different signature")
        dataset = confirmation_corpus(dataset, runner.load(opts.confirmation_archive))
    else:
        require(not opts.confirmation_sha256, "choose the matching independent archive")
    results = compare(binary, dataset, old, opts.confirmation_archive is not None) | {
        "binary": opts.binary_sha256, "archive": old["archive"]}
    if opts.confirmation_archive:
        results["confirmation_archive"] = opts.confirmation_sha256
    if opts.verify_against:
        require(runner.encode(results) == runner.encode(runner.load(opts.verify_against)), "different evidence replay")
    runner.save(opts.output, results)
    for label, data in results["arms"].items():
        print(label, data["by_depth"], data["multi_route_fraction"], data["learning"], flush=True)


if __name__ == "__main__":
    main()
