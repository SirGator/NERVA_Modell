"""Reproduce the matched motor readouts on the previously used source captures."""

import argparse
from pathlib import Path

from action_effect.active_blender.debian_viewport.parallax import prospective_choice as study
from baby0.state import fingerprint
from baby0.vm import require
from neural_scaling import runner


BINARY = "ae81efe346cf7a22485bb1517fa4fa1659dec7d879ea952a6057b25704b39a08"
READOUTS = ("balanced", "or")


def verify(results):
    models = [record["arms"] for record in results.values()]
    inventories = {
        tuple(arm["init"][field] for field in ("cells", "contacts", "regions"))
        for model in models for arm in model.values()
    }
    require(len(inventories) == 1, "readout or control changed the anatomical budget")
    balanced, sham = models
    for arm, observed in balanced.items():
        original = sham[arm]
        for field in ("training_observations", "training_changes"):
            require(observed["init"][field] == original["init"][field],
                    "readout changed acquisition")
        for pair, reference in zip(observed["cases"], original["cases"], strict=True):
            proposal, control = pair["intact"], reference["intact"]
            require(pair["physical"] == reference["physical"] and
                    proposal["route_spikes"] == control["route_spikes"] and
                    proposal["prepared_us"] == control["prepared_us"],
                    "readout changed preparation or forecast")
            for port, (on, off) in enumerate(zip(
                    proposal["readiness_input"], control["readiness_input"], strict=True)):
                require(on["excitatory_arrivals"] == off["excitatory_arrivals"] ==
                        proposal["route_spikes"][port] and off["inhibitory_arrivals"] == 0 and
                        on["inhibitory_arrivals"] ==
                        sum(proposal["route_spikes"]) - proposal["route_spikes"][port],
                        "arrival receipts do not match the paired wiring")
            require(all(case["cut"]["action"] == "wait" and
                        not any(value for row in case["cut"]["readiness_input"]
                                for value in row.values()) for case in (pair, reference)),
                    "a downstream arrival survived the isolated forecast contact cut")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("source", "confirmation", "binary", "output"):
        parser.add_argument(f"--{field}", type=Path, required=True)
    parser.add_argument("--verify-against", type=Path)
    options = parser.parse_args()
    pins = ((options.source, study.SOURCE_SHA), (options.confirmation, study.CONFIRMATION_SHA),
            (options.binary, BINARY))
    require(not options.output.exists() and
            all(fingerprint(path) == digest for path, digest in pins),
            "unexpected archive, binary, or existing output")
    source, confirmation = runner.load(options.source), runner.load(options.confirmation)
    training, _, labels, _ = study.prepare(source, confirmation)
    probes = [{key: source["stimuli"][row[key]] for key in ("a", "b")} for row in labels]
    results = {
        readout: study.acquire(options.binary.resolve(), training, probes, labels, source, readout)
        for readout in READOUTS
    }
    verify(results)
    result = {"source": study.SOURCE_SHA, "confirmation_verified_only": study.CONFIRMATION_SHA,
              "binary": BINARY, "family": "source", "readouts": results}
    require(all(fingerprint(path) == digest for path, digest in pins), "inputs changed during replay")
    if options.verify_against:
        require(runner.encode(result) == runner.encode(runner.load(options.verify_against)),
                "replay differs from the recorded results")
    runner.save(options.output, result)
    for readout, records in results.items():
        print(readout, records["paired_matches"], flush=True)


if __name__ == "__main__":
    main()
