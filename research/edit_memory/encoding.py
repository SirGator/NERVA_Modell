"""Deterministic lexical address and a frozen, quantised sentence representation."""

import re
import unicodedata

import numpy as np
from passage_memory import corpus as c, encode


SCALE = 1024
DIM = 384
WORD = re.compile(r"\w+", re.UNICODE)


def clean(text):
    c.check(
        isinstance(text, str) and 0 < len(text) <= 8192 and "\x00" not in text, "Ungültiger Text."
    )
    return " ".join(unicodedata.normalize("NFC", text).split())


def key(question):
    text = clean(question).casefold()
    c.check(0 < len(text) <= 1024 and WORD.search(text), "Ungültige Frage.")
    return text


def answer(text):
    c.check(
        isinstance(text, str) and 1 <= len(text) <= 8192 and text.strip() and "\x00" not in text,
        "Ungültige Antwort.",
    )
    return text.strip()


class Encoder:
    def __init__(self, path):
        self.model = encode.Encoder(path, threads=1)

    def __call__(self, question):
        model = self.model
        ids = model.tokenizer.encode(key(question), add_special_tokens=False).ids
        c.check(1 <= len(ids) <= 126, "Die Frage muss 1 bis 126 Unterworteinheiten haben.")
        x = np.asarray([[model.bos, *ids, model.eos]], dtype=np.int64)
        (states,) = model.session.run(
            None, dict(input_ids=x, attention_mask=np.ones_like(x), token_type_ids=np.zeros_like(x))
        )
        v = states[0].mean(axis=0, dtype=np.float64)
        n = float(np.linalg.norm(v))
        c.check(v.shape == (DIM,) and 0 < n < 1e10, "Ungültiger Satzvektor.")
        return np.rint(v * (SCALE / n)).astype("<i2")


def valid(matrix):
    c.check(
        matrix.ndim == 2 and matrix.shape[1] == DIM and matrix.dtype == np.dtype("<i2"),
        "Falsches Format für Satzvektoren.",
    )
    deviations = np.abs(np.linalg.norm(matrix.astype(np.float64), axis=1) - SCALE)
    c.check(np.all(deviations <= 10), "Beschädigte Satzvektoren.")
