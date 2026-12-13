"""Cross-check every sealed relay transition and all 33 protective thresholds in Lean."""

import argparse
from pathlib import Path
import subprocess
from capability_lab.experiment import check
from corroboration.evaluate import read


def verify(math, folder, out):
    report = read(folder / "report.json")
    data = report["all"]
    _, gain, hold = report["settings"]["typed"]
    rows = folder / "trials.csv"
    cmd = [
        "lake",
        "env",
        "lean",
        "-DwarningAsError=true",
        "--run",
        "research/validation/ReplayRoleFeedback.lean",
    ]

    def run(file):
        return subprocess.run(
            [*cmd, str(file.resolve()), str(gain), str(hold)],
            cwd=math,
            capture_output=True,
            text=True,
        )

    replay = run(rows)
    check(replay.returncode == 0, replay.stdout + replay.stderr)
    results, stats = data["results"], data["paired"]["typed vs silent"]
    bound = data["bound"]
    expected = [
        [
            "summary",
            results["silent"]["n"],
            results["silent"]["full"],
            bound["available"],
            results["typed"]["full"],
            stats["won"],
            stats["lost"],
            data["states"].get("cycle", 0),
            results["stable_matched"]["full"],
        ]
    ]
    for g in range(33):
        score = bound["gains"][str(g)]
        expected.append(["guard", g, score["guard"], score["reachable"], 0])
    check(
        replay.stdout.splitlines() == [",".join(map(str, row)) for row in expected],
        "different Lean counts",
    )
    (out / "replay.csv").write_text(replay.stdout)
    altered = rows.read_text().splitlines()
    fields = altered[0].split(",")
    fields[5] = str(1 - int(fields[5]))
    altered[0] = ",".join(fields)
    fake = out / "altered.csv"
    fake.write_text("\n".join(altered) + "\n")
    bad = run(fake)
    check(
        bad.returncode != 0 and "inconsistent feedback" in bad.stdout + bad.stderr,
        "negative control failed",
    )
    print(replay.stdout.splitlines()[0], "all thresholds verified, flipped bit rejected")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("math", "folder", "out"):
        p.add_argument(name, type=Path)
    verify(**vars(p.parse_args()))
