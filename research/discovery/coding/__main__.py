"""Write the next Python module from a local line-oriented numerical sensor."""
import argparse
from pathlib import Path

from ..cycles.protocol import endpoint
from ..motor.act import MOTOR
from .agent import edit, load


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("sensor", nargs=argparse.REMAINDER,
                        help="command reading JSON integer lists and returning integer observations")
    args = parser.parse_args()
    if not args.sensor:
        parser.error("a measurement command is required")
    project = args.project
    project.mkdir(exist_ok=True, parents=True)
    space, parent = load(project)
    index = len(list(project.glob("*/memory.json")))
    folder = project / f"task_{index:03}"
    with endpoint(args.sensor) as sensor, endpoint([MOTOR]) as motor:
        saved = edit(folder, space, parent, sensor, motor)
    print(folder / "solution.py", len(saved["records"]), "observations", flush=True)


if __name__ == "__main__":
    main()
