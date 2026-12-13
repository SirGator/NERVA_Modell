"""An independently adapted German GELECTRA baseline. No input to a NERVA decision."""

import argparse
from hashlib import file_digest
from math import ceil
from pathlib import Path
import numpy as np
import torch
from torch import nn
from safetensors.torch import load_file, save_file
from tokenizers import BertWordPieceTokenizer
from transformers import ElectraConfig, ElectraModel
from allocation.encoder import REVISION, tensor
from allocation.features import order
from capability_lab.experiment import check, save
from corroboration.evaluate import write, read as load
from role_memory.corpus import encode
from role_memory.reference import Joint, tokens, batch_tensor
from role_memory.signals import extract
from role_memory.decoder import normalize
from .corpus import training, sample, fingerprint


class Reader(Joint):
    def __init__(self, base, n, m):
        nn.Module.__init__(self)
        cfg = ElectraConfig.from_json_file(str(base / "config.json"))
        self.model = ElectraModel(cfg)
        self.drop = nn.Dropout(0.1)
        self.output = nn.Linear(cfg.hidden_size, n)
        self.roles = nn.Linear(cfg.hidden_size, 2 * m + 1)


def create(base, intents, roles):
    net = Reader(base, len(intents), len(roles))
    state = load_file(base / "model.safetensors")
    check(
        torch.equal(
            state.pop("electra.embeddings.position_ids"), net.model.embeddings.position_ids
        ),
        "unexpected positions",
    )
    net.model.load_state_dict(
        {k.removeprefix("electra."): v for k, v in state.items() if k.startswith("electra.")},
        strict=True,
    )
    return net


def optimizer(net):
    groups = []
    for head in (False, True):
        for matrix in (False, True):
            params = [
                p
                for name, p in net.named_parameters()
                if (not name.startswith("model.")) == head and (p.ndim > 1) == matrix
            ]
            groups.append(
                dict(params=params, weight_decay=0.01 if matrix else 0.0, factor=10 if head else 1)
            )
    return torch.optim.AdamW(groups, lr=3e-5, foreach=False)


@torch.inference_mode()
def scores(net, xy, lines, device):
    net.eval()
    ids = []
    values = []
    for i in range(0, len(lines), 32):
        batch = list(range(i, min(i + 32, len(lines))))
        a, b = net(*batch_tensor(xy, batch, device))
        check(bool(torch.isfinite(a).all() and torch.isfinite(b).all()), "nonfinite output")
        ids.extend(a.argmax(-1).cpu().tolist())
        values.extend(
            row[: len(lines[k].terms)] for k, row in zip(batch, b.cpu().numpy(), strict=True)
        )
    return ids, np.concatenate(values).astype(np.float64)


def answer(lines, ids, values, roles, offset=None, scale=1.0):
    if offset is None:
        return extract(lines, ids, roles, values, [])
    v = values / scale
    v[:, 0] += offset
    n = v.shape[1]
    return extract(lines, ids, roles, v, np.zeros((n + 1, n)))


def fit(data, base, out, tok, device):
    lines, intents, roles, gold = training(data)
    dev, y, _ = sample(data, "eval", True)
    train = tokens(tok, lines)
    held = tokens(tok, dev)

    def grade(rows):
        return sum(
            int(intents[i] == y[q.key][0] and list(map(tuple, z)) == y[q.key][1])
            for q, (i, z) in zip(dev, rows, strict=True)
        )

    labels = [encode(q, gold[q.key][1], roles) for q in lines]
    net = create(base, intents, roles).to(device)
    opt = optimizer(net)
    steps = 12 * ceil(len(lines) / 32)
    warm = round(0.1 * steps)
    best = -1
    step = 0
    history = []
    checkpoint = out / "joint.safetensors"
    print("train", len(lines), len(dev), sum(p.numel() for p in net.parameters()), flush=True)
    for epoch in range(12):
        net.train()
        ids = order(lines, epoch)
        for start in range(0, len(lines), 32):
            batch = ids[start : start + 32]
            target = torch.tensor(
                [gold[lines[k].key][0] for k in batch], dtype=torch.long, device=device
            )
            raw, at = batch_tensor(train, batch, device)
            tags = tensor(labels, batch, device).masked_fill(at == 0, -100)
            step += 1
            lr = 3e-5 * min(step / warm, (steps - step) / (steps - warm))
            for group in opt.param_groups:
                group["lr"] = group["factor"] * lr
            opt.zero_grad(set_to_none=True)
            with torch.autocast(device_type=device, dtype=torch.bfloat16, enabled=device == "cuda"):
                sentence, word = net(raw, at)
                loss = nn.functional.cross_entropy(sentence, target) + nn.functional.cross_entropy(
                    word.flatten(0, 1), tags.flatten()
                )
            loss.backward()
            nn.utils.clip_grad_norm_(net.parameters(), 1.0, error_if_nonfinite=True)
            opt.step()
            if step % 210 == 0:
                print("step", step, flush=True)
        a, b = scores(net, held, dev, device)
        count = grade(answer(dev, a, b, roles))
        history.append(dict(epoch=epoch + 1, complete=count))
        if count > best:
            best = count
            save_file(net.state_dict(), checkpoint)
        print(history[-1], flush=True)
    net.load_state_dict(load_file(checkpoint), strict=True)
    a, b = scores(net, held, dev, device)
    scale = normalize(b)
    rows = [
        dict(offset=d, complete=grade(answer(dev, a, b, roles, d, scale)))
        for d in (None, 0, -0.125, 0.125, -0.25, 0.25)
    ]
    check(rows[0]["complete"] == best, "checkpoint mismatch")
    with checkpoint.open("rb") as f:
        digest = file_digest(f, "sha256").hexdigest()
    spec = dict(
        history=history,
        grid=rows,
        chosen=max(rows, key=lambda r: r["complete"]),
        roles=roles,
        intents=intents,
        scale=scale,
        base=REVISION,
        weights=digest,
    )
    write(out / "development.json", spec)
    print("chosen", spec["chosen"])


def blind(data, base, out, tok, device, trained):
    spec = load(trained / "development.json")
    path = trained / "joint.safetensors"
    with path.open("rb") as f:
        check(
            file_digest(f, "sha256").hexdigest() == spec["weights"] and spec["base"] == REVISION,
            "reference changed",
        )
    net = Reader(base, len(spec["intents"]), len(spec["roles"]))
    net.load_state_dict(load_file(path), strict=True)
    lines, y, _ = sample(data, "test")
    check(y is None, "test exposure")
    ids, values = scores(net.to(device), tokens(tok, lines), lines, device)
    answers = answer(lines, ids, values, spec["roles"], spec["chosen"]["offset"], spec["scale"])
    save(
        out / "reference.json.gz",
        dict(
            inputs=fingerprint(lines),
            intents=spec["intents"],
            model=spec["weights"],
            answers=answers,
        ),
    )
    print("sealed", len(lines))


def run(data, base, out, device, trained):
    torch.manual_seed(15003)
    torch.set_num_threads(3)
    torch.use_deterministic_algorithms(True)
    if device == "cuda":
        check(torch.cuda.is_available() and torch.cuda.is_bf16_supported(), "requires bf16")
        torch.cuda.set_per_process_memory_fraction(0.42)
    check((base / "revision").read_text().strip() == REVISION, "encoder revision")
    tok = BertWordPieceTokenizer(str(base / "vocab.txt"), lowercase=False, strip_accents=False)
    if trained is None:
        fit(data, base, out, tok, device)
    else:
        blind(data, base, out, tok, device, trained)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("data", "base", "out"):
        p.add_argument(name, type=Path)
    p.add_argument("--trained", type=Path)
    p.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    run(**vars(p.parse_args()))
