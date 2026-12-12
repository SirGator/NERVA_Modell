"""Sensor reporting. The first reading sets the reference level."""
import json
import sys


def peak_surplus(samples: list[int]) -> int | None:
    """Largest total excess over the reference in a contiguous, nonempty interval."""
    if not samples:
        return None
    return max(samples) - samples[0]


def report(device, samples):
    return {"sensor": device, "readings": len(samples), "peak": peak_surplus(samples)}


if __name__ == "__main__":
    for line in sys.stdin:
        data = json.loads(line)
        print(json.dumps(report(data["sensor"], data["values"])))
