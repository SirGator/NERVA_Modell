"""Verify recorded four-port outcomes after a protocol-only indexed parser fix."""

import argparse
from pathlib import Path

from baby0.vm import require
from neural_scaling import runner
from temporal_access.study import checksum

from . import study


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    binary = args.binary.resolve()
    previous = runner.load(study.ARCHIVE)
    replay = study.measure(binary)
    require(replay["histories"] == previous["histories"], "four-port histories changed")
    result = {"recorded_host": previous["sources"]["nerva-contextual-motor"],
              "compatible_host": checksum(binary), "histories": len(replay["histories"]),
              "decisions": sum(len(r["rows"]) for r in replay["histories"]),
              "archive": checksum(study.ARCHIVE)}
    path = study.RESULTS / "compatibility.json"
    if args.record:
        require(not path.exists(), "record would replace an earlier compatibility result")
        runner.save(path, result)
    else:
        published = runner.load(path)
        require(all(published[key] == result[key] for key in ("recorded_host", "histories", "decisions", "archive")),
                "recorded compatibility evidence differs")
        print(f"Host SHA-256 {result['compatible_host']}, published corrected SHA-256 {published['compatible_host']}")
    print(f"{result['histories']} four-port histories remain exact")


if __name__ == "__main__":
    main()
