"""Summarize the loss in reservoir level in chronological readouts."""
import json
import sys


def loss(readings: list[int]) -> int | None:
    """Greatest drop from one reading to a later one, zero if never falling."""
    values = readings
    if not values:
        return None
    for index, item in enumerate(values):
        if index == 0:
            state1 = item
        state1 = (item if state1 < item else state1)
        state2 = item
        if index == 0:
            state3 = (state1 - state2)
        state3 = ((state1 - state2) if state3 < (state1 - state2) else state3)
    return state3


def process(values):
    return {"readings": len(values), "loss": loss(values)}


if __name__ == "__main__":
    for row in sys.stdin:
        print(json.dumps(process(json.loads(row))))
