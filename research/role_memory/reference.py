"""Independent joint German GELECTRA baseline. No predictions enter a NERVA course."""

import argparse
from hashlib import file_digest
from math import ceil
from pathlib import Path
import time
import torch
from torch import nn
from safetensors.torch import load_file, save_file
from tokenizers import BertWordPieceTokenizer

from allocation.encoder import REVISION, Compare, tensor
from allocation.features import order
from capability_lab.experiment import check, signature, save
from corroboration.evaluate import write, read
from .corpus import alphabet, block, encode, predictions, complete


class Joint(Compare):
    def __init__(self, base, n):
        super().__init__(base)
        self.roles = nn.Linear(768, n)

    def forward(self, x, at):
        mask = x != 0
        h = self.model(input_ids=x, attention_mask=mask).last_hidden_state.float()
        p = torch.arange(x.size(1), device=x.device)
        include = (p > 0) & (p[None, :] < mask.sum(1, keepdim=True) - 1)
        h_mean = (h * include[:, :, None]).sum(1) / include.sum(1, keepdim=True)
        words = h.gather(1, at[:, :, None].expand(-1, -1, h.size(2)))
        return self.output(self.drop(h_mean)), self.roles(self.drop(words))


def tokens(tok, lines):
    x, at = [], []
    for q in lines:
        t = tok.encode([q.fragment(i, i + 1) for i in range(len(q.terms))], is_pretokenized=True)
        idx = t.word_ids
        starts = [j for j, i in enumerate(idx) if i is not None and (j == 0 or i != idx[j - 1])]
        check(
            [idx[j] for j in starts] == list(range(len(q.terms)))
            and len(t.ids) <= 512
            and 0 not in t.ids,
            "word alignment",
        )
        x.append(t.ids)
        at.append(starts)
    return x, at


def batch_tensor(pair, batch, device):
    return [tensor(field, batch, device) for field in pair]


@torch.inference_mode()
def predict(net, pair, lines, names, device):
    net.eval()
    intents = []
    tags = []
    for i in range(0, len(lines), 32):
        batch = list(range(i, min(i + 32, len(lines))))
        a, b = net(*batch_tensor(pair, batch, device))
        check(bool(torch.isfinite(a).all() and torch.isfinite(b).all()), "nonfinite output")
        intents.extend(a.argmax(-1).tolist())
        tags.extend(
            row[: len(lines[k].terms)] for k, row in zip(batch, b.argmax(-1).tolist(), strict=True)
        )
    return predictions(lines, intents, tags, names)


def train(root, base, out, tok, device, head_rate):
    start_time = time.monotonic()
    train, labels, y = block(root, "train", True)
    dev, more, d = block(root, "validation", True)
    names = alphabet(y)
    check(labels == more and len(names) == 55, "labels")
    net = Joint(base, 1 + 2 * len(names))
    tensors = load_file(base / "model.safetensors")
    check(
        torch.equal(
            tensors.pop("electra.embeddings.position_ids"), net.model.embeddings.position_ids
        ),
        "positions",
    )
    net.model.load_state_dict(
        {k.removeprefix("electra."): v for k, v in tensors.items() if k.startswith("electra.")},
        strict=True,
    )
    del tensors
    net.to(device)
    x, v = tokens(tok, train), tokens(tok, dev)
    tags = [encode(q, y[q.key][1], names) for q in train]
    opt = torch.optim.AdamW(
        [
            dict(params=[p for p in net.parameters() if p.ndim > 1], weight_decay=0.01),
            dict(params=[p for p in net.parameters() if p.ndim == 1], weight_decay=0.0),
        ],
        lr=3e-5,
        foreach=False,
    )
    if head_rate != 1:
        heads = {id(p) for layer in (net.output, net.roles) for p in layer.parameters()}
        for group in list(opt.param_groups):
            output = [p for p in group["params"] if id(p) in heads]
            group["params"] = [p for p in group["params"] if id(p) not in heads]
            opt.add_param_group(
                dict(params=output, weight_decay=group["weight_decay"], factor=head_rate)
            )
    steps = 12 * ceil(len(train) / 32)
    warm = round(0.1 * steps)
    history = []
    best = -1
    step = 0
    print(
        len(train),
        max(map(len, x[0])),
        len(dev),
        sum(p.numel() for p in net.parameters()),
        flush=True,
    )
    for epoch in range(12):
        net.train()
        order_ids = order(train, epoch)
        for start in range(0, len(train), 32):
            batch = order_ids[start : start + 32]
            target = torch.tensor(
                [y[train[k].key][0] for k in batch], dtype=torch.long, device=device
            )
            raw, at = batch_tensor(x, batch, device)
            roles = tensor(tags, batch, device).masked_fill(at == 0, -100)
            step += 1
            lr = 3e-5 * min(step / warm, (steps - step) / (steps - warm))
            for group in opt.param_groups:
                group["lr"] = lr * group.get("factor", 1)
            opt.zero_grad(set_to_none=True)
            with torch.autocast(device_type=device, dtype=torch.bfloat16, enabled=device == "cuda"):
                sentence, word = net(raw, at)
                loss = nn.functional.cross_entropy(sentence, target) + nn.functional.cross_entropy(
                    word.flatten(0, 1), roles.flatten()
                )
            loss.backward()
            nn.utils.clip_grad_norm_(net.parameters(), 1.0, error_if_nonfinite=True)
            opt.step()
            if step % 120 == 0:
                print("step", step, round(time.monotonic() - start_time, 1), flush=True)
        answers = predict(net, v, dev, names, device)
        count = complete(dev, answers, d)
        history.append(
            dict(
                epoch=epoch + 1,
                complete=count,
                intents=sum(a[0] == d[q.key][0] for q, a in zip(dev, answers, strict=True)),
            )
        )
        if count > best:
            best = count
            save_file(net.state_dict(), out / "joint.safetensors")
        print(history[-1], flush=True)
    write(
        out / "development.json",
        dict(
            history=history,
            head_rate=head_rate,
            chosen=max(history, key=lambda r: r["complete"]),
            steps=step,
            base=REVISION,
            roles=names,
            intents=labels,
        ),
    )


def run(root, base, out, device, restore, head_rate):
    torch.manual_seed(14003)
    torch.set_num_threads(3)
    torch.use_deterministic_algorithms(True)
    if device == "cuda":
        check(torch.cuda.is_available() and torch.cuda.is_bf16_supported(), "requires bf16")
        torch.cuda.set_per_process_memory_fraction(0.42)
    check((base / "revision").read_text().strip() == REVISION, "encoder revision")
    tok = BertWordPieceTokenizer(str(base / "vocab.txt"), lowercase=False, strip_accents=False)
    if restore is None:
        train(root, base, out, tok, device, head_rate)
        if device == "cuda":
            torch.cuda.empty_cache()
    state = (restore or out) / "joint.safetensors"
    meta = read((restore or out) / "development.json")
    net = Joint(base, 2 * len(meta["roles"]) + 1)
    net.load_state_dict(load_file(state), strict=True)
    net.to(device)
    lines, names, empty = block(root, "test")
    check(empty is None and names == meta["intents"], "intent list")
    answers = predict(net, tokens(tok, lines), lines, meta["roles"], device)
    with state.open("rb") as f:
        digest = file_digest(f, "sha256").hexdigest()
    save(
        out / "reference.json.gz",
        dict(inputs=signature([(q.key, q.text) for q in lines]), model=digest, answers=answers),
    )
    print("sealed", len(answers))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "base", "out"):
        p.add_argument(name, type=Path)
    p.add_argument("--restore", type=Path)
    p.add_argument("--head-rate", type=int, choices=(1, 10), default=1)
    p.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    run(**vars(p.parse_args()))
