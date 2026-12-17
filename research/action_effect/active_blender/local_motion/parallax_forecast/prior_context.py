"""Replay the previously evaluated step family with matched native context arms."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
from subprocess import run

from baby0.state import fingerprint
from baby0.vm import require
from neural_scaling import runner
from action_effect.active_blender.debian_viewport.parallax import step_forecast as study


ARMS = ("local", "collapsed", "permuted")
ARCHIVE = "b1440113927f1415bd127d84e9c075fc0fb2d5b7312c2179ee3fb5cb5b0b348f"
REFERENCE = "17221787f3c89d3cef4c7426e278bdef28f04076b66543908e88c5e42f0da926"
BINARY = "d91a16e98320659cf31ccb20b60ae6a0d359c1201d9db19ea2ca652f2af91984"


def native(binary, arm, exposures, probes):
    omitted = [probe | {"c": None} for probe in probes] if arm == "local" else []
    job = {"architecture": "cohort", "control": "intact", "evidence": "three_state",
           "context": arm, "training": exposures, "probes": probes + omitted}
    result = run([binary], input=json.dumps(job), capture_output=True, text=True, timeout=600)
    require(result.returncode == 0, f"{arm} failed in native replay: {result.stderr}")
    response = json.loads(result.stdout)
    require(response["context"] == arm and len(response["training"]) == len(exposures)
            and len(response["probes"]) == len(probes) + len(omitted), "wrong native response")
    return response


def coverage(rows):
    output = {}
    for magnitude in (2, 3):
        eligible = [r for r in rows if abs(study.PORTS[r["port2"]]) == magnitude]
        output[str(magnitude)] = {
            "trials": len(eligible),
            "both_panels": sum(all(sum(counts) > 0 for counts in r["result"]["counts"].values()) for r in eligible),
            "missing_panels": {panel: sum(not any(r["result"]["counts"][panel]) for r in eligible)
                               for panel in study.readout.PANELS},
            "usable": sum(r["result"]["fast_fraction_sum"] is not None for r in eligible),
        }
    return output


def summarize(bundle, rows, record, reference):
    apertures = study.anchors(rows, bundle)
    selected = record["probes"][:len(rows)]
    require(len(selected) == len(reference), "different reference probe sequence")
    series, routing, learning = [], Counter(), Counter()
    for row, trace, old in zip(rows, selected, reference, strict=True):
        require(all(row[key] == old[key] for key in ("a", "b", "c", "port1", "port2")), "changed probe order")
        require(all(spike["time_us"] < 28_000 for group in trace["early"].values() for spike in group),
                "forecast reached the fields after the blind window")
        aperture = apertures[study.pair_key(row)]
        actual = study.read(trace["late"], row, bundle, aperture)
        require(actual == old["observed"], "new mechanism changed observed physiology")
        field_activity = Counter(field["decision"] for field in trace["context_audit"] if any(field["received"]))
        series.append(row | {"result": study.read(trace["early"], row, bundle, aperture), "observed": actual,
                             "cohort": trace["cohort_audit"], "context_fields": {
                                 key: field_activity[key] for key in ("fast", "slow")
                             } | {"neutral": field_activity[None]}})
        routing.update(trace["cohort_audit"])
    for exposure in record["training"]:
        learning.update(exposure["local_evidence"])
    cases = study.pairs(series)
    by_depth = {depth: sum(row["scene"] == depth and row["verdict"] == "larger" for row in cases)
                for depth in study.DEPTHS}
    active = routing["active_carriers"]
    return {"by_depth": by_depth, "pairs": cases, "rows": series, "routing": dict(routing),
            "learning": dict(learning), "coverage": coverage(series), "native_sha256": runner.digest(record),
            "gate": min(by_depth.values()) >= 6 and active > 0 and 10 * routing["multi_route_carriers"] <= active}


def study_context(binary, bundle, baseline):
    families = study.prepare(bundle)
    rows = families["heldout"]
    probes = [study.spec(row, bundle) for row in rows]
    exposures = study.training_cases(bundle, families["source"])

    def evaluate(arm):
        return arm, native(binary, arm, exposures, probes)

    with ThreadPoolExecutor(max_workers=2) as workers:
        responses = dict(workers.map(evaluate, ARMS))
    budgets = {tuple(result[key] for key in ("cells", "contacts", "regions")) for result in responses.values()}
    require(len(budgets) == 1, "context controls changed anatomical budget")
    cells, contacts, regions = next(iter(budgets))
    local = responses["local"]["probes"]
    for visible, omitted in zip(local[:len(probes)], local[len(probes):], strict=True):
        require(all(visible[k] == omitted[k] for k in ("forecast", "early", "context_audit")) and
                not omitted["outcome"], "prognosis changed when the third frame was omitted")
    for other in ARMS[1:]:
        for key in ("training", "probes"):
            reference = responses["local"][key][:len(responses[other][key])]
            require(all(all(a[k] == b[k] for k in ("prefix", "prefix_fields", "context_audit", "outcome", "late"))
                        for a, b in zip(reference, responses[other][key], strict=True)),
                    "wiring control changed upstream sensory state or comparison")
    reports = {arm: summarize(bundle, rows, result, baseline["rows"]) for arm, result in responses.items()}
    return {"archive": ARCHIVE, "binary": BINARY, "reference": REFERENCE,
            "inventory": {"cells": cells, "contacts": contacts, "regions": regions},
            "training": len(exposures), "paired_probes": len(probes) // 2, "no_c_verified": len(probes),
            "arms": reports, "historical": {"by_depth": baseline["by_depth"], "routing": baseline["routing"],
                                              "coverage": coverage(baseline["rows"])}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("archive", "reference", "binary", "output"):
        parser.add_argument(f"--{field}", type=Path, required=True)
    parser.add_argument("--verify-against", type=Path)
    options = parser.parse_args()
    pins = ((options.archive, ARCHIVE), (options.reference, REFERENCE), (options.binary, BINARY))
    require(all(fingerprint(path) == digest for path, digest in pins) and not options.output.exists(),
            "unexpected study archive, native binary or existing output")
    original = runner.load(options.reference)
    require(original["archive"] == ARCHIVE, "historical comparison belongs to another archive")
    result = study_context(options.binary.resolve(), runner.load(options.archive), original["arms"]["three_state/intact"])
    require(all(fingerprint(path) == digest for path, digest in pins), "study inputs changed during replay")
    if options.verify_against:
        require(runner.encode(result) == runner.encode(runner.load(options.verify_against)), "different context replay")
    runner.save(options.output, result)
    for arm, report in result["arms"].items():
        print(arm, report["by_depth"], report["coverage"], report["routing"], report["gate"], flush=True)


if __name__ == "__main__":
    main()
