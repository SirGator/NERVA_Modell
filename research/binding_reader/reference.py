"""Independent check of encoder import and original character offsets on fit questions."""

import argparse
from pathlib import Path
import torch
from transformers import ElectraModel, BertTokenizerFast
from . import network, data


def verify(base, model):
    torch.set_num_threads(3)
    learner = network.Reader()
    learner.initialize(model / "model.safetensors")
    learner.eval()
    reference = ElectraModel.from_pretrained(
        model, use_safetensors=True, local_files_only=True, attn_implementation="eager"
    ).eval()
    tok = data.Tokenizer(model)
    canonical = BertTokenizerFast(
        vocab_file=str(model / "vocab.txt"), do_lower_case=False, strip_accents=False
    )
    rows = data.examples(base, "fit")
    indices = (0, 1, 3, 7, 9, 23, 50, 182, 530, 3297, 5027, 9405)
    windows = []
    for i in indices:
        p = rows[i].prompt
        for txt in (p.question, p.context):
            expected = canonical(
                txt, add_special_tokens=False, return_offsets_mapping=True, verbose=False
            )
            x = tok.encode(txt)
            data.check(
                expected.input_ids == x.ids and expected.offset_mapping == x.offsets, "tokenization"
            )
        windows.extend(tok.windows(p))
    with torch.inference_mode():
        errors = []
        for i in range(0, len(windows), 4):
            (ids, segments, real), _ = network.pack(windows[i : i + 4], "cpu")
            target = reference(
                ids, attention_mask=real.long(), token_type_ids=segments
            ).last_hidden_state
            actual = learner.encode(ids, segments, real)
            delta = (actual[real] - target[real]).abs()
            errors.append((delta.max().item(), delta.mean().item()))
            print(errors[-1])
            data.check(delta.max() < 0.002 and delta.mean() < 0.00002, "different encoding")
        print("verified", len(indices), len(windows), max(x for x, _ in errors))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("base", type=Path)
    p.add_argument("model", type=Path)
    verify(**vars(p.parse_args()))
