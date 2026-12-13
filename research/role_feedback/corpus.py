"""Inputs for MTOP or MASSIVE, with explicitly requested target columns and byte offsets."""

from dataclasses import dataclass
from hashlib import file_digest
import json
from unicodedata import normalize
from zipfile import ZipFile

from allocation.corpus import words
from capability_lab.experiment import check, signature
from role_memory.corpus import Line, block

MTOP_SHA256 = "0c086500aed2ed48d3df383c91664b152e4a46e2adef6a635fa16d508ebaec0b"


@dataclass(frozen=True)
class Request(Line):
    @property
    def group(self):
        return " ".join(words(self.text)) or super().group


def parse_mtop(raw, labels=False):
    fields = raw.split(b"\t")
    check(len(fields) == 8, "wrong MTOP row width")
    key = fields[0].decode("ascii")
    text = fields[3]
    meta = json.loads(fields[7])
    left = []
    right = []
    offsets = []
    terms = []
    prev = 0
    position = 0
    for term, s in zip(meta["tokens"], meta["tokenSpans"], strict=True):
        a, b = s["start"], s["start"] + s["length"]
        check(prev <= a < b <= len(text) and term.encode("utf8") == text[a:b], "broken token")
        position += len(text[prev:a].decode("utf8"))
        offsets.append((position, position + len(term)))
        terms.append(normalize("NFC", term).casefold())
        left.append(a)
        right.append(b)
        prev = b
        position += len(term)
    check(terms and key, "empty input")
    q = Request(key, text.decode("utf8"), tuple(terms), tuple(offsets))
    if not labels:
        return q, None, None
    label = fields[1].decode("utf8")
    check(label.startswith("IN:"), "wrong target")
    spans = []
    for entry in fields[2].decode("utf8").split(",") if fields[2] else []:
        a, b, r = entry.split(":", 2)
        i, j = left.index(int(a)), right.index(int(b)) + 1
        check(r.startswith("SL:") and i < j, "invalid span")
        spans.append((i, j, r[3:]))
    # The target is a set. Some training spans are out of order or duplicated.
    spans = sorted(set(spans))
    return q, (label[3:], spans), fields[6].count(b"[IN:") > 1


def mtop(path, part, labels):
    with path.open("rb") as f:
        check(file_digest(f, "sha256").hexdigest() == MTOP_SHA256, "unexpected MTOP archive")
    with ZipFile(path) as z:
        with z.open(f"mtop/de/{part}.txt") as source:
            parsed = [parse_mtop(raw.rstrip(b"\r\n"), labels) for raw in source]
    lines = [q for q, _, _ in parsed]
    check(lines and len({q.key for q in lines}) == len(lines), "duplicate MTOP key")
    if not labels:
        return lines, None, None
    return (
        lines,
        {q.key: info for q, info, _ in parsed},
        {q.key for q, _, nested in parsed if nested},
    )


def sample(path, part, labels=False):
    check(part in ("train", "eval", "test"), "split")
    if path.is_file():
        return mtop(path, part, labels)
    lines, names, truth = block(path, "validation" if part == "eval" else part, labels)
    if not labels:
        return lines, None, None
    return lines, {key: (names[i], spans) for key, (i, spans) in truth.items()}, set()


def training(path):
    lines, truth, _ = sample(path, "train", True)
    intents = sorted({y for y, _ in truth.values()}) if path.is_file() else block(path, "train")[1]
    roles = sorted({r for _, spans in truth.values() for _, _, r in spans})
    labels = {k: (intents.index(y), spans) for k, (y, spans) in truth.items()}
    if path.is_file():
        check(
            (len(lines), sum(len(q.terms) for q in lines), len(intents), len(roles))
            == (13424, 106963, 113, 74),
            "training count",
        )
    return lines, intents, roles, labels


def fingerprint(lines):
    return signature([(q.key, q.text, q.terms, q.offsets) for q in lines])


def subsets(path, lines, nested):
    prior = set()
    ids = set()
    for part in ("train", "eval"):
        old, _, _ = sample(path, part)
        prior.update(q.group for q in old)
        ids.update(q.key for q in old)
    check(ids.isdisjoint(q.key for q in lines), "test identifier overlap")
    strict = []
    for i, q in enumerate(lines):
        if q.group not in prior:
            strict.append(i)
            prior.add(q.group)
    result = {"all": list(range(len(lines))), "strict": strict}
    if nested:
        result["nested"] = [i for i, q in enumerate(lines) if q.key in nested]
        result["flat"] = [i for i, q in enumerate(lines) if q.key not in nested]
    return result
