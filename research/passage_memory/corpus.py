"""Only the trainer and evaluator may request labels. Models see two strings."""
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
import re

FILES = {
    "train": "319334092605ed9ade8a1e6535584debb2e99def474697417a06ad4a455bf0ec",
    "test": "c154513e016e73e4e32b46b48010f24a435ad7b0e96cc3858cfc20c7d29649bc",
}
WORD = re.compile(r"\d+|[^\W\d_]+|[^\w\s]|_", flags=re.UNICODE)


def check(ok, error):
    if not ok:
        raise ValueError(error)


def digest(s):
    return sha256(s.encode("utf-8")).hexdigest()


def verify(path, expected):
    check(sha256(path.read_bytes()).hexdigest()==expected,"incorrect source: "+str(path))


@dataclass(frozen=True)
class Input:
    context: str
    question: str


@dataclass(frozen=True)
class Example:
    identity: int
    prompt: Input
    targets: tuple[tuple[str,int], ...]


def words(text):
    return [(m.group(0),m.start(),m.end()) for m in WORD.finditer(text)]


def article(ctx):
    return ctx.split("\n",1)[0].strip().casefold()


def partition(ctx):
    return "dev" if int(digest(article(ctx))[:8],16)%10==0 else "fit"


def read(base, split, labels=False):
    import pyarrow.parquet as pq
    check(split in ("fit","dev","train","test"),"unknown split")
    source = "test" if split=="test" else "train"
    path = Path(base)/(source+".parquet")
    verify(path,FILES[source])
    columns = ["id","context","question"]+(["answers"] if labels else [])
    table = pq.read_table(path,columns=columns)
    rows = []
    for r in table.to_pylist():
        ctx = r["context"]
        if split in ("fit","dev") and partition(ctx)!=split:
            continue
        targets = ()
        if labels:
            a = r["answers"]
            targets = tuple(zip(a["text"],a["answer_start"],strict=True))
            check(len(targets)>0,"no references")
        rows.append(Example(r["id"],Input(ctx,r["question"]),targets))
    check(len({r.identity for r in rows})==len(rows),"duplicate identity")
    return rows
