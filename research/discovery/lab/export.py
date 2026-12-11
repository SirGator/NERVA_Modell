"""Print the recalled programs and propositions. No Lean process is invoked."""
import sys

from ..export_lean import render
from .grammar import NUMBERS
from .session import TYPES
from .snapshot import Snapshot


def binary(expr, atoms):
    if not isinstance(expr, tuple):
        return atoms[expr]
    op, a, b = expr
    x, y = binary(a, atoms), binary(b, atoms)
    if op == "+":
        return f"({x} + {y})"
    if TYPES[op] != NUMBERS:
        raise ValueError(op)
    return f"({op} {x} {y})"


def emit(snapshot):
    lines = ["-- Export of the frozen lab sessions. No proofs or world implementation.",
             "-- SHA-256 of the manifest " + snapshot.fingerprint,
             "namespace Research.FrozenLab", ""]
    for key, program in snapshot.library.items():
        if TYPES[key] == NUMBERS:
            lines += [f"def {key} (x y : Nat) : Nat :=", "  " + render(program), ""]
        else:
            lines += [f"def {key} (values : List Int) : Option Int :=",
                      "  match values with", "  | [] => none",
                      "  | first :: _ => some " + render(program), ""]
    reducer, expr = snapshot.program
    if reducer not in snapshot.space.reducers:
        raise ValueError("expected a stored list reducer")
    applied = binary(expr, ("p.1", "p.2.1", "p.2.2"))
    lines += ["def stacks (groups : List (Nat × Nat × Nat)) : Option Int :=",
              f"  {reducer} (groups.map fun p => Int.ofNat {applied})", ""]
    def edge(e):
        a, b = e
        return f"({'ABC'[a]} → {'ABC'[b]})"
    clauses = ["((" + " ∧ ".join(map(edge, premises)) + ") → " + edge(head) + ")"
               for premises, head in snapshot.rules]
    if len(clauses) != 6 or len(snapshot.terms) == 0:
        raise ValueError("incomplete statements")
    lines += ["def clauses : Prop := ∀ A B C : Prop,", "  " + " ∧\n  ".join(clauses), ""]
    atoms = {"x": "x", "y": "y", 0: "0", 1: "1"}
    equations = [f"{snapshot.equations.target} x y = {binary(expr, atoms)}"
                 for expr in snapshot.terms]
    lines += ["def identities : Prop := ∀ x y : Nat,", "  " + " ∧\n  ".join(equations),
              "", "end Research.FrozenLab", ""]
    return "\n".join(lines)


if __name__ == "__main__":
    print(emit(Snapshot(sys.argv[1])), end="")
