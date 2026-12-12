"""Translate recovered code into Lean. No solver or reference enumerator here."""
from hashlib import sha256
from pathlib import Path
import sys

from .agent import load
from .check_patch import recover
from .program import Space


def render(term, tests):
    if isinstance(term, (int, str)):
        if term not in (0, 1, "state", "item", "first"):
            raise ValueError(term)
        return str(term)
    op, a, b = term
    x, y = render(a, tests), render(b, tests)
    if op in ("+", "-"):
        return f"({x} {op} {y})"
    _, left, right, yes, no = tests[op]
    args = {"state": x, "item": y}
    return f"(if {args[left]} < {args[right]} then {args[yes]} else {args[no]})"


def emit(root):
    space, _ = load(root)
    programs = space.known[len(Space(space.tests).known):]
    manifest = sha256((root / "SHA256SUMS").read_bytes()).hexdigest()
    lines = ["-- Compiled from the frozen register programs, SHA-256 of manifest " + manifest,
             "namespace Research.Generated", "",
             "def trace (f : Int → Int → Int) (s : Int) : List Int → List Int",
             "  | [] => []",
             "  | x :: xs => f s x :: trace f (f s x) xs", "",
             "def reduce (f : Int → Int → Int) : List Int → Option Int",
             "  | [] => none", "  | x :: xs => some ((x :: xs).foldl f x)", ""]
    for i, program in enumerate(programs):
        tag, *args = program
        if tag == "scan" and args[0] == 0:
            expr = render(args[1], space.tests)
            lines += [f"def step{i} (state item : Int) : Int := {expr}",
                      f"def solve{i} (xs : List Int) : Option Int :=",
                      f"  if xs.isEmpty then none else some (xs.foldl step{i} 0)", ""]
        elif tag == "pipe" and args[1][:2] == ("scan", "first"):
            source = programs.index(args[0])
            if args[0][:2] != ("scan", 0):
                raise ValueError(program)
            expr = render(args[1][2], space.tests)
            lines += [f"def step{i} (state item : Int) : Int := {expr}",
                      f"def solve{i} (xs : List Int) : Option Int :=",
                      f"  reduce step{i} (trace step{source} 0 xs)", ""]
        elif tag == "join" and args[0] in ("+", "-"):
            op, a, b = args
            lines += [f"def solve{i} (xs : List Int) : Option Int := do",
                      f"  let a ← solve{programs.index(a)} xs",
                      f"  let b ← solve{programs.index(b)} xs", f"  pure (a {op} b)", ""]
        else:
            raise ValueError(program)
    fingerprint, patch = recover(root.parent)
    if patch[0] != "pipe" or patch[1][0] != "join":
        raise ValueError("unsupported repair")
    _, op, left, right = patch[1]
    if any(p[:2] != ("scan", 0) or p[2] not in ("item", "first", 0, 1) for p in (left, right)):
        raise ValueError("expected pointwise inputs")
    expr = render((op, left[2], right[2]), space.tests)
    lines += ["-- SHA-256 of installed repair manifest " + fingerprint,
              "def patch : List Int → Option Int", "  | [] => none",
              f"  | first :: xs => solve{programs.index(patch[2])} ((first :: xs).map fun item => {expr})",
              ""]
    fingerprint, gauge = recover(root.parent / "level", "gauge.py", root)
    if gauge[0] != "pipe" or gauge[1][0] != "join" or gauge[1][3] != ("scan", 0, "item"):
        raise ValueError("unsupported time-dependent repair")
    _, op, left, _ = gauge[1]
    right = gauge[2]
    if left[:2] != ("scan", "first") or left != right:
        raise ValueError("expected two occurrences of the same fold")
    reducer = render(left[2], space.tests)
    difference = render((op, "state", "item"), space.tests)
    lines += ["-- SHA-256 of gauge repair manifest " + fingerprint,
              f"def levelStep (state item : Int) : Int := {reducer}",
              f"def gap (state item : Int) : Int := {difference}",
              "def gauge : List Int → Option Int", "  | [] => none",
              "  | first :: xs => reduce levelStep (List.zipWith gap",
              "      (trace levelStep first (first :: xs)) (first :: xs))", ""]
    return "\n".join(lines + ["end Research.Generated", ""])


if __name__ == "__main__":
    print(emit(Path(sys.argv[1])), end="")
