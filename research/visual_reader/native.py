"""Bounded integer output learned on CPU. The Rust process receives pixels and hidden states."""

import argparse
from contextlib import contextmanager
from pathlib import Path
import struct
import subprocess
import numpy as np
import torch
from .image import ALPHABET, HEIGHT, check, decode, read, write
from .temporal import Temporal, WIDTH, collapse, events

GAIN = 512
SCALE = 4096
MAXIMUM = 16384


def model(folder):
    fit = read(folder / "fit.json")
    check(fit["alphabet"] == ALPHABET, "unknown alphabet")
    net = Temporal(fit.get("signals", "both"))
    net.load_state_dict(torch.load(folder / "best.pt", map_location="cpu", weights_only=True))
    return net.eval()


def projection(net):
    cell = net.motor
    weights = np.rint(cell.weight.detach().numpy().astype(np.float64) * SCALE).astype(np.int64)
    bias = np.rint(cell.bias.detach().numpy().astype(np.float64) * SCALE * GAIN).astype(np.int64)
    bound = int((abs(weights).sum(axis=1) * MAXIMUM + abs(bias)).max())
    check(bound < 2**31, "unsafe projection")
    return dict(weights=weights.tolist(), bias=bias.tolist()), bound


def export(folder, out):
    config, bound = projection(model(folder))
    write(out, config)
    print("projection", len(config["bias"]), WIDTH, bound, flush=True)


class Bridge:
    def __init__(self, proc, rule, verify):
        self.proc = proc
        self.verify = verify
        # The independent replay uses exact binary64 integer sums for bounded operands.
        self.weights = np.asarray(rule["weights"], dtype=np.float64)
        self.bias = np.asarray(rule["bias"], dtype=np.float64)

    def transfer(self, tag, items, length):
        p = self.proc
        p.stdin.write(struct.pack("<BI", tag, len(items)))
        p.stdin.write(items.tobytes(order="C"))
        p.stdin.flush()
        data = p.stdout.read(length)
        check(len(data) == length, "incomplete neural response")
        return data

    def sense(self, pixels):
        check(
            pixels.ndim == 2
            and pixels.dtype == np.uint8
            and pixels.shape[1] == HEIGHT
            and 0 < len(pixels) <= 65552,
            "wrong input",
        )
        data = self.transfer(1, pixels, pixels.size * 2 + 4)
        counts = np.frombuffer(data[:-4], np.int8).reshape(-1, 2 * HEIGHT)
        spikes = int.from_bytes(data[-4:], "little")
        if self.verify:
            check(np.array_equal(counts, events(pixels[None])[0]), "spike raster differs")
            check(int(abs(counts[:, HEIGHT:]).sum()) == spikes, "spike count differs")
        return counts, spikes

    def emit(self, state):
        check(
            state.ndim == 2
            and state.shape[1] == WIDTH
            and 0 < len(state) <= 65552
            and np.isfinite(state).all(),
            "wrong states",
        )
        q = np.rint(state * GAIN)
        clipped = int(np.count_nonzero(abs(q) > MAXIMUM))
        q = np.clip(q, -MAXIMUM, MAXIMUM).astype("<i2")
        data = self.transfer(2, q, len(q) * 12)
        top, gap, pulses = np.frombuffer(data, "<u4").reshape(-1, 3).T
        if self.verify:
            expected = q.astype(np.float64) @ self.weights.T + self.bias
            indices = np.argmax(expected, axis=1)
            two = np.partition(expected, -2, axis=1)[:, -2:]
            dist = two[:, 1] - two[:, 0]
            indices[dist == 0] = 0
            check(
                np.array_equal(dist, gap) and np.array_equal(indices, top),
                "motor potential differs",
            )
            check(collapse(indices) == decode(pulses), "CTC output differs")
            check(
                np.array_equal(np.where(indices != np.r_[0, indices[:-1]], indices, 0), pulses),
                "motor time differs",
            )
        return top, gap, pulses, clipped


@contextmanager
def bridge(binary, rule, verify=True):
    config = read(rule)
    with subprocess.Popen(
        [str(binary.resolve()), str(rule.resolve())], stdin=subprocess.PIPE, stdout=subprocess.PIPE
    ) as p:
        try:
            yield Bridge(p, config, verify)
            p.stdin.close()
            check(p.stdout.read() == b"" and p.wait() == 0, "unexpected output at shutdown")
        finally:
            if p.poll() is None:
                p.terminate()
                p.wait()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("out", type=Path)
    export(**vars(p.parse_args()))
