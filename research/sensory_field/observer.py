"""Previous competitive observer on the same nine choices, without new feedback."""
import argparse
import gzip
import json
from pathlib import Path

from generalization import native
from morphogenesis.observer import cosine
from .capture import TEST, KEYS
from .inputs import PAIRS
from .study import write


def compare(archive, output):
    bundle = json.loads(gzip.decompress(archive.read_bytes()))
    bursts = {(r["view"], r["key"]): r["burst"] for r in bundle["inputs"]}

    def codes(plastic):
        with native.process(native.BINARY, None, None) as send:
            for k in PAIRS:
                send("onset", input=bursts["base", k], threshold=.99, plastic=True)
            for v in ("zoom", "font"):
                for k in PAIRS:
                    send("onset", input=bursts["base", k], threshold=.75, plastic=plastic)
                    send("follow", input=bursts[v, k], plastic=plastic)
            return {key: send("probe", input=burst)["activation"] for key, burst in bursts.items()}

    rows = []
    raw = {key: [v.get(str(i), 0) for i in range(2048)] for key, v in bursts.items()}
    for name, response in (("channels", raw), ("initial", codes(False)), ("paired", codes(True))):
        for v in TEST:
            for k in KEYS:
                query = response[v, k]
                gap = cosine(query, response["base", k]) - max(
                    cosine(query, response["base", j]) for j in KEYS if k != j)
                rows.append(dict(arm=name, view=v, key=k, correct=int(gap > 1e-10), gap=round(gap, 8)))
    write(output, rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    compare(args.archive, args.output)
