"""Locate and repair a single erroneous Python function in a trusted small project."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from ..cycles.protocol import endpoint
from ..engine import Inconclusive, digest
from ..graphs import agent, language
from ..motor.act import MOTOR
from .repair import install, repair, replace_function, suite

HERE = Path(__file__).resolve().parent


def diagnose(project, check):
    if (not project.is_dir() or Path(check).name != check or not check.endswith(".py")
            or not Path(check).stem.isidentifier() or not (project / check).is_file()
            or (project / check).is_symlink()):
        raise ValueError("specify one trusted unittest file in a project directory")
    with tempfile.TemporaryDirectory() as output:
        copy = Path(output) / "project"
        shutil.copytree(project, copy, symlinks=True, ignore=shutil.ignore_patterns(
            ".git", ".venv", "__pycache__", "target", "node_modules"))
        trace = Path(output) / "trace.json"
        subprocess.run([sys.executable, "-I", "-B", "-S", HERE / "trace_tests.py", check, trace],
                       cwd=copy, capture_output=True, timeout=30, check=True)
        data = json.loads(trace.read_text())
    rows = data["observations"]
    if not data["tests"] or not data["failures"] or data["errors"]:
        raise Inconclusive("expected failing assertions in a runnable test suite")
    # Identity can have several origins, especially for interned small integers.
    # No guessing between call sites or output fields that explain a mismatch.
    suspects = {(r["module"], r["function"], r["field"]) for r in rows
                if r["actual"] != r["expected"]}
    if len(suspects) != 1:
        raise Inconclusive("no unique failing return value")
    filename, name, field = suspects.pop()
    if Path(filename).name != filename or filename == check or not filename.endswith(".py"):
        raise ValueError("invalid module")
    observations = {}
    for row in rows:
        if (row["module"], row["function"], row["field"]) == (filename, name, field):
            data_in = row["input"]
            key = digest(data_in)
            value = (data_in, row["expected"])
            if observations.setdefault(key, value) != value:
                raise Inconclusive("conflicting examples")
    return data, project / filename, name, list(observations.values())


def fix(project, check, report, *, apply=False):
    if report.resolve().is_relative_to(project.resolve()):
        raise ValueError("store the report outside the project")
    data, module, name, examples = diagnose(project.resolve(), check)
    if not module.is_file() or module.is_symlink():
        raise ValueError("expected a regular source file")
    original = module.read_bytes()
    report.mkdir()
    (report / "trace.json").write_text(json.dumps(data, sort_keys=True, indent=2) + "\n")
    folder = report / "evidence"
    if all(isinstance(x, list) and type(y) is int for x, y in examples):
        path = report / "examples.json"
        path.write_text(json.dumps(examples) + "\n")
        result = repair(module, name, path, folder, apply=apply, check=check)
        return dict(module=module.name, function=name, versions=result["versions"], examples=len(examples))

    if not all(isinstance(x, dict) and isinstance(y, list) for x, y in examples):
        raise Inconclusive("unsupported types")
    if suite(module, original, check):
        raise Inconclusive("the uninstrumented suite already passes")
    (report / "original.py").write_bytes(original)
    patterns, known, parent = agent.load(agent.HERE / "frozen")
    space = language.Space("names", patterns, known)
    observed = {digest(x): y for x, y in examples}
    with endpoint([MOTOR]) as motor:
        saved = agent.edit(folder, space, parent, lambda x: observed[digest(x)], motor,
                           examples=[x for x, _ in examples])
    candidate = replace_function(original, name, (folder / "solution.py").read_text())
    (report / "candidate.py").write_bytes(candidate)
    if not suite(module, candidate, check):
        raise Inconclusive("project checks failed, original preserved")
    if apply:
        install(module, original, candidate)
    return dict(module=module.name, function=name, examples=len(examples),
                versions=len(list(folder.glob("draft_*.py"))), depth=saved["depth"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("check", help="trusted unittest filename, executed with local user rights")
    parser.add_argument("report", type=Path, help="new directory outside the trusted project")
    parser.add_argument("--apply", action="store_true", help="install after tests in a copy succeed")
    args = parser.parse_args()
    print(json.dumps(fix(args.project, args.check, args.report, apply=args.apply), sort_keys=True))
