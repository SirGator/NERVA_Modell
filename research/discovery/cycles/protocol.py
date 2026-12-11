"""Small line-based processes. Each request gets exactly one response."""
from contextlib import contextmanager
import json
from pathlib import Path
import subprocess

ROWS = 12
CHECKPOINTS = (1, 2, 4, 8, 12)
PERIODS = range(1, 7)
POSITIONS = [[i] for i in range(ROWS)]
BACKEND = Path(__file__).resolve().parents[2] / "target/release/examples/cycle_memory"


@contextmanager
def endpoint(command):
    with subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          text=True) as proc:
        def query(request):
            print(json.dumps(request), file=proc.stdin, flush=True)
            answer = proc.stdout.readline()
            if not answer:
                raise RuntimeError(f"{command[0]} exited without an answer")
            return json.loads(answer)

        try:
            yield query
        finally:
            proc.stdin.close()
        if proc.wait():
            raise RuntimeError(f"{command[0]} failed")


def cues(order=range(ROWS)):
    return [list(order[j::p]) for p in PERIODS for j in range(p)]


def decode(winners):
    """Shortest compatible period, abstaining if a phase is still ambiguous."""
    if len(winners) != sum(PERIODS):
        raise ValueError("incomplete readout")
    offset = 0
    for p in PERIODS:
        phases = winners[offset:offset + p]
        if all(phases):
            return [phase[0] for phase in phases] if all(len(phase) == 1 for phase in phases) else None
        offset += p
    return None


def pack(values):
    if any(type(x) is not int or not 0 <= x < 16 for x in values):
        raise ValueError("expected four-bit values")
    return "".join(format(x, "x") for x in values)


def unpack(text):
    return [int(ch, 16) for ch in text]


def store(weights):
    levels = sorted(set(weights))
    return dict(levels=levels, cells=pack([levels.index(w) for w in weights]))


def reload(network):
    return [network["levels"][i] for i in unpack(network["cells"])]
