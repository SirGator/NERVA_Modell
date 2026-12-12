"""Induce a module from the next line-oriented set sensor."""
import argparse
from pathlib import Path

from ..cycles.protocol import endpoint
from ..motor.act import MOTOR
from .agent import edit, load
from .language import Space


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("kind", choices=("pairs", "names"))
    parser.add_argument("sensor", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    if not args.sensor:
        parser.error("a measurement command is required")
    project = args.project
    project.mkdir(exist_ok=True, parents=True)
    patterns, known, parent = load(project)
    space = Space(args.kind, patterns, known)
    folder = project / f"task_{len(known):03}"

    def log(i, text, n):
        print(f"{folder.name} draft {i} after {n} observations", flush=True)

    with endpoint(args.sensor) as sensor, endpoint([MOTOR]) as motor:
        saved = edit(folder, space, parent, sensor, motor, on_change=log)
    print(folder / "solution.py", len(saved["records"]), "observations", flush=True)


if __name__ == "__main__":
    main()
