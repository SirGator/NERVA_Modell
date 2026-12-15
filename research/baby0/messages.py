"""Read only text explicitly posted from the local isolated guest."""

import argparse
import json
import time
from pathlib import Path

from .state import safe_folder


def messages(folder, follow):
    safe_folder(folder)
    with (folder / "journal.jsonl").open("rb") as stream:
        while True:
            position = stream.tell()
            line = stream.readline()
            if not line.endswith(b"\n"):
                if not follow:
                    break
                if stream.seek(0, 2) < position:
                    raise RuntimeError("session restored, reopen the local transcript")
                stream.seek(position)
                time.sleep(0.25)
                continue
            row = json.loads(line)
            text = row.get("event", {}).get("post")
            if text and len(text) <= 48 and not text.strip("ab"):
                origin = "Modell" if row["kind"] == "live" else "Bedienung"
                yield row["step"], origin, text


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("--follow", action="store_true")
    args = p.parse_args()
    for message in messages(args.folder, args.follow):
        print(*message, flush=True)
