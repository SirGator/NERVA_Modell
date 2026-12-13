"""One output address at a time. The native process gets one address per active row."""

from contextlib import contextmanager
import struct
import subprocess
import numpy as np
import torch

from . import corpus, writer

check = corpus.check


@contextmanager
def bridge(binary):
    if binary is None:
        yield None
        return
    with subprocess.Popen(
        [str(binary.resolve())], stdin=subprocess.PIPE, stdout=subprocess.PIPE
    ) as process:
        try:
            yield process
            process.stdin.close()
            check(process.stdout.read() == b"" and process.wait() == 0, "trace process failed")
        finally:
            if process.poll() is None:
                process.terminate()
                process.wait()


class Cells:
    def __init__(self, proc, n, m, device):
        self.proc = proc
        self.n = n
        self.m = m
        self.device = device
        self.history = torch.zeros((n, 2, m), device=device)
        self.rates = torch.tensor([writer.FAST, writer.SLOW], device=device)[None, :, None]
        self.index = torch.arange(m, device=device)
        if proc is not None:
            proc.stdin.write(struct.pack("<cHH", b"R", n, m))

    def emit(self, selected):
        spikes = (self.index[None, :] == selected[:, None]).float()
        expected = self.history * self.rates + spikes[:, None, :]
        if self.proc is None:
            self.history = expected
        else:
            raw = selected.cpu().numpy().astype("<u2")
            self.proc.stdin.write(b"E" + raw.tobytes())
            self.proc.stdin.flush()
            size = self.n * self.m * 8
            result = self.proc.stdout.read(size)
            check(len(result) == size, "incomplete trace record")
            actual = np.frombuffer(result, dtype="<f4").copy().reshape(self.n, self.m, 2)
            self.history = torch.from_numpy(actual).transpose(1, 2).to(self.device)
            check(
                bool(torch.isfinite(self.history).all())
                and float((expected - self.history).abs().max()) <= 0.00001,
                "cell dynamics mismatch",
            )


@torch.inference_mode()
def generate(net, inputs, mode, proc=None, guard=True, limit=corpus.STEPS):
    bank = net.inputs(*inputs)
    b, m = bank[5].shape
    device = inputs[0].device
    cells = Cells(proc, b, m, device)
    missing = bank[5][:, 1:3].clone()
    finished = torch.zeros(b, dtype=torch.bool, device=device)
    steps = torch.arange(limit, device=device)
    chosen = []
    unconstrained = []
    for t in range(limit):
        scores = net.act(bank, cells.history[:, None], steps[t : t + 1], mode)[:, 0]
        plain = scores.argmax(-1)
        if guard:
            scores[:, 0].masked_fill_(missing.any(-1), -torch.inf)
            scores[:, 1:3].masked_fill_(~missing, -torch.inf)
        pick = scores.argmax(-1)
        pick = pick.masked_fill(finished, 65535)
        chosen.append(pick)
        unconstrained.append(plain.masked_fill(finished, 65535))
        cells.emit(pick)
        missing[:, 0] &= pick != 1
        missing[:, 1] &= pick != 2
        finished |= pick == 0
        if bool(finished.all()):
            break
    return torch.stack(chosen, 1).cpu().tolist(), torch.stack(unconstrained, 1).cpu().tolist()


def present(row, lex, trace, plain, guard):
    ids = [i for i in trace if i != 65535]
    before = [i for i in plain if i != 65535]
    check(len(ids) == len(before) > 0 and 0 not in ids[:-1], "invalid terminal step")
    ended = ids[-1] == 0
    exact = all(ids.count(i + 1) == 1 for i in range(len(row.prompt.evidence)))
    ok = ended and (exact or not guard)
    value, pieces = corpus.render(row.prompt, lex, ids)
    if guard and ended:
        check(exact, "unprotected citation")
    return dict(
        key=row.key,
        sentence=value if ok else "",
        ids=ids,
        raw=before,
        ended=ended,
        covered=exact,
        forced=sum(i != j for i, j in zip(ids, before, strict=True)),
        pieces=pieces if ok else [],
    )


def write_batch(net, rows, features, lex, vocab, mode, proc, *, batch=64, guard=True, device="cpu"):
    out = []
    for start in range(0, len(rows), batch):
        part = rows[start : start + batch]
        inputs, _ = writer.pack(part, features[start : start + batch], lex, vocab, device)
        actions, raw = generate(net, inputs, mode, proc, guard)
        out.extend(
            present(*args)
            for args in ((r, lex, a, p, guard) for r, a, p in zip(part, actions, raw, strict=True))
        )
    return out
