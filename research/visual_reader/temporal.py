"""Short temporal receptive fields on events and integrated spike counts."""

import numpy as np
import torch
from torch import nn
from torch.nn import functional as F
from .image import ALPHABET, HEIGHT, STRIDE, decode

WIDTH = 96
SIGNALS = ("both", "level", "change")


def events(pixels):
    # Vectorized equivalent of the eight ON/OFF thresholds per row.
    q = (pixels.astype(np.int16) + 16) // 32
    changes = np.diff(q, axis=1, prepend=np.zeros_like(q[:, :1]))
    return np.concatenate([np.cumsum(changes, axis=1, dtype=np.int16), changes], axis=-1).astype(
        np.int8
    )


def collapse(codes):
    codes = np.asarray(codes)
    return decode(codes[np.r_[True, codes[1:] != codes[:-1]]]) if len(codes) else ""


class Block(nn.Module):
    def __init__(self, width):
        super().__init__()
        self.filter = nn.Conv1d(width, width, 3, padding=1, bias=False)
        self.norm = nn.BatchNorm1d(width)

    def forward(self, x, valid):
        return F.relu(self.norm(self.filter(x)) + x) * valid


class Temporal(nn.Module):
    def __init__(self, signals="both"):
        super().__init__()
        if signals not in SIGNALS:
            raise ValueError(f"unknown input channels {signals}")
        self.signals = signals
        self.start = nn.Conv1d(2 * HEIGHT, WIDTH, 9, stride=STRIDE, padding=4, bias=False)
        self.norm = nn.BatchNorm1d(WIDTH)
        self.blocks = nn.ModuleList([Block(WIDTH) for _ in range(7)])
        self.post = nn.BatchNorm1d(WIDTH)
        self.dropout = nn.Dropout(0.08)
        self.motor = nn.Linear(WIDTH, len(ALPHABET) + 1)

    def states(self, events, lengths):
        inp = events.transpose(1, 2).float() / 8
        # Mask after allocation, leaving the original measured rasters intact.
        if self.signals == "level":
            inp[:, HEIGHT:] = 0
        elif self.signals == "change":
            inp[:, :HEIGHT] = 0
        h = F.relu(self.norm(self.start(inp)))
        valid = (torch.arange(h.shape[-1])[None, None, :] < lengths[:, None, None]).to(h.dtype)
        h = h * valid
        for block in self.blocks:
            h = block(h, valid)
        return self.post(h).transpose(1, 2)

    def forward(self, events, lengths):
        return self.motor(self.dropout(self.states(events, lengths)))
