"""Fetch the five pinned files for the reading experiments, or verify a local copy."""
import argparse
from pathlib import Path
import subprocess
from tempfile import NamedTemporaryFile

from . import corpus, encode, integreat

GERMAN = "https://huggingface.co/datasets/deepset/germanquad/resolve/a2f3a59f0be843fc305d0417d7292ef0b1a66884/plain_text"
MINILM = "https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2/resolve/e8f8c211226b894fcb81acc59f3b34ba3efd5f42"
OTHER = "https://huggingface.co/datasets/digitalfabrik/integreat-qa/resolve/40eda6ebbbcc3fe344b5bc0c38ce03b1e895109b"


def files():
    for label, digest in corpus.FILES.items():
        yield f"{label}.parquet", f"{GERMAN}/{label}/0000.parquet", digest
    for name, digest in encode.FILES.items():
        folder = "onnx/" if name.endswith(".onnx") else ""
        yield "representation/" + name, f"{MINILM}/{folder}{name}", digest
    yield "dataset.json", f"{OTHER}/dataset.json", integreat.DIGEST


def prepare(root, check_only):
    for name, url, expected in files():
        item = root/name
        if not check_only and not item.exists():
            item.parent.mkdir(parents=True, exist_ok=True)
            with NamedTemporaryFile(dir=item.parent) as part:
                subprocess.run(["curl", "--proto", "=https", "--proto-redir", "=https",
                                "--fail", "--silent", "--show-error", "--location",
                                "--retry", "2", "--max-time", "300", "--output", part.name,
                                url], check=True)
                source = Path(part.name)
                corpus.verify(source, expected)
                item.hardlink_to(source)
        corpus.verify(item, expected)
        print(expected, name, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--check-only", action="store_true")
    args = parser.parse_args()
    prepare(args.root, args.check_only)
