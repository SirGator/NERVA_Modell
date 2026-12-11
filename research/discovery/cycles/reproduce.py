"""Fresh induction, separate scoring, and exact comparison to both studies."""
from pathlib import Path
from tempfile import TemporaryDirectory

from . import challenge, train

ROOT = Path(__file__).parent


def check(directory, relative):
    if (directory / relative).read_bytes() != (ROOT / relative).read_bytes():
        raise ValueError(f"{relative} differs from the frozen run")
    print("verified", relative, flush=True)


def run(directory):
    trials, tests = directory / "results", directory / "challenges"
    trials.mkdir()
    tests.mkdir()
    train.run(trials / "trials.jsonl")
    challenge.run(tests)
    for relative in ("results/trials.jsonl", "challenges/original.jsonl",
                     "challenges/replication.jsonl"):
        check(directory, relative)
    # Reveal the checksums and load the external evaluator only after both runs.
    for folder in (trials, tests):
        (folder / "SHA256SUMS").write_bytes((ROOT / folder.name / "SHA256SUMS").read_bytes())
    from . import assess, evaluate
    evaluate.run(trials)
    assess.run(directory)
    for relative in ("results/outcomes.csv", "results/summary.csv", "challenges/outcomes.csv",
                     "challenges/baseline.csv", "challenges/budgets.csv"):
        check(directory, relative)


if __name__ == "__main__":
    with TemporaryDirectory() as output:
        run(Path(output))
