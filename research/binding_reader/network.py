"""German ELECTRA encoder with a bounded, time-dependent readout."""

import math
import torch
from torch import nn
from torch.nn import functional as F
from safetensors.torch import load_file
from .data import check, BASE, digest

WIDTH = 768
CHANNELS = 16
TIMES = (4, 16, 64, 256)


class Layer(nn.Module):
    def __init__(self):
        super().__init__()
        self.qkv = nn.Linear(WIDTH, 3 * WIDTH)
        self.out = nn.Linear(WIDTH, WIDTH)
        self.norm = nn.LayerNorm(WIDTH, eps=1e-12)
        self.expand = nn.Linear(WIDTH, 4 * WIDTH)
        self.contract = nn.Linear(4 * WIDTH, WIDTH)
        self.post = nn.LayerNorm(WIDTH, eps=1e-12)
        self.drop = nn.Dropout(0.1)

    def forward(self, x, mask):
        b, n, _ = x.shape
        q, k, v = self.qkv(x).reshape(b, n, 3, 12, 64).permute(2, 0, 3, 1, 4).unbind(0)
        attended = F.scaled_dot_product_attention(
            q, k, v, attn_mask=mask, dropout_p=0.1 if self.training else 0.0
        )
        x = self.norm(x + self.drop(self.out(attended.transpose(1, 2).reshape(b, n, WIDTH))))
        return self.post(x + self.drop(self.contract(F.gelu(self.expand(x)))))


class Reader(nn.Module):
    def __init__(self):
        super().__init__()
        self.word = nn.Embedding(31102, WIDTH, padding_idx=0)
        self.position = nn.Embedding(512, WIDTH)
        self.segment = nn.Embedding(2, WIDTH)
        self.norm = nn.LayerNorm(WIDTH, eps=1e-12)
        self.drop = nn.Dropout(0.1)
        self.layers = nn.ModuleList(Layer() for _ in range(12))
        self.head = nn.Linear(WIDTH, 2 + 2 * CHANNELS)
        nn.init.normal_(self.head.weight, std=0.02)
        nn.init.zeros_(self.head.bias)

    def encode(self, ids, segments, real):
        pos = torch.arange(ids.size(1), device=ids.device)
        x = self.drop(self.norm(self.word(ids) + self.segment(segments) + self.position(pos)))
        mask = real[:, None, None, :]
        for layer in self.layers:
            x = layer(x, mask)
        return x

    def forward(self, ids, segments, real):
        h = self.encode(ids, segments, real)
        with torch.autocast(device_type=ids.device.type, enabled=False):
            u = self.head(self.drop(h.float()))
            return torch.cat((u[:, :, :2], torch.tanh(u[:, :, 2:])), dim=2)

    def initialize(self, path):
        check(digest(path) == BASE, "different language input")
        source = load_file(path)
        # Discard the pretraining discriminator, keep the full encoder.
        keys = {k[8:]: v for k, v in source.items() if k.startswith("electra.")}
        check(
            torch.equal(keys.pop("embeddings.position_ids"), torch.arange(512)[None, :]),
            "positions",
        )
        values = {}

        def copy(dest, src, names=("weight", "bias")):
            for name in names:
                values[dest + "." + name] = keys.pop(src + "." + name)

        for dest, src in (("word", "word"), ("segment", "token_type"), ("position", "position")):
            copy(dest, "embeddings." + src + "_embeddings", ("weight",))
        copy("norm", "embeddings.LayerNorm")
        for i in range(len(self.layers)):
            dest = f"layers.{i}."
            src = f"encoder.layer.{i}."
            for name in ("weight", "bias"):
                values[dest + "qkv." + name] = torch.cat(
                    [
                        keys.pop(src + "attention.self." + k + "." + name)
                        for k in ("query", "key", "value")
                    ]
                )
            for new, old in [
                ("out", "attention.output.dense"),
                ("norm", "attention.output.LayerNorm"),
                ("expand", "intermediate.dense"),
                ("contract", "output.dense"),
                ("post", "output.LayerNorm"),
            ]:
                copy(dest + new, src + old)
        check(not keys, "unused encoder parameters")
        missing, extra = self.load_state_dict(values, strict=False)
        check(set(missing) == {"head.weight", "head.bias"} and not extra, "incomplete input")


def pack(windows, device):
    n = math.ceil(max(len(w.ids) for w in windows) / 16) * 16
    ids = torch.tensor([(*w.ids, *([0] * (n - len(w.ids)))) for w in windows], device=device)
    begin = torch.tensor([w.begin for w in windows], device=device)
    end = torch.tensor([len(w.ids) - 1 for w in windows], device=device)
    idx = torch.arange(n, device=device)[None, :]
    segments = idx >= begin[:, None]
    actual = idx <= end[:, None]
    valid = (idx < end[:, None]) & segments
    return (ids, (segments & actual).long(), actual), valid


def factors(n, device):
    i = torch.arange(n, device=device)
    age = (i[None, :] - i[:, None]).clamp(min=0)
    return torch.exp(-age[None, :, :] / torch.tensor(TIMES, device=device)[:, None, None])


def scores(x, valid, paired, *, decay=True):
    b, n, _ = x.shape
    a = x[:, :, 0]
    z = x[:, :, 1]
    result = a[:, :, None] + z[:, None, :]
    if paired:
        # The analytic training recurrence uses one exponential per group.
        u, v = x[:, :, 2:].reshape(b, n, 2, 4, 4).permute(2, 0, 3, 1, 4).unbind(0)
        attenuation = factors(n, x.device) if decay else torch.ones((4, n, n), device=x.device)
        result = result + ((u @ v.transpose(2, 3)) * attenuation).sum(1) / 4
    allowed = (valid[:, :, None] & valid[:, None, :]).triu()
    allowed[:, 0, 0] = True
    return result.masked_fill(~allowed, -1e5)


def objective(x, valid, answer, paired, *, decay=True):
    s = scores(x, valid, paired, decay=decay)
    target = answer[:, 0] * s.size(-1) + answer[:, 1]
    joint = F.cross_entropy(s.flatten(1), target)
    mask = valid.clone()
    mask[:, 0] = True
    endpoints = sum(
        F.cross_entropy(x[:, :, i].masked_fill(~mask, -1e5), answer[:, i]) for i in range(2)
    )
    return (joint + endpoints) / 2
