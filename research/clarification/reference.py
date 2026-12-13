"""Compute matching GELECTRA decisions in independent early and later processes."""

import argparse
from hashlib import file_digest
from pathlib import Path
import torch
from tokenizers import BertWordPieceTokenizer
from safetensors.torch import load_file
from allocation.corpus import partition, draw
from allocation.encoder import REVISION, Compare, encode, tensor
from capability_lab.experiment import check, read, signature
from corroboration.evaluate import write, read as load
from .sources import view
from .dispatch import seal, finish
from .policy import fit_mix, choose, rank, threshold


@torch.inference_mode()
def run(root, source, base, checkpoint, out, first, device):
    torch.manual_seed(12960)
    torch.set_num_threads(3)
    torch.use_deterministic_algorithms(True)
    if device == "cuda":
        torch.cuda.set_per_process_memory_fraction(0.42)
    check((base / "revision").read_text().strip() == REVISION, "encoder revision")
    tok = BertWordPieceTokenizer(str(base / "vocab.txt"), lowercase=False, strip_accents=False)
    state = checkpoint / "encoder.safetensors"
    with state.open("rb") as f:
        digest = file_digest(f, "sha256").hexdigest()
    check(digest == load(checkpoint / "classification.json")["model"], "checkpoint")
    net = Compare(base)
    net.load_state_dict(load_file(state), strict=True)
    net.to(device)
    net.eval()

    def predict(items):
        data = encode(tok, items)
        values = []
        for i in range(0, len(data), 32):
            logits = net(tensor(data, range(i, min(i + 32, len(data))), device))
            check(bool(torch.isfinite(logits).all()), "nonfinite output")
            values.extend(logits.cpu().tolist())
        return values

    def scores(items, values):
        out = []
        for q, v in zip(items, values, strict=True):
            i, j = rank(v)[:2]
            out.append(
                dict(key=q.key, choice=choose(v), tie=draw(q.group, 13001), margin=v[j] - v[i])
            )
        return out

    a = view(source, "test", "first")
    if first is None:
        dev = view(source, "validation", "first")
        answers = view(source, "validation", "second")
        _, _, truth = partition(root, "validation", True)
        check([q.key for q in dev] == [q.key for q in answers], "dev pairs")
        x = predict(dev)
        weight, history = fit_mix(x, predict(answers), [truth[q.key] for q in dev])
        limit = threshold(scores(dev, x), "margin")
        doc = dict(weight=weight, history=history, margin=limit, model=digest)
        write(out / "selection.json", doc)
        values = predict(a)
        seal(out, a, values, scores(a, values), dict(margin=limit), weight, signature(doc))
        print(history, weight)
        return
    saved = read(first / "first.json.gz")
    choice = load(first / "selection.json")
    check(saved["config"] == signature(choice) and choice["model"] == digest, "frozen model")
    b = view(source, "test", "second")
    later = predict(b)
    expected = load(checkpoint / "classification.json")["predictions"]
    check(
        all(choose(v) == expected[q.key] for v, q in zip(later, b, strict=True)),
        "stored model drift",
    )
    finish(out, saved, a, b, later)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "source", "base", "checkpoint", "out"):
        p.add_argument(name, type=Path)
    p.add_argument("--first", type=Path)
    p.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    run(**vars(p.parse_args()))
