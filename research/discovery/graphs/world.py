"""A separate process. Send tokens across individual links for n ticks."""
import json
import sys


def observe(data, port):
    labels = data["nodes"]
    inbox = {x: set() for x in labels}
    for _ in labels:
        last = {key: items.copy() for key, items in inbox.items()}
        for sender, receiver in data["edges"]:
            inbox[receiver].add(sender)
            inbox[receiver].update(last[sender])
    if port == 0:
        return sorted([x, y] for y in labels for x in inbox[y])
    if port == 1:
        return sorted(set(data["left"]) | {y for y in labels if inbox[y].intersection(data["left"])})
    if port == 2:
        out = set(data["right"])
        for x in data["right"]:
            out.update(inbox[x])
        return sorted(out)
    raise ValueError("unknown port")


if __name__ == "__main__":
    for raw in sys.stdin:
        print(json.dumps(observe(json.loads(raw), int(sys.argv[1]))), flush=True)
