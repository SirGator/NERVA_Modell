"""Read one JSON build plan per line. Output names, not an execution order."""
import json
import sys

from planner import report


def run(lines):
    for line in lines:
        if line.strip():
            print(json.dumps(report(json.loads(line)), ensure_ascii=False), flush=True)


if __name__ == "__main__":
    run(sys.stdin)
