"""Cross-check replay artifacts against the pre-relations migration results."""

import argparse
import json
from hashlib import sha256
from pathlib import Path


def check(folder):
    expected = json.loads(Path(__file__).with_name("migration.json").read_bytes())
    early = {}
    for path in (folder / "lr72").rglob("*.csv"):
        name = path.stem if path.parent == folder / "lr72" else path.parent.name
        if name in early:
            raise ValueError(f"duplicate LR-0072 table {name}")
        early[name] = sha256(path.read_bytes()).hexdigest()
    if early != expected["lr72"]:
        raise ValueError("LR-0072 table inventory or content changed")
    for path, digest in expected["lr73"].items():
        if sha256((folder / "lr73" / path).read_bytes()).hexdigest() != digest:
            raise ValueError(f"LR-0073 content changed in {path}")
    series = {
        file.parent.name: json.loads(file.read_bytes())
        for file in (folder / "lr74").glob("*/verified.json")
    }
    if series != expected["lr74"]:
        raise ValueError("LR-0074 series inventory or verified trial digests changed")
    count = sum(item["verified"] for item in series.values())
    print(f"Framework replay OK, {len(early)} + {len(expected['lr73'])} tables and {count} runs")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    check(parser.parse_args().folder)
