"""Repair one list-to-integer function from public examples in a trusted local project."""
import argparse
import ast
from functools import lru_cache
from itertools import product
import json
import os
from pathlib import Path
import random
import shutil
import stat
import subprocess
import sys
import tempfile

from ..cycles.protocol import endpoint
from ..engine import Inconclusive
from ..motor.act import MOTOR
from .agent import BUDGET, Population, choose, disagreement, load
from .compiler import execute, source
from .program import OPS, Space

HERE = Path(__file__).parent


class RepairSpace(Space):
    max_depth = 3

    @lru_cache(maxsize=8)
    def layer(self, depth):
        if depth < 3:
            return super().layer(depth)
        # Feed any combined stream, or a pipeline of two streams, into
        # any recalled operation. Inputs are ordered, not task-specific.
        terms = []
        for a, b, c in product(self.known, repeat=3):
            terms.append(("pipe", ("pipe", a, b), c))
            terms.extend(("pipe", ("join", op, a, b), c) for op in OPS)
        return tuple(terms)


def replace_function(original, name, generated):
    text = original.decode("utf-8")
    tree = ast.parse(text)
    found = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == name]
    if len(found) != 1:
        raise ValueError("expected one top-level function with this name")
    function = found[0]
    params = function.args
    args = params.posonlyargs + params.args
    if (len(args) != 1 or params.kwonlyargs or params.vararg or params.kwarg
            or function.decorator_list or args[0].arg == "enumerate"):
        raise ValueError("expected one list argument and no decorators")
    body = function.body[1:] if ast.get_docstring(function) is not None else function.body
    if not body or body[0].lineno <= function.lineno:
        raise ValueError("expected a multiline function body")
    lines = text.splitlines(keepends=True)
    first, last = body[0].lineno - 1, body[-1].end_lineno
    indent = lines[first][:body[0].col_offset]
    if not indent.isspace():
        raise ValueError("cannot safely replace inline statements")
    newline = "\r\n" if lines[first].endswith("\r\n") else "\n"
    replacement = generated.splitlines()[1:]
    if args[0].arg != "values":
        replacement.insert(0, "    values = " + args[0].arg)
    lines[first:last] = [indent + line[4:] + newline for line in replacement]
    changed = "".join(lines)
    compile(changed, "<candidate>", "exec")
    return changed.encode("utf-8")


def suite(module, candidate, check):
    # Only an explicitly requested local test runs project code. Use a copy
    # so a failing test cannot install the candidate in the original file.
    if not check or Path(check).name != check or not check.endswith(".py"):
        raise ValueError("expected the name of a trusted test file next to the module")
    with tempfile.TemporaryDirectory() as output:
        copy = Path(output) / "project"
        shutil.copytree(module.parent, copy, symlinks=True, ignore=shutil.ignore_patterns(
            ".git", ".venv", "__pycache__", "target", "node_modules"))
        (copy / module.name).write_bytes(candidate)
        proc = subprocess.run([sys.executable, "-I", "-B", "-S", "-m", "unittest",
                               "discover", "-s", ".", "-p", check],
                              cwd=copy, capture_output=True, text=True, timeout=30)
        if "Ran 0 tests" in proc.stderr or "Ran " not in proc.stderr:
            raise RuntimeError("no tests were executed")
        return proc.returncode == 0


def install(path, original, candidate):
    temp = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as out:
            temp = Path(out.name)
            out.write(candidate)
        temp.chmod(stat.S_IMODE(path.stat().st_mode))
        if path.is_symlink() or path.read_bytes() != original:
            raise ValueError("file changed while testing")
        os.replace(temp, path)
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)


def examples(path):
    data = json.loads(path.read_text())
    values = {}
    for xs, y in data:
        if (not isinstance(xs, list) or not xs or not all(type(v) is int for v in xs)
                or type(y) is not int):
            raise ValueError("expected [nonempty integer list, integer] examples")
        if values.setdefault(tuple(xs), y) != y:
            raise ValueError("contradictory examples")
    if not 1 <= len(values) <= BUDGET:
        raise ValueError(f"expected between one and {BUDGET} different observations")
    return values


def repair(module, name, data, report, *, project=HERE / "frozen", apply=False, check=None):
    if module.is_symlink() or not module.is_file():
        raise ValueError("expected a regular source file")
    original = module.read_bytes()
    settings = examples(data)
    saved, parent = load(project)
    space = RepairSpace(saved.tests, saved.known)
    pop = Population(space, False, 3)
    rng = random.Random(237901)
    seen = set()
    report.mkdir()
    path = report / "solution.py"
    path.write_text(source(pop.draft, space.tests))
    (report / "original.py").write_bytes(original)
    before = suite(module, original, check) if check else None
    if before:
        raise Inconclusive("the requested test suite already passes")
    version = 0
    with endpoint([MOTOR]) as motor:
        while len(seen) < len(settings):
            row = choose(pop, motor, path, rng, seen, examples=settings)
            key = tuple(row["input"])
            seen.add(key)
            row.update(version=version, observed=settings[key])
            previous = pop.draft
            pop.update(row)
            if pop.draft != previous:
                (report / f"draft_{version:02}.py").write_bytes(path.read_bytes())
                version += 1
                path.write_text(source(pop.draft, space.tests))
                results = execute(path, pop.draft, space.tests, [r["input"] for r in pop.records])[0]
                if results != [r["observed"] for r in pop.records]:
                    raise RuntimeError("correction lost previous observations")
    if disagreement(pop, seen) is not None:
        raise Inconclusive("public examples leave distinguishable programs")
    if execute(path, pop.draft, space.tests, list(settings))[0] != list(settings.values()):
        raise RuntimeError("generated code failed a public example")
    candidate = replace_function(original, name, path.read_text())
    (report / "candidate.py").write_bytes(candidate)
    after = suite(module, candidate, check) if check else None
    result = dict(before=before, after=after, function=name, versions=version + 1,
                  memory=pop.memory(parent))
    (report / "report.json").write_text(json.dumps(result, sort_keys=True, separators=(",", ":")) + "\n")
    if after is False:
        raise Inconclusive("project checks failed, original preserved")
    if apply:
        install(module, original, candidate)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("module", type=Path)
    parser.add_argument("function")
    parser.add_argument("examples", type=Path)
    parser.add_argument("report", type=Path, help="new directory for the original, patches and evidence")
    parser.add_argument("--project", type=Path, default=HERE / "frozen")
    parser.add_argument("--check", help="run a trusted unittest file from the module directory")
    parser.add_argument("--apply", action="store_true", help="atomically replace the checked function")
    args = parser.parse_args()
    result = repair(args.module, args.function, args.examples, args.report,
                    project=args.project, apply=args.apply, check=args.check)
    print("versions", result["versions"], "tests", result["before"], "->", result["after"])
