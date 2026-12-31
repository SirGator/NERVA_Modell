"""Reuse the frozen 48-pair input selection on the next sealed copies of free01."""

import json
import os
from argparse import ArgumentParser
from pathlib import Path
from tempfile import TemporaryDirectory

from . import journal, open_line
from .line_information import block
from .line_inputs import BINARY, prepare, simulate
from .open_followup import sealed


def validate(meta, previous, parent_hash, panel):
    if (
        meta["parent_hash"] != parent_hash
        or meta.get("new_environment")
        or meta["native"]["offset"] != previous["native"]["offset"] + meta["observations"]
        or meta["framework_revision"] != panel["framework"]
        or any(meta.get(k) != previous.get(k) for k in ("config", "binary", "iso", "display_awake"))
    ):
        raise ValueError("unsuitable continuation for this panel")


def follow(root, output, binary, service):
    root, output = root.resolve(), output.resolve()
    if output.is_relative_to(root / "guarded"):
        raise ValueError("keep all results outside the primary series")
    output.mkdir(mode=0o700, parents=True, exist_ok=True)
    with TemporaryDirectory() as work:
        folders, meta, images, background, panel = prepare(root, Path(work))
        panel["binary"] = journal.fingerprint(binary)
        manifest = output / "panel.json"
        if manifest.exists():
            if json.loads(manifest.read_bytes()) != panel:
                raise ValueError("panel or probe binary changed")
        else:
            journal.store(manifest, panel)
        parent, previous = folders[-1], meta[-1]
        print("ready", previous["native"]["offset"], flush=True)
        for folder in sealed(root / "guarded", service, start=4):
            current = open_line.lineage(folder)
            validate(current, previous, journal.fingerprint(parent / "meta.json"), panel)
            dest = output / f"{folder.name}.json.gz"
            identity = {
                "model": current["native"]["sha256"],
                "journal": current["journal_sha256"],
                "panel": journal.fingerprint(manifest),
            }
            if dest.exists():
                from .line_history import read

                if read(dest)["source"] != identity:
                    raise ValueError("archived result uses a different source")
            else:
                if journal.fingerprint(binary) != panel["binary"]:
                    raise ValueError("probe executable changed")
                raw = simulate(folder, current, images, background, binary)
                summary = block(raw, panel, current["native"]["offset"])
                journal.store(dest, {"source": identity, "results": summary})
                print(folder.name, summary["offset"], flush=True)
            parent, previous = folder, current


if __name__ == "__main__":
    os.umask(0o077)
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--binary", type=Path, default=BINARY)
    parser.add_argument(
        "--while-active", dest="service", help="local service that publishes sealed summaries"
    )
    follow(**vars(parser.parse_args()))
