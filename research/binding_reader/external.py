"""Independent, published GermanQuAD reader, without importing any trained NERVA weights."""

import argparse
from pathlib import Path
import time
import torch
from transformers import ElectraForQuestionAnswering
from passage_memory import corpus
from . import data, network

MODEL = "baf9c5cc588fdacf02b2eef3dad33fa9f6d8be69617b2f5731f8c95def89668c"


@torch.inference_mode()
def run(source, model, out):
    torch.set_num_threads(3)
    data.check(data.digest(model / "model.safetensors") == MODEL, "changed reference")
    reader = ElectraForQuestionAnswering.from_pretrained(
        model, use_safetensors=True, local_files_only=True
    ).eval()
    tok = data.Tokenizer(model)
    rows = data.examples(source, "xquad")
    windows = [tok.windows(r.prompt) for r in rows]
    order = sorted(
        [(i, k, w) for i, ws in enumerate(windows) for k, w in enumerate(ws)],
        key=lambda p: len(p[2].ids),
    )
    best = [None for _ in rows]
    results = [None for _ in rows]
    start = time.monotonic()
    for pos in range(0, len(order), 8):
        batch = order[pos : pos + 8]
        (ids, segments, real), valid = network.pack([w for _, _, w in batch], "cpu")
        pred = reader(ids, attention_mask=real.long(), token_type_ids=segments)
        x, y = pred.start_logits.double(), pred.end_logits.double()
        scores = x[:, :, None] + y[:, None, :]
        scores.masked_fill_(~(valid[:, :, None] & valid[:, None, :]).triu(), -torch.inf)
        value, where = scores.flatten(1).max(1)
        for (i, k, w), mark, score in zip(
            batch, where.tolist(), (value - x[:, 0] - y[:, 0]).tolist(), strict=True
        ):
            left, right = divmod(mark, scores.size(-1))
            a, b = left - w.begin, right - w.begin
            data.check(0 <= a <= b < w.size, "invalid reference")
            rank = (-score, k, a, b)
            if best[i] is None or rank < best[i]:
                best[i] = rank
                s, e = w.offsets[a][0], w.offsets[b][1]
                row = rows[i]
                text = row.prompt.context
                results[i] = dict(
                    key=row.key,
                    digest=corpus.digest(text),
                    question=corpus.digest(row.prompt.question),
                    start=s,
                    end=e,
                    answer=text[s:e],
                    margin=score,
                )
        if pos % 160 == 0:
            print(pos, len(order), round(time.monotonic() - start, 1), flush=True)
    data.write(out / "answers.json", results)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("source", "model", "out"):
        p.add_argument(name, type=Path)
    run(**vars(p.parse_args()))
