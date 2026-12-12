"""Active experiments over labeled graphs. No access to sensor implementations."""
from itertools import product
import json
from pathlib import Path
import random

from ..coding.agent import Population
from ..engine import Inconclusive, digest
from ..lab.learner import read, restore
from ..lab.snapshot import Snapshot
from .compiler import execute, source
from .language import Space, templates

HERE = Path(__file__).parent
# Four 16-bit words per observation at most. Keep the reference below saturation.
LIMIT = 24


def validate(data):
    if not isinstance(data, dict) or set(data) != {"nodes", "edges", "left", "right"}:
        raise ValueError("expected nodes, edges, left, right")
    nodes = data["nodes"]
    if (not all(isinstance(v, list) for v in data.values()) or len(nodes) > 7
            or not all(isinstance(x, str) for x in nodes) or len(set(nodes)) != len(nodes)):
        raise ValueError("expected up to seven distinct node names")
    if any(v not in nodes for v in data["left"] + data["right"]) or any(
            not isinstance(pair, list) or len(pair) != 2 or any(x not in nodes for x in pair)
            for pair in data["edges"]):
        raise ValueError("unknown vertex")


def words(kind, nodes, output):
    """Independent, injective bit masks. No comparison to an observed answer."""
    universe = list(product(nodes, repeat=2)) if kind == "pairs" else nodes
    if not isinstance(output, list):
        raise ValueError("expected a list")
    if kind == "pairs":
        if not all(isinstance(edge, list) and len(edge) == 2 for edge in output):
            raise ValueError("expected pairs")
        output = [tuple(edge) for edge in output]
    if output != sorted(set(output)) or not set(output) <= set(universe):
        raise ValueError("expected a sorted subset without duplicates")
    mask = sum(1 << i for i, member in enumerate(universe) if member in output)
    return [((mask >> i) & 65535) - 32768 for i in range(0, max(1, len(universe)), 16)]


class GraphPopulation(Population):
    def stimulate(self, row):
        data = row["input"]
        validate(data)

        def encode(output):
            return words(self.space.kind, data["nodes"], output)

        observed = encode(row["observed"])
        signals = [encode(self.space.evaluate(p, data)) for p in self.programs]
        for predictions, measurement in zip(zip(*signals, strict=True), observed, strict=True):
            self.present_word(list(predictions), measurement)
        self.active = read(self.weights, self.previous)


def load(folder):
    lab = Snapshot(HERE.parent / "lab/frozen")
    patterns = templates(lab.rules)
    history = [lab.fingerprint]
    known = []
    for i, file in enumerate(sorted(folder.glob("task_*/memory.json"))):
        saved = json.loads(file.read_text())
        if saved["parent"] != digest(history) or file.parent.name != f"task_{i:03}":
            raise ValueError("changed history")
        space = Space(saved["kind"], patterns, tuple(known))
        programs, _, active = restore(space, saved)
        program = programs[active[0]]
        if source(program) != (file.parent / "solution.py").read_text():
            raise ValueError("stored script differs from synaptic readout")
        history.append(digest(saved))
        known.append((space.kind, program))
    return patterns, tuple(known), digest(history)


def graph(rng, n):
    nodes = list("abcdefg"[:n])
    rng.shuffle(nodes)
    edges = list(map(list, zip(nodes, nodes[1:])))
    mode = rng.randrange(4)
    if mode == 0:
        edges = []
    if mode < 3:
        p = rng.random() * 0.5
        edges.extend([a, b] for a, b in product(nodes, repeat=2) if rng.random() < p)
    rng.shuffle(edges)
    rng.shuffle(nodes)

    def subset():
        return rng.sample(nodes, rng.randrange(n + 1))

    return dict(nodes=nodes, edges=edges, left=subset(), right=subset())


def conflict(pop):
    """Look for a distinguishing question. A finite search can miss disagreements."""
    if len(pop.active) == 1:
        return None
    rng = random.Random(5117)
    for n in range(1, 8):
        for _ in range(24):
            data = graph(rng, n)
            prediction = pop.space.evaluate(pop.draft, data)
            for i in pop.active[1:]:
                if pop.space.evaluate(pop.programs[i], data) != prediction:
                    return data, i
    return None


def choose(pop, motor, path, rng, seen, split=None, available=None):
    cells = [pop.active[0]]
    inputs = []
    if split is not None:
        data, other = split
        inputs.append(data)
        cells.append(other)
    if available is not None:
        inputs = rng.sample(available, min(len(available), 6))
        inputs.extend(rng.choices(available, k=6 - len(inputs)))
    while len(inputs) < 6:
        data = graph(rng, min(7, len(seen) + 2))
        if digest(data) not in seen and data not in inputs:
            inputs.append(data)
    remaining = [i for i in pop.active if i not in cells]
    cells.extend(rng.sample(remaining, min(len(remaining), 8 - len(cells))))
    cells.extend(rng.choices(pop.active, k=8 - len(cells)))
    programs = [pop.programs[i] for i in cells]
    predictions = execute(path, programs, inputs)
    panel = [[row.index(y) for y in row] for row in zip(*predictions, strict=True)]
    offsets = rng.sample(range(6), 6)
    choice = motor(dict(request="panel", values=panel, offsets=offsets))
    x = choice["action"]
    return dict(input=inputs[x], predicted=predictions[0][x], candidates=cells,
                inputs=inputs, times=choice["times"], offsets=offsets, action=x,
                before=pop.depth)


def edit(folder, space, parent, measure, motor, *, examples=None, on_change=None):
    if examples is not None:
        for data in examples:
            validate(data)
        if not 1 <= len(set(map(digest, examples))) == len(examples) <= LIMIT:
            raise ValueError("expected 1 to 24 different examples")
    folder.mkdir()
    path = folder / "solution.py"
    pop = GraphPopulation(space, False, space.max_depth)
    rng = random.Random(712109)
    seen = set()
    version = 0

    def write():
        text = source(pop.draft)
        (folder / f"draft_{version:02}.py").write_text(text)
        path.write_text(text)
        outputs = execute(path, [pop.draft], [row["input"] for row in pop.records])[0]
        if outputs != [row["observed"] for row in pop.records]:
            raise RuntimeError("generated correction lost prior evidence")
        if on_change:
            on_change(version, text, len(pop.records))

    write()
    while True:
        split = None
        available = None
        if examples is not None:
            available = [x for x in examples if digest(x) not in seen]
            if not available:
                if conflict(pop):
                    raise Inconclusive("tests leave distinguishable programs", pop.records)
                break
        elif len(seen) >= 12:
            split = conflict(pop)
            if not split:
                break
        if len(seen) >= LIMIT:
            raise Inconclusive("unresolved experimental disagreement", pop.records)
        row = choose(pop, motor, path, rng, seen, split, available)
        seen.add(digest(row["input"]))
        old = pop.draft
        row.update(version=version, observed=measure(row["input"]))
        pop.update(row)
        if pop.draft != old:
            version += 1
            write()
        if row["predicted"] != row["observed"] and pop.draft == old:
            raise RuntimeError("uncorrected prediction")
    if execute(path, [pop.draft], [r["input"] for r in pop.records])[0] != [
            r["observed"] for r in pop.records]:
        raise RuntimeError("final replay failed")
    memory = dict(pop.memory(parent), kind=space.kind)
    (folder / "memory.json").write_text(json.dumps(memory, sort_keys=True, separators=(",", ":")) + "\n")
    return memory
