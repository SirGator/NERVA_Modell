"""Compare simultaneous and serial arrivals for the same native motion graph."""

import argparse
from collections import Counter
from pathlib import Path

from baby0.state import fingerprint
from baby0.vm import require
from neural_scaling import runner

from . import readout as study

RELAYS = ("legacy", "simultaneous", "serial")
BINARY = "89492da904f4003a440dcdbda2a8c0f6434bc6df11a51681b964706f7dd634a7"


def transmission(records):
    totals = Counter()
    for r in records["trials"]:
        for field in ("fast", "slow"):
            output = Counter((s["x"], s["y"], s["direction"]) for s in r[field])
            for f in r["pool_audit"][field]:
                inputs = f["excitatory_arrivals"]
                spikes = output[f["x"], f["y"], f["direction"]]
                totals["inputs"] += inputs
                totals["spikes"] += spikes
                totals["fields_with_inputs"] += inputs > 0
                totals["all_inputs_retained"] += inputs > 0 and inputs == spikes
                totals["peak_excitatory_batch"] = max(totals["peak_excitatory_batch"],
                                                      f["peak_excitatory_batch"])
    return dict(totals)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", type=Path, required=True)
    parser.add_argument("--archive", default=study.ARCHIVE, type=Path)
    parser.add_argument("--archive-sha256", default=study.OBSERVATIONS)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--verify-against", type=Path)
    opts = parser.parse_args()
    binary = opts.binary.resolve()
    archive = opts.archive_sha256
    require(len(archive) == 64 and fingerprint(binary) == BINARY and fingerprint(opts.archive) == archive,
            "changed circuit or physical observations")
    dataset = runner.load(opts.archive)
    cases = [(session, row) for session in dataset["sessions"] for row in session["rows"]]
    inputs = [[session["scene"], session["condition"], row["step"]] for session, row in cases]
    assays, reference = {}, None
    for relay in RELAYS:
        native = study.measure(binary, cases, dataset, None if relay == "legacy" else relay)
        report = study.audit(cases, dataset, native)
        pure = [{key: row[key] for key in study.UPSTREAM} for row in native["intact"]["trials"]]
        if reference is None:
            reference = pure
        require(pure == reference, "transport altered upstream motion or pixel reception")
        assays[relay] = {"native": runner.digest({"cases": inputs, "outputs": native}),
                         "report": report,
                         "transmission": transmission(native["intact"]) if relay != "legacy" else None}
    inventories = [entry["report"]["inventory"] for entry in assays.values()]
    require(all(inventory == inventories[0] for inventory in inventories), "different anatomical budget")
    require(assays["simultaneous"]["transmission"]["inputs"] == assays["serial"]["transmission"]["inputs"],
            "delay change modified the number of received contacts")
    output = {"binary": BINARY, "observations": archive, "relays": assays}
    if "triples" in dataset:
        measured_steps = {(t["scene"], t["steps"][1]) for t in dataset["triples"]}
        for relay in assays.values():
            recorded = [row for row in relay["report"]["motions"] if (row["scene"], row["step"]) in measured_steps]
            require(len(recorded) == len(measured_steps), "missing third-image field reference")
            relay["third_image_reference"] = {"matched": len(recorded),
                                              "correct": sum(r["status"]["fields"] == "correct" for r in recorded)}
    require(fingerprint(binary) == BINARY and fingerprint(opts.archive) == archive,
            "changed input during measurement")
    if opts.verify_against:
        require(runner.encode(output) == runner.encode(runner.load(opts.verify_against)), "different graded replay")
    require(not opts.output.exists(), "preserve previous measurement")
    runner.save(opts.output, output)
    for relay, assay in assays.items():
        print(relay, assay["report"]["groups"], assay["transmission"], flush=True)


if __name__ == "__main__":
    main()
