"""One anonymous numeric instrument per process. No test cases or source code."""
import json
import sys


def measure(device, xs):
    if (not 1 <= len(xs) <= 6 or
            any(type(x) is not int or not -3 <= x <= 3 for x in xs)):
        raise ValueError("outside instrument bounds")
    # Each new amount is added to every open tray. Another tray starts now.
    trays, history = [], []
    for x in xs:
        trays.append(0)
        trays = [value + x for value in trays]
        history.extend(trays)
    values = trays if device < 2 else history
    ruler = range(-18, 19)
    low = next(k for k in ruler if k in values)
    high = next(k for k in reversed(ruler) if k in values)
    return (high, low, high, low, high - low)[device]


if __name__ == "__main__":
    device = int(sys.argv[1])
    for request in sys.stdin:
        print(measure(device, json.loads(request)), flush=True)
