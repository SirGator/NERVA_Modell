"""An external fine-tuned reference. No feedback from this model to NERVA."""

import argparse
from hashlib import file_digest
from math import ceil
from pathlib import Path
import time
import torch
from torch import nn
from safetensors.torch import load_file, save_file
from tokenizers import BertWordPieceTokenizer
from transformers import ElectraConfig, ElectraModel

from capability_lab.experiment import check, signature
from corroboration.evaluate import write
from .features import order
from .corpus import partition

REVISION = "bda804fa52cf5c8205159fb622a436291f88b38f"


class Compare(nn.Module):
    def __init__(self, base):
        super().__init__()
        cfg = ElectraConfig.from_json_file(str(base / "config.json"))
        self.model = ElectraModel(cfg)
        self.drop = nn.Dropout(0.1)
        self.output = nn.Linear(768, 60)

    def forward(self, x):
        mask = (x != 0).long()
        states = self.model(input_ids=x, attention_mask=mask).last_hidden_state
        positions = torch.arange(x.size(1), device=x.device)
        include = (positions > 0) & (positions[None, :] < mask.sum(1, keepdim=True) - 1)
        summary = (states.float() * include[:, :, None]).sum(1) / include.sum(1, keepdim=True)
        return self.output(self.drop(summary))


def encode(tokenizer, rows):
    tokens = [tokenizer.encode(q.text).ids for q in rows]
    check(all(2 < len(t) <= 512 and 0 not in t for t in tokens), "length or padding")
    return tokens


def tensor(data, batch, device):
    n = max(len(data[k]) for k in batch)
    return torch.tensor(
        [data[k] + [0] * (n - len(data[k])) for k in batch], dtype=torch.long, device=device
    )


@torch.inference_mode()
def predict(net, data, device):
    net.eval()
    outputs = []
    for i in range(0, len(data), 32):
        batch = list(range(i, min(i + 32, len(data))))
        logits = net(tensor(data, batch, device))
        check(bool(torch.isfinite(logits).all()), "nonfinite output")
        outputs.extend(logits.argmax(-1).cpu().tolist())
    return outputs


def train(root, base, out, tok, device, epochs):
    t0 = time.monotonic()
    net = Compare(base)
    tensors = load_file(base / "model.safetensors")
    # This checkpoint persists the positional index. The installed model
    # reconstructs it as a non-persistent buffer. Require exact agreement.
    check(
        torch.equal(
            tensors.pop("electra.embeddings.position_ids"), net.model.embeddings.position_ids
        ),
        "different positions",
    )
    net.model.load_state_dict(
        {k.removeprefix("electra."): v for k, v in tensors.items() if k.startswith("electra.")},
        strict=True,
    )
    del tensors
    net.to(device)
    train, labels, y = partition(root, "train", True)
    dev, names, d = partition(root, "validation", True)
    check(labels == names, "classes")
    x = encode(tok, train)
    v = encode(tok, dev)
    opt = torch.optim.AdamW(
        [
            dict(params=[p for p in net.parameters() if p.ndim > 1], weight_decay=0.01),
            dict(params=[p for p in net.parameters() if p.ndim == 1], weight_decay=0.0),
        ],
        lr=3e-5,
        foreach=False,
    )
    steps = epochs * ceil(len(x) / 32)
    warm = round(0.1 * steps)
    history = []
    best = -1
    step = 0
    print(len(x), max(map(len, x)), len(v), sum(p.numel() for p in net.parameters()), flush=True)
    for epoch in range(epochs):
        net.train()
        order_ids = order(train, epoch)
        for start in range(0, len(x), 32):
            batch = order_ids[start : start + 32]
            target = torch.tensor([y[train[k].key] for k in batch], dtype=torch.long, device=device)
            step += 1
            lr = 3e-5 * min(step / warm, (steps - step) / (steps - warm))
            for group in opt.param_groups:
                group["lr"] = lr
            opt.zero_grad(set_to_none=True)
            with torch.autocast(device_type=device, dtype=torch.bfloat16, enabled=device == "cuda"):
                logits = net(tensor(x, batch, device))
                loss = nn.functional.cross_entropy(logits, target)
            loss.backward()
            nn.utils.clip_grad_norm_(net.parameters(), 1.0, error_if_nonfinite=True)
            opt.step()
            if step % 120 == 0:
                print("step", step, round(time.monotonic() - t0, 1), flush=True)
        pred = predict(net, v, device)
        count = sum(d[q.key] == k for q, k in zip(dev, pred, strict=True))
        history.append(dict(epoch=epoch + 1, correct=count))
        if count > best:
            best = count
            save_file(net.state_dict(), out / "encoder.safetensors")
        print(history[-1], flush=True)
    write(
        out / "development.json",
        dict(
            history=history,
            chosen=max(history, key=lambda r: r["correct"]),
            steps=step,
            base=REVISION,
        ),
    )


def run(root, base, out, device, restore, epochs=4):
    torch.manual_seed(12960)
    torch.set_num_threads(3)
    torch.use_deterministic_algorithms(True)
    if device == "cuda":
        check(torch.cuda.is_available() and torch.cuda.is_bf16_supported(), "requires bf16")
        torch.cuda.set_per_process_memory_fraction(0.42)
    check((base / "revision").read_text().strip() == REVISION, "encoder revision")
    tok = BertWordPieceTokenizer(str(base / "vocab.txt"), lowercase=False, strip_accents=False)
    if restore is None:
        train(root, base, out, tok, device, epochs)
        if device == "cuda":
            torch.cuda.empty_cache()
    state = (restore or out) / "encoder.safetensors"
    net = Compare(base)
    net.load_state_dict(load_file(state), strict=True)
    net.to(device)
    rows, _, empty = partition(root, "test")
    check(empty is None, "test labels")
    preds = predict(net, encode(tok, rows), device)
    with state.open("rb") as f:
        digest = file_digest(f, "sha256").hexdigest()
    write(
        out / "classification.json",
        dict(
            inputs=signature([(q.key, q.text) for q in rows]),
            model=digest,
            predictions=dict(zip((q.key for q in rows), preds, strict=True)),
        ),
    )
    print("sealed", len(preds))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "base", "out"):
        p.add_argument(name, type=Path)
    p.add_argument("--restore", type=Path)
    p.add_argument("--epochs", type=int, choices=(4, 12), default=4)
    p.add_argument("--device", choices=("cuda", "cpu"), default="cpu")
    run(**vars(p.parse_args()))
