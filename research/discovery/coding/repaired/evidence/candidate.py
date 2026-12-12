"""Sensor reporting. The first reading sets the reference level."""
import json
import sys


def peak_surplus(samples: list[int]) -> int | None:
    """Largest total excess over the reference in a contiguous, nonempty interval."""
    values = samples
    if not values:
        return None
    for index, item in enumerate(values):
        state1 = item
        if index == 0:
            first2 = item
        state2 = first2
        if index == 0:
            state3 = 0
        state3 = ((state1 - state2) + (state3 if 0 < state3 else 0))
        if index == 0:
            state4 = state3
        state4 = (state3 if state4 < state3 else state4)
    return state4


def report(device, samples):
    return {"sensor": device, "readings": len(samples), "peak": peak_surplus(samples)}


if __name__ == "__main__":
    for line in sys.stdin:
        data = json.loads(line)
        print(json.dumps(report(data["sensor"], data["values"])))
