"""Verify that prediction references preserve every recorded signed input carrier."""

from baby0.vm import require
from neural_scaling import runner

from ..affordance_policy import study as room
from . import study, supplement


def main():
    _, _, transitions = room.load_fixture()
    references = 0
    premature = []
    for path in (study.ARCHIVE, supplement.ARCHIVE):
        for history in runner.load(path)["histories"]:
            record = history["native"]
            for endpoint, trace in zip(history["endpoints"], record["reference"], strict=True):
                _, input_packets = transitions[endpoint["initial"], endpoint["physical_key"]]
                support = study.signed_addresses(input_packets)
                require(study.signed_addresses(trace["sensory"]) == support
                        and study.signed_addresses(trace["output"]) == support,
                        "sensor-only native reference lost signed carrier support")
                references += 1
            for control in study.CONTROLS:
                for endpoint, trace in zip(history["endpoints"], record[control], strict=True):
                    if trace["output"]:
                        premature.append({
                            "archive": path.name, "seed": history["seed"], "arm": history["arm"],
                            "input": endpoint["initial"][:9], "control": control,
                            "first_us": min(time for time, _ in trace["output"]),
                            "signed_addresses": len(study.signed_addresses(trace["output"])),
                        })
    print({"references": references, "unexpected_control_outputs": premature})


if __name__ == "__main__":
    main()
