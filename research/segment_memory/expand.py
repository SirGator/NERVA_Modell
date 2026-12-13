"""Bounded recursive reuse of a shared NERVA role reader, without target fields."""

from capability_lab.choice import call
from capability_lab.experiment import check, read, signature
from corroboration.evaluate import read as load
from allocation.freeze import verify
from role_feedback.fit import summary
from role_memory.signals import currents, extract
from .teach import addresses, local, VIEWS
from .trees import node, literal, nested, freeze

THRESHOLDS = (-0.75, -0.5, -0.25, 0.0, 0.25, 0.5, 0.75)


def initial(lines, answers, names):
    states = []
    for q, (i, marks) in zip(lines, answers, strict=True):
        check(i is None or 0 <= i < len(names), "wrong intent")
        root = names[i] if i is not None else ""
        slots = []
        prev = 0
        for a, b, r in marks:
            check(prev <= a < b <= len(q.terms), "wrong boundary")
            slots.append((root, r, q.terms[a:b]))
            prev = b
        states.append((root, slots))
    return states


def plain(states):
    return [node(root, [literal(r, value) for _, r, value in keys]) for root, keys in states]


def lookup(folder, states):
    table = read(folder / "memory.json.gz")
    check(signature(table) == load(folder / "training.json")["memory"], "changed memory")
    memory = dict(freeze(table))

    def fill(key):
        child = memory.get(key)
        return nested(key[1], child) if child else literal(key[1], key[2])

    return [node(root, [fill(key) for key in keys]) for root, keys in states]


def scores(binary, net, keys):
    qs = addresses(keys, net["mode"], net["vocab"])
    (ans,) = call(binary, "allocate", [dict(op="probe", state=net["state"], probes=qs)])
    verify(net["state"], qs, ans)
    for v in ans["currents"]:
        i = max(range(1, len(v)), key=v.__getitem__)
        yield net["names"][i], v[i] - v[0]


def inside(binary, model, keys, boundaries):
    rows = [local(terms, i) for i, (_, terms) in enumerate(keys)]
    ids = [model["intents"].index(name) for name, _ in keys]
    raw, edges = currents(binary, model, rows, ids)
    parsed = extract(rows, ids, model["names"], raw, edges)
    for (name, terms), (_, parts) in zip(keys, parsed, strict=True):
        boundaries[name, terms] = parts
        yield [(name, r, terms[a:b]) for a, b, r in parts]


class Reader:
    def __init__(self, binary, folder, mode):
        self.binary = binary
        check(mode in VIEWS, "reader")
        info = load(folder / "training.json")
        self.levels = info["counts"]["depth"] - 1
        check(0 <= self.levels <= 16, "unsupported recursion")

        def net(kind):
            obj = read(folder / (kind + ".json.gz"))
            check(summary(obj) == info["files"][kind], "different subrequest model")
            return obj

        self.gate = net(mode)
        self.inside = net("inside")
        check(self.inside["intents"] == self.gate["names"] == info["names"], "intent mismatch")
        self.votes = {}
        self.parts = {}
        self.boundaries = {}

    def prepare(self, states, minimum):
        # Each depth consumes one layer, even for an identical text span.
        keys = {k for _, items in states for k in items}
        for level in range(self.levels):
            if not keys:
                break
            missing = sorted(keys - self.votes.keys())
            if missing:
                self.votes.update(
                    zip(missing, scores(self.binary, self.gate, missing), strict=True)
                )
            requested = {(self.votes[k][0], k[2]) for k in keys if self.votes[k][1] > minimum}
            missing = sorted(requested - self.parts.keys())
            if missing:
                self.parts.update(
                    zip(
                        missing,
                        inside(self.binary, self.inside, missing, self.boundaries),
                        strict=True,
                    )
                )
            keys = {k for pair in requested for k in self.parts[pair]}

    def expand(self, key, cutoff, remaining):
        _, role, value = key
        if remaining and self.votes[key][1] > cutoff:
            name = self.votes[key][0]
            below = self.parts[name, value]
            return nested(role, node(name, [self.expand(k, cutoff, remaining - 1) for k in below]))
        return literal(role, value)

    def decode(self, states, cutoff):
        check(cutoff in THRESHOLDS, "bad threshold")
        self.prepare(states, cutoff)
        return [
            node(root, [self.expand(key, cutoff, self.levels) for key in keys])
            for root, keys in states
        ]


def apply(binary, folder, states, choice):
    if choice["method"] == "plain":
        return plain(states)
    if choice["method"] == "lookup":
        return lookup(folder, states)
    return Reader(binary, folder, choice["method"]).decode(states, choice["cutoff"])
