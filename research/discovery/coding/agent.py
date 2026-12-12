"""An editor with a measured input/output interface. It never imports a task."""
from itertools import product
import json
import random

from ..engine import BASE, Inconclusive, digest, present
from ..lab.learner import encode, layer, read, restore
from .compiler import execute, source
from .program import Space, comparisons

BUDGET = 32


def load(directory):
    tests = comparisons()
    known, history = [], []
    for file in sorted(directory.glob("*/memory.json")):
        saved = json.loads(file.read_text())
        if saved["parent"] != digest(history):
            raise ValueError("history changed")
        space = Space(tests, known)
        programs, _, active = restore(space, saved)
        program = programs[active[0]]
        if source(program, tests) != (file.parent / "solution.py").read_text():
            raise ValueError("stored code and spike readout disagree")
        known.append(program)
        history.append(digest(saved))
    return Space(tests, known), digest(history)


class Population:
    def __init__(self, space, frozen, limit):
        self.space = space
        self.frozen = frozen
        self.limit = limit
        self.records = []
        self.expansions = []
        self.reset(0)

    def reset(self, depth):
        self.depth = depth
        self.programs = layer(self.space, depth)
        self.active = list(range(len(self.programs)))
        self.weights = [BASE] * (len(self.programs) + 1)
        self.previous = BASE

    @property
    def draft(self):
        return self.programs[self.active[0]]

    def stimulate(self, row):
        forecasts = [self.space.evaluate(p, row["input"]) for p in self.programs]
        self.present_word(forecasts, row["observed"])
        self.active = read(self.weights, self.previous)

    def present_word(self, forecasts, observed):
        if not all(type(v) is int and -32768 <= v < 32768 for v in [*forecasts, observed]):
            raise Inconclusive("measurement exceeds sensory range")
        self.previous = self.weights[-1]
        self.weights = present(forecasts, observed, self.weights, self.frozen)
        if self.weights[-1] <= self.previous:
            raise Inconclusive("plasticity absent", self.records)

    def update(self, row):
        self.records.append(row)
        self.stimulate(row)
        while not self.active:
            if self.depth >= self.limit:
                raise Inconclusive("no consistent program within the grammar", self.records)
            self.reset(self.depth + 1)
            for record in self.records:
                self.stimulate(record)
            self.expansions.append(dict(after=len(self.records), depth=self.depth,
                                        generated=len(self.programs), survivors=len(self.active)))
        row.update(depth=self.depth, survivors=len(self.active))

    def memory(self, parent):
        return dict(version=1, parent=parent, records=self.records, evidence=digest(self.records),
                    expansions=self.expansions, depth=self.depth, catalog=digest(self.programs),
                    network=encode(self.weights), previous=self.previous, selected=self.draft)


def random_input(rng, n):
    return [rng.randint(-3, 3) for _ in range(n)]


def disagreement(pop, seen):
    """Ask the live programs where they differ. No access to measurements."""
    if len(pop.active) == 1:
        return None
    rng = random.Random(9711)
    pool = [list(t) for n in range(1, 7) for t in product((-2, 0, 3), repeat=n)]
    pool += [random_input(rng, rng.randint(2, 6)) for _ in range(128)]
    for xs in pool:
        if tuple(xs) in seen:
            continue
        baseline = pop.space.evaluate(pop.draft, xs)
        for i in pop.active[1:]:
            if pop.space.evaluate(pop.programs[i], xs) != baseline:
                return xs, i
    return None


def choose(pop, motor, path, rng, seen, conflict=None, *, examples=None):
    n = len(pop.records)
    inputs = []
    cells = [pop.active[0]]
    if conflict:
        xs, other = conflict
        inputs.append(xs)
        cells.append(other)
    if examples is not None:
        available = [list(xs) for xs in examples if xs not in seen]
        inputs = rng.sample(available, min(6, len(available)))
        inputs += rng.choices(available, k=6 - len(inputs))
    while len(inputs) < 6:
        length = n + 1 if n < 6 else rng.randint(2, 6)
        xs = random_input(rng, length)
        if tuple(xs) not in seen and xs not in inputs:
            inputs.append(xs)
    remaining = [i for i in pop.active if i not in cells]
    cells.extend(rng.sample(remaining, min(len(remaining), 8 - len(cells))))
    cells.extend(rng.choices(pop.active, k=8 - len(cells)))
    programs = [pop.programs[i] for i in cells]
    predictions = execute(path, pop.draft, pop.space.tests, inputs, programs[1:])
    # Assign equality classes independently within each experiment. No order
    # or information about the measured value enters the motor projection.
    table = []
    for outputs in zip(*predictions, strict=True):
        table.append([outputs.index(value) for value in outputs])
    offsets = rng.sample(range(6), 6)
    choice = motor(dict(request="panel", values=table, offsets=offsets))
    x = choice["action"]
    return dict(input=inputs[x], predicted=predictions[0][x], candidates=cells,
                inputs=inputs, times=choice["times"], offsets=offsets, action=x,
                before=pop.depth)


def edit(folder, space, parent, measure, motor, *, frozen=False, limit=2):
    folder.mkdir()
    path = folder / "solution.py"
    pop = Population(space, frozen, limit)
    rng = random.Random(237901)
    seen = set()
    version = 0

    def write():
        text = source(pop.draft, space.tests)
        (folder / f"draft_{version:02}.py").write_text(text)
        path.write_text(text)
        replay = [row["input"] for row in pop.records]
        if replay:
            outputs = execute(path, pop.draft, space.tests, replay)[0]
            if outputs != [row["observed"] for row in pop.records]:
                raise RuntimeError("generated correction lost prior evidence")

    write()
    while True:
        conflict = disagreement(pop, seen) if len(seen) >= 12 else None
        if not conflict and len(seen) >= 12:
            break
        if len(seen) == BUDGET:
            raise Inconclusive("unresolved experimental disagreement", pop.records)
        row = choose(pop, motor, path, rng, seen, conflict)
        seen.add(tuple(row["input"]))
        old = pop.draft
        row.update(version=version, observed=measure(row["input"]))
        pop.update(row)
        if pop.draft != old:
            version += 1
            write()
        if row["predicted"] != row["observed"] and pop.draft == old:
            raise RuntimeError("failed to revise contradicted code")
    inputs = [r["input"] for r in pop.records]
    if execute(path, pop.draft, space.tests, inputs)[0] != [r["observed"] for r in pop.records]:
        raise RuntimeError("final replay failed")
    memory = pop.memory(parent)
    with (folder / "memory.json").open("x") as f:
        print(json.dumps(memory, sort_keys=True, separators=(",", ":")), file=f)
    return memory
