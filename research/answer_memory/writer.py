"""An address decoder whose only feedback from previous words is a bank of cell traces."""

from collections import Counter
import math
import torch
from torch import nn
from torch.nn import functional as F
from . import corpus, encode

H = 128
FAST = 0.25
SLOW = math.exp(-1 / 16)
SEEDS = (11701, 11702, 11703)


def identities(training):
    counts = Counter(
        w.casefold() for row in training for q in row.prompt.questions for w in corpus.words(q)
    )
    return {w: i for i, w in enumerate(sorted(w for w, n in counts.items() if n >= 5), 1)}


def pack(rows, features, lex, vocab, device, *, train=False):
    sizes = [len(x) for x in features]
    batch = len(rows)
    width = max(sizes)
    groups = torch.zeros((batch, width), dtype=torch.long)
    position = torch.zeros_like(groups)
    identity = torch.zeros_like(groups)
    shape = torch.zeros_like(groups)
    valid = torch.zeros_like(groups, dtype=torch.bool)
    vectors = torch.zeros((batch, width, encode.WIDTH))
    for k, (row, x) in enumerate(zip(rows, features, strict=True)):
        values, tags, locations = corpus.layout(row.prompt, [])
        n = len(values)
        corpus.check(n == len(x), "unaligned input")
        vectors[k, :n] = x
        groups[k, :n] = torch.tensor(tags)
        position[k, :n] = torch.tensor(locations)
        identity[k, :n] = torch.tensor([vocab.get(w.casefold(), 0) for w in values])
        shape[k, :n] = torch.tensor(
            [int(w[:1].isupper()) + 2 * int(w[:1].isdigit()) for w in values]
        )
        valid[k, :n] = True
        valid[k, 2] = len(row.prompt.evidence) == 2
    inputs = tuple(t.to(device) for t in (vectors, groups, position, identity, shape, valid))
    if not train:
        return inputs, None
    targets = [corpus.actions(r, lex) for r in rows]
    corpus.check(all(targets), "missing teacher actions")
    labels = torch.full((batch, max(map(len, targets))), -100, dtype=torch.long)
    for k, seq in enumerate(targets):
        labels[k, : len(seq)] = torch.tensor(seq)
    return inputs, labels.to(device)


def histories(targets, width):
    # At t, the immediately preceding output has value one. No current
    # or future action influences the input of its own prediction.
    n = targets.size(1)
    t = torch.arange(n, device=targets.device)
    d = t[:, None] - t[None, :]
    coefficients = torch.tensor([FAST, SLOW], device=t.device)
    decay = coefficients[:, None, None] ** (d - 1).clamp(min=0)
    decay = decay * (d > 0)[None, :, :]
    index = torch.arange(width, device=t.device)
    actions = (targets[:, :, None] == index).float()
    return torch.matmul(decay[None], actions[:, None]).transpose(1, 2)


def group_word(x, y):
    return torch.cat((x[:, :3], y, x[:, 3:]), dim=1)


class Writer(nn.Module):
    def __init__(self, lex, vocab):
        super().__init__()
        self.lex = len(lex)
        self.vector = nn.Sequential(
            nn.LayerNorm(encode.WIDTH), nn.Dropout(0.18), nn.Linear(encode.WIDTH, H)
        )
        self.group = nn.Embedding(6, H)
        self.shape = nn.Embedding(4, H)
        self.position = nn.Embedding(corpus.LIMIT, H)
        self.word = nn.Embedding(len(vocab) + 1, H, padding_idx=0)
        self.static = nn.Parameter(torch.randn(self.lex, H))
        self.steps = nn.Embedding(corpus.STEPS, H // 4)
        self.input_norm = nn.LayerNorm(H)
        self.attend = nn.MultiheadAttention(H, 4, batch_first=True, dropout=0.1)
        self.enc_norm = nn.LayerNorm(H)
        self.enrich = nn.Sequential(
            nn.Linear(H, H * 2), nn.GELU(), nn.Dropout(0.1), nn.Linear(H * 2, H)
        )
        self.final_norm = nn.LayerNorm(H)
        self.key = nn.Linear(H, H, bias=False)
        self.values = nn.Linear(H, H, bias=False)
        self.link = nn.Linear(H, H, bias=False)
        self.bias = nn.Linear(H, 1)
        self.state = nn.Sequential(
            nn.Linear(3 * H + H // 4, 2 * H),
            nn.LayerNorm(2 * H),
            nn.GELU(),
            nn.Dropout(0.1),
            nn.Linear(2 * H, H),
            nn.LayerNorm(H),
        )
        self.recall = nn.Sequential(
            nn.Linear(2 * H, 2 * H), nn.GELU(), nn.Dropout(0.1), nn.Linear(2 * H, H)
        )
        self.gains = nn.Linear(H, 4)
        self.out = nn.Linear(H, H, bias=False)
        self.head_norm = nn.LayerNorm(H)

    def inputs(self, tokens, types, pos, ids, shape, real):
        source = (
            self.vector(tokens)
            + self.group(types)
            + 0.4 * self.position(pos)
            + 0.32 * self.shape(shape)
            + 0.35 * self.word(ids)
        )
        source = self.input_norm(source)
        att, _ = self.attend(source, source, source, key_padding_mask=~real, need_weights=False)
        x = self.enc_norm(source + att)
        y = self.final_norm(x + self.enrich(x))
        b = len(y)
        const = self.static.unsqueeze(0).expand(b, -1, -1)
        cells = group_word(y, const)
        allow = group_word(real, real.new_ones((b, self.lex)))
        tags = group_word(types, types.new_full((b, self.lex), 3))
        follows = (tags[:, 1:] >= 4) & (tags[:, 1:] == tags[:, :-1])
        return (
            y[:, 0],
            self.key(cells),
            self.values(cells),
            self.link(cells),
            self.bias(cells).squeeze(-1),
            allow,
            F.pad(follows, (1, 0)),
            tags >= 4,
        )

    def act(self, bank, traces, steps, mode):
        cue, keys, items, link, bias, allow, follows, pointers = bank
        fast, slow = traces.unbind(2)
        if mode in ("short", "clear"):
            slow = torch.zeros_like(slow)
        if mode in ("slow", "clear"):
            fast = torch.zeros_like(fast)
        b, n, _ = fast.shape
        previous = fast @ items
        persistent = (slow @ items) * 0.45
        time = self.steps(steps).expand(b, n, -1)
        state = self.state(
            torch.cat((cue[:, None, :].expand(b, n, -1), previous, persistent, time), -1)
        )
        att = (state @ link.transpose(1, 2)) / math.sqrt(H)
        recalled = att.masked_fill(~allow[:, None, :], -1e4).softmax(-1) @ items
        z = self.head_norm(state + self.recall(torch.cat((state, recalled), -1)))
        conf = F.softplus(self.gains(z))
        score = (self.out(z) @ keys.transpose(1, 2)) / math.sqrt(H) + bias[:, None, :]
        # The next word is often adjacent, but attention can jump or generate.
        successor = F.pad(fast[:, :, :-1], (1, 0)) * follows[:, None, :]
        loss = torch.where(pointers[:, None, :], conf[:, :, 1:2], conf[:, :, 2:3])
        score = score + successor * conf[:, :, :1] - slow * loss - fast * conf[:, :, 3:4]
        return score.masked_fill(~allow[:, None, :], -1e4)

    def forward(self, inputs, labels, mode):
        bank = self.inputs(*inputs)
        hist = histories(labels, bank[1].size(1))
        steps = torch.arange(labels.size(1), device=labels.device)
        return self.act(bank, hist, steps, mode)
