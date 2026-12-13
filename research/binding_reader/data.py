"""Text windows and offsets. Test annotations stay outside the prediction API."""

from dataclasses import dataclass
from functools import lru_cache
import hashlib
import json
from pathlib import Path
from tokenizers import BertWordPieceTokenizer
from passage_memory import corpus
from context_memory import external

XQUAD = "990b5d746746ed65ed4702ea5f35f99ffa4e2f1c390c07d003642acd937916f9"
VOCAB = "bf186f7fb9cb667d811c08b45ce64d1e8e262277bb053f05d1aef3e9f13039a3"
BASE = "a09ebb3c73601ebcd66fcfc165d32fd00ae2d32a9b3a1da6b8ff6fcd502135a5"
LIMIT = 512
STEP = 160
check = corpus.check


def read(path):
    return json.loads(Path(path).read_bytes())


def write(path, value):
    path = Path(path)
    check(not path.exists(), "file exists")
    temp = path.with_name(path.name + ".part")
    with temp.open("x", encoding="utf-8") as f:
        json.dump(value, f, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
        f.write("\n")
    temp.rename(path)


def digest(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


@dataclass(frozen=True)
class Case:
    key: str
    group: str
    prompt: corpus.Input
    targets: tuple = ()


def examples(path, kind, labels=False, documents=None):
    if kind == "xquad":
        corpus.verify(path, XQUAD)
        result = []
        for doc in read(path)["data"]:
            for passage in doc["paragraphs"]:
                for item in passage["qas"]:
                    targets = (
                        tuple((a["text"], a["answer_start"]) for a in item["answers"])
                        if labels
                        else ()
                    )
                    result.append(
                        Case(
                            str(item["id"]),
                            doc["title"],
                            corpus.Input(passage["context"], item["question"]),
                            targets,
                        )
                    )
        check(len({x.key for x in result}) == len(result) == 1190, "wrong XQuAD split")
        return result
    if kind in ("mlqa", "extra"):
        result = external.mlqa(path, labels=labels, extra=kind == "extra")
        return [Case(x.key, x.article, x.prompt, x.targets) for x in result]
    if kind in ("fit", "dev", "test", "image"):
        result = corpus.read(path, "test" if kind == "image" else kind, labels=labels)
        if kind == "image":
            from visual_reader.pages import data

            _, keys = data(path, "test")
            pages = read(documents)
            check(set(pages) == set(keys.values()), "missing images")
        rows = []
        for r in result:
            text = r.prompt.context
            shown = pages[keys[text]]["text"] if kind == "image" else text
            rows.append(
                Case(
                    str(r.identity),
                    corpus.article(text),
                    corpus.Input(shown, r.prompt.question),
                    r.targets,
                )
            )
        return rows
    raise ValueError(kind)


@dataclass(frozen=True)
class Window:
    ids: tuple
    begin: int
    offsets: tuple
    origin: int

    @property
    def size(self):
        return len(self.offsets)


def starts(n, capacity):
    check(0 < n <= 65536 and STEP <= capacity <= LIMIT, "unsupported document or question length")
    end = max(0, n - capacity)
    return [*range(0, end, STEP), end]


class Tokenizer:
    def __init__(self, folder):
        path = folder / "vocab.txt"
        corpus.verify(path, VOCAB)
        tk = BertWordPieceTokenizer(str(path), lowercase=False, strip_accents=False)
        self.cls = tk.token_to_id("[CLS]")
        self.sep = tk.token_to_id("[SEP]")
        check(
            self.cls == 102 and self.sep == 103 and tk.token_to_id("[PAD]") == 0,
            "unexpected special tokens",
        )
        self.encode = lru_cache(maxsize=256)(lambda s: tk.encode(s, add_special_tokens=False))

    def windows(self, prompt):
        q = self.encode(prompt.question)
        p = self.encode(prompt.context)
        check(q.ids and p.ids, "empty input")
        prefix = (self.cls, *q.ids, self.sep)
        capacity = LIMIT - len(prefix) - 1
        ids, offsets = tuple(p.ids), tuple(p.offsets)
        check(
            all(0 <= a < b <= len(prompt.context) for a, b in offsets), "invalid tokenizer offsets"
        )
        result = []
        for pos in starts(len(ids), capacity):
            span = slice(pos, pos + capacity)
            result.append(Window((*prefix, *ids[span], self.sep), len(prefix), offsets[span], pos))
        return result


def targets(row, windows):
    """Only for training. Enclose overlapping subwords, including partial annotation boundaries."""
    text, start = row.targets[0]
    check(row.prompt.context[start : start + len(text)] == text and text.strip(), "bad target")
    end = start + len(text)
    covered = []
    for w in windows:
        take = [i for i, (a, b) in enumerate(w.offsets) if a < end and start < b]
        if (
            take
            and (
                w.origin == 0
                or w.offsets[0][0] <= start
                or not row.prompt.context[start : w.offsets[0][0]].strip()
            )
            and (
                w is windows[-1]
                or w.offsets[-1][1] >= end
                or not row.prompt.context[w.offsets[-1][1] : end].strip()
            )
        ):
            covered.append((w.begin + take[0], w.begin + take[-1]))
        else:
            covered.append((0, 0))
    check(any(i for i, _ in covered), "annotation outside all windows")
    return covered


def training(path, model):
    tk = Tokenizer(model)
    result = []
    fit = examples(path, "fit", True)
    check(len(fit) == 10541, "training split")
    for row in fit:
        ws = tk.windows(row.prompt)
        result.extend(zip(ws, targets(row, ws), strict=True))
    dev = examples(path, "dev", True)
    check(len(dev) == 977, "development split")
    windows = [tk.windows(row.prompt) for row in dev]
    return result, dev, windows
