"""An external frozen NLI observer. Neither questions nor outputs leave this process."""

import argparse
from pathlib import Path
import numpy as np
from capability_lab.experiment import check, signature
from .pairs import pairs
from .evaluate import write

MODEL = "65af59b1ff4450b09ecbf13ca35c840dbf038b26ff8e10e5ea89ca724828ed1e"


def tokens(folder):
    from tokenizers import Tokenizer

    tok = Tokenizer.from_file(str(folder / "tokenizer.json"))
    tok.no_truncation()
    tok.no_padding()
    check(tok.encode("", "").ids == [1, 2, 2], "unexpected encoding")
    return tok


class Observer:
    def __init__(self, folder, device="cpu"):
        from hashlib import file_digest
        import torch
        from transformers import DebertaV2ForSequenceClassification

        with (folder / "model.safetensors").open("rb") as f:
            check(file_digest(f, "sha256").hexdigest() == MODEL, "model digest")
        self.tokenizer = tokens(folder)
        torch.set_num_threads(3)
        self.model, info = DebertaV2ForSequenceClassification.from_pretrained(
            folder,
            local_files_only=True,
            use_safetensors=True,
            output_loading_info=True,
            torch_dtype=torch.float32,
        )
        check(
            not info["missing_keys"] and not info["mismatched_keys"] and not info["error_msgs"],
            "missing weights " + str(info)[:300],
        )
        check(
            self.model.config.id2label == {0: "entailment", 1: "neutral", 2: "contradiction"},
            "unexpected label map",
        )
        self.device = device
        self.model.eval().to(device)

    def predict(self, examples):
        import torch

        codes = [self.tokenizer.encode(a, b).ids for a, b in examples]
        check(
            bool(codes) and max(map(len, codes)) <= 512,
            "Textpaar fehlt oder überschreitet 512 Einheiten",
        )
        check(all(a.strip() and b.strip() for a, b in examples), "Leerer Text")
        result = [None] * len(codes)
        ranked = sorted(range(len(codes)), key=lambda i: len(codes[i]))
        with torch.inference_mode():
            for start in range(0, len(codes), 12):
                batch = ranked[start : start + 12]
                n = max(len(codes[i]) for i in batch)
                ids = torch.tensor(
                    [codes[i] + [0] * (n - len(codes[i])) for i in batch], dtype=torch.long
                )
                mask = torch.tensor([[int(j < len(codes[i])) for j in range(n)] for i in batch])
                scores = self.model(
                    input_ids=ids.to(self.device), attention_mask=mask.to(self.device)
                ).logits.softmax(-1)
                check(bool(torch.isfinite(scores).all()), "not finite")
                for i, p in zip(batch, scores.tolist(), strict=True):
                    result[i] = p
        return result


def run(root, model, out):
    inputs = pairs(root)
    rows = [(r.text, r.hypothesis) for r in inputs]
    observer = Observer(model)
    vals = observer.predict(rows)
    check(np.allclose(np.array(vals).sum(1), 1), "normalization")
    record = dict(
        encoder=MODEL,
        inputs=signature(rows),
        outputs={p.key: x for p, x in zip(inputs, vals, strict=True)},
    )
    write(out / "probabilities.json", record)
    print("processed", len(inputs))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "model", "out"):
        p.add_argument(name, type=Path)
    run(**vars(p.parse_args()))
