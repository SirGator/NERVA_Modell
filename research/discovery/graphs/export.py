"""Translate all surviving frozen terms to Lean. No prover is used here."""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

from ..coding.repair import replace_function
from ..lab.learner import restore
from .agent import load
from .compiler import source
from .language import Space


def clause(pattern, index):
    first, second, head = pattern
    if len(set(head)) != 2:
        raise ValueError("two different output variables required")
    names = {head[0]: "p.1", head[1]: "p.2"}
    unused, = (set(first) | set(second)) - set(head)
    names[unused] = "m"

    def pair(body):
        return f"({names[body[0]]}, {names[body[1]]})"

    return (f"def clause{index} (a b : Links α) : Links α :=\n"
            f"  {{p | ∃ m, {pair(first)} ∈ a ∧ {pair(second)} ∈ b}}")


def expression(term, patterns, refs):
    if term in refs:
        return refs[term]
    op, *args = term
    atoms = dict(left="l", right="r", edges="e", state="s", nodes="Set.univ",
                 empty="∅", none="∅", id="{p | p.1 = p.2}")
    if op in atoms:
        return atoms[op]
    if op == "rule":
        tag = patterns.index(args.pop(0))
    values = [expression(p, patterns, refs) for p in args]
    if op == "flip":
        return f"(converse {values[0]})"
    a, b = values
    if op == "rule":
        return f"(clause{tag} {a} {b})"
    if op == "grow":
        return f"(FiniteLoop.settle (fun s => {b}) {a})"
    if op == "image":
        return f"(project {a} {b})"
    symbol = {"|": "∪", "&": "∩", "-": "\\"}[op]
    return f"({a} {symbol} {b})"


def translate(root):
    manifest = (root / "SHA256SUMS").read_bytes()
    for entry in manifest.decode().splitlines():
        checksum, name = entry.split("  ", 1)
        if sha256((root / name).read_bytes()).hexdigest() != checksum:
            raise ValueError(f"{name} changed")
    patterns, known, parent = load(root / "frozen")
    paths = sorted((root / "frozen").glob("task_*/memory.json"))
    paths.append(root / "repaired/report/evidence/memory.json")
    out = ["import Research.Model.FiniteLoop\n",
           "-- Generated after freezing, in spike readout order. Manifest SHA-256",
           "-- " + sha256(manifest).hexdigest(),
           "namespace Research.FrozenGraph\n",
           "abbrev Links (α : Type) := Set (α × α)",
           "variable {α : Type}\n",
           "def project (a : Links α) (s : Set α) : Set α := {y | ∃ x ∈ s, (x, y) ∈ a}",
           "def converse (a : Links α) : Links α := {p | (p.2, p.1) ∈ a}\n"]
    out.extend(clause(pattern, i) for i, pattern in enumerate(patterns))
    out.append("\nvariable [Finite α]\n")
    refs = {}
    for i, path in enumerate(paths):
        saved = json.loads(path.read_text())
        programs, _, active = restore(Space(saved["kind"], patterns, known[:i]), saved)
        chosen = programs[active[0]]
        text = source(chosen)
        if (path.parent / "solution.py").read_text() != text:
            raise ValueError("script changed")
        if i == len(known):
            original = (root / "fixture/planner.py").read_bytes()
            if (saved["parent"] != parent or replace_function(original, "rebuild", text)
                    != (root / "repaired/project/planner.py").read_bytes()):
                raise ValueError("changed installed program or ancestry")
        for j, k in enumerate(active):
            expr = expression(programs[k], patterns, refs)
            used = set(re.findall(r"\b[elr]\b", expr))
            e, l, r = (x if x in used else "_" + x for x in "elr")
            args = f"({e} : Links α)"
            if saved["kind"] == "names":
                args += f" ({l} {r} : Set α)"
            out.append(f"noncomputable def task{i}_{j} {args} :=\n  {expr}\n")
        names = "e l r" if saved["kind"] == "names" else "e"
        refs[chosen] = f"(task{i}_0 {names})"
    out.append("end Research.FrozenGraph")
    return "\n".join(out)


if __name__ == "__main__":
    print(translate(Path(sys.argv[1])))
