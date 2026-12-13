"""Official inputs, disjoint target loading and stable ordering, without a language cue."""

from hashlib import file_digest
from zipfile import ZipFile
from capability_lab.experiment import check
from role_feedback.corpus import parse_mtop, MTOP_SHA256
from role_memory.corpus import alphabet

LANGUAGES = ("de", "en")
SIZES = {"de": (13424, 1815, 3549), "en": (15667, 2235, 4386)}


def sample(data, lang, part, labels=False):
    check(lang in LANGUAGES and part in ("train", "eval", "test"), "unknown sample")
    with data.open("rb") as f:
        check(file_digest(f, "sha256").hexdigest() == MTOP_SHA256, "unexpected archive")
    with ZipFile(data) as z, z.open(f"mtop/{lang}/{part}.txt") as source:
        replies = [parse_mtop(row.rstrip(b"\r\n"), labels) for row in source]
    lines = [x[0] for x in replies]
    expected = SIZES[lang][("train", "eval", "test").index(part)]
    check(len(lines) == len({q.key for q in lines}) == expected, "bad partition")
    if not labels:
        check(all(y is None and t is None for _, y, t in replies), "unexpected labels")
        return lines, None
    return lines, {q.key: y for q, y, _ in replies}


def training(data, lang):
    lines, truth = sample(data, lang, "train", True)
    intents = sorted({y for y, _ in truth.values()})
    roles = alphabet(truth)
    check((len(intents), len(roles)) == (113, 74), "different vocabulary")
    return lines, intents, roles, {k: (intents.index(y), spans) for k, (y, spans) in truth.items()}
