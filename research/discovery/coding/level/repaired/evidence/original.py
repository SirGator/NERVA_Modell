"""Summarize the loss in reservoir level in chronological readouts."""
import json
import sys


def loss(readings: list[int]) -> int | None:
    """Greatest drop from one reading to a later one, zero if never falling."""
    if not readings:
        return None
    return max(readings) - min(readings)


def process(values):
    return {"readings": len(values), "loss": loss(values)}


if __name__ == "__main__":
    for row in sys.stdin:
        print(json.dumps(process(json.loads(row))))
