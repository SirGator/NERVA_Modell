"""Evaluate the sufficient margin from Research.VisualReader on emitted and silent ticks."""

import argparse
from collections import Counter
from hashlib import sha256
from pathlib import Path
import numpy as np
import torch
from .image import check, read, write
from .native import bridge, GAIN, MAXIMUM, SCALE, model, projection
from .scan import Reader, grayscale


def stable(scores, states, weights):
    # All operands are integer-valued. Score differences, budget and fourfold
    # scores are far below 2**53, so each binary64 operation below is exact.
    wmass = abs(weights).sum(axis=1)
    xmass = abs(states).sum(axis=1)
    budget = 2 + states.shape[1] + 2 * xmass[:, None] + 2 * wmass[None, :]
    rows = np.arange(len(scores))
    k = scores.argmax(axis=1)
    left = 4 * scores[rows, k] - budget[rows, k]
    right = 4 * scores + budget
    right[rows, k] = -np.inf
    return left > right.max(axis=1)


class Audit:
    def __init__(self, raw, net):
        self.raw = raw
        self.net = net
        self.sense = raw.sense
        self.counts = Counter()
        self.w = net.motor.weight.detach().numpy().astype(np.float64) * SCALE
        self.b = net.motor.bias.detach().numpy().astype(np.float64) * GAIN * SCALE
        check(
            abs(self.w - raw.weights).max() <= 0.5 and abs(self.b - raw.bias).max() <= 0.5,
            "projection rounding",
        )

    def emit(self, state):
        top, gap, pulses, clipped = self.raw.emit(state)
        x = state.astype(np.float64) * GAIN
        q = np.rint(x)
        check(
            abs(x - q).max() <= 0.5 and abs(q).max() <= MAXIMUM and clipped == 0,
            "state rounding or clipping",
        )
        scores = q @ self.raw.weights.T + self.raw.bias
        valid = stable(scores, q, self.raw.weights)
        # Compare actual FP32 PyTorch decisions as well. The theorem covers
        # exact products from the same real inputs, not FP32 reductions.
        winner = self.net.motor(torch.from_numpy(state)).numpy().argmax(axis=1)
        high = (x @ self.w.T + self.b).argmax(axis=1)
        check(np.all((top == high) | ~valid), "contradiction to margin certificate")
        self.counts.update(
            ticks=len(top),
            certified=int(valid.sum()),
            emissions=int((pulses > 0).sum()),
            onsets_with_stable_class=int((valid & (pulses > 0)).sum()),
            stable_adjacent=int((valid & np.r_[True, valid[:-1]]).sum()),
            stable_pulses=int((valid & np.r_[True, valid[:-1]] & (pulses > 0)).sum()),
            changes_float32=int((top != winner).sum()),
            changes_float64=int((top != high).sum()),
            changes_on_certified_float32=int((valid & (top != winner)).sum()),
        )
        return top, gap, pulses, clipped


def audit(binary, folder, rule, images, transcript, out):
    torch.set_num_threads(1)
    net = model(folder)
    check(read(rule) == projection(net)[0], "wrong motor parameters")
    prior = read(transcript)
    with bridge(binary, rule) as native:
        checked = Audit(native, net)
        reader = Reader(net, checked)
        files = sorted(images.glob("*.png"))
        check(len(files) == len(prior) > 0, "incomplete transcription")
        for i, path in enumerate(files, 1):
            result = reader.scan(grayscale(path))
            result["sha"] = sha256(path.read_bytes()).hexdigest()
            check(result == prior[path.stem], f"changed page {path.stem}")
            if i % 100 == 0 or i == len(files):
                print(i, len(files), flush=True)
    write(out, dict(checked.counts))
    print(dict(checked.counts), flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("binary", "folder", "rule", "images", "transcript", "out"):
        p.add_argument(name, type=Path)
    audit(**vars(p.parse_args()))
