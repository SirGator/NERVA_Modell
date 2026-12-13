"""Generate paired transition streams. The answer function is used only by the evaluator."""
from dataclasses import dataclass
import random
import re

ALPHABET = "ABCDEFGHIJKL"
SEEDS = range(71031, 71039)
LENGTHS = (1, 2, 4, 8)
CONDITIONS = ("repeat", "edit")
MODES = ("delta", "add", "frozen", "linear", "open_loop")
INSTRUCTION = """Follow a finite state machine with states A through L.
Each rule line gives current state, input digit, next state. For the same
state and digit the LAST rule always overrides earlier rules.
Each query gives a start state and a string of input digits. Process digits
from left to right, using the newly reached state for the next digit.
For each query print ALL reached states concatenated, excluding the start.
For example if the relevant rules were A 0 B and B 1 C, the query A 01
would give BC. Start fresh at each query. Return exactly one uppercase
letter string on each of eight lines, in query order. No numbering or commentary.
"""


@dataclass(frozen=True)
class Case:
    seed: int
    condition: str
    rules: tuple
    queries: tuple

    def body(self):
        return ("Rules\n"+"\n".join(" ".join(r) for r in self.rules)
                +"\nQueries\n"+"\n".join(" ".join(q) for q in self.queries))

    def prompt(self):
        return INSTRUCTION+"\n"+self.body()+"\nAnswers\n"

    def reference(self):
        table = {(s, op): dest for s, op, dest in self.rules}
        return [walk(table, *q) for q in self.queries]


def walk(table, state, ops):
    out = []
    for op in ops:
        state = table[state, op]
        out.append(state)
    return "".join(out)


def cases(seed):
    rng = random.Random(seed)
    original = [(s, op, t) for op in "01"
                for s, t in zip(ALPHABET, rng.sample(ALPHABET, len(ALPHABET)), strict=True)]
    rng.shuffle(original)
    op = rng.choice("01")
    a, b = rng.sample([r for r in original if r[1] == op], 2)
    versions = [original+[a, b], original+[(a[0], op, b[2]), (b[0], op, a[2])]]
    tables = [{(s, x): t for s, x, t in rules} for rules in versions]
    queries = []
    for n in LENGTHS:
        for changed in (True, False):
            for _ in range(10000):
                q = rng.choice(ALPHABET), "".join(rng.choices("01", k=n))
                if (walk(tables[0], *q) != walk(tables[1], *q)) == changed:
                    queries.append(q)
                    break
            else:
                raise ValueError("could not generate a matched query")
    rng.shuffle(queries)
    return tuple(Case(seed, name, tuple(rules), tuple(queries))
                 for name, rules in zip(CONDITIONS, versions, strict=True))


def parse(text, relaxed=False):
    """No target is consulted, including in the permissive extraction."""
    lines = text.strip().splitlines()
    if relaxed:
        lines = [m.group(1).upper() for line in lines if (m := re.search(
            r"(?<![A-Za-z])([A-La-l]{1,8})[. *\x60]*$", line))]
    return lines if len(lines) == 8 else [""]*8


def score(case, outputs):
    answers = case.reference()
    if len(outputs) != len(answers):
        raise ValueError("expected one response per query")
    return [dict(steps=len(target), exact=out == target,
                 tokens=sum(a == b for a, b in zip(target, out)), answer=target, output=out)
            for target, out in zip(answers, outputs, strict=True)]
