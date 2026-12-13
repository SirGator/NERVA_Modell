"""MTOP decoupled trees. Keep multiplicity and nesting. Only training needs local alignment."""

from collections import Counter
from itertools import product
from unicodedata import normalize
from zipfile import ZipFile

from capability_lab.experiment import check
from role_feedback.corpus import sample


def literal(role, terms):
    return role, tuple(terms), ()


def nested(role, child):
    return role, (), child


def node(intent, slots):
    return intent, tuple(sorted(slots))


def freeze(x):
    return tuple(map(freeze, x)) if isinstance(x, list) else x


def parse(text):
    words = iter(text.split())

    def read_intent(label):
        check(label.startswith("[IN:") and len(label) > 4, "expected intent")
        children = []
        for head in words:
            if head == "]":
                return node(label[4:], children)
            check(head.startswith("[SL:") and len(head) > 4, "expected role")
            role = head[4:]
            first = next(words)
            if first.startswith("[IN:"):
                children.append(nested(role, read_intent(first)))
                check(next(words) == "]", "multiple child intents")
            else:
                check(first != "]", "empty leaf")
                values = [first]
                for term in words:
                    if term == "]":
                        break
                    check(not term.startswith(("[SL:", "[IN:")), "nonterminal inside a leaf")
                    values.append(term)
                else:
                    raise ValueError("unclosed slot")
                children.append(literal(role, [normalize("NFC", v).casefold() for v in values]))
        raise ValueError("unclosed intent")

    try:
        tree = read_intent(next(words))
    except StopIteration as e:
        raise ValueError("truncated tree") from e
    check(next(words, None) is None, "trailing words")
    return tree


def annotated(data, part):
    check(data.is_file(), "MTOP only")
    lines, truth, has_child = sample(data, part, True)
    with ZipFile(data) as z, z.open("mtop/de/" + part + ".txt") as rows:
        trees = {}
        for q, line in zip(lines, rows, strict=True):
            fields = line.decode("utf8").split("\t")
            tree = parse(fields[6])
            check(
                q.key == fields[0]
                and tree[0] == truth[q.key][0]
                and (depth(tree) > 1) == (q.key in has_child),
                "wrong tree",
            )
            trees[q.key] = tree
    return lines, truth, trees


def depth(tree):
    return 1 + max((depth(child) for _, _, child in tree[1] if child), default=0)


def shape(tree):
    return node(tree[0], ((r, (), shape(child) if child else ()) for r, _, child in tree[1]))


def leaves(tree):
    for _, terms, child in tree[1]:
        if child:
            yield from leaves(child)
        else:
            yield terms


def occurrences(terms, piece):
    n = len(piece)
    return [(a, a + n) for a in range(len(terms) - n + 1) if terms[a : a + n] == piece]


def copyable(terms, tree):
    return all(occurrences(terms, seq) for seq in leaves(tree))


def candidates(terms, child):
    """Smallest covering ranges for non-overlapping sibling alignments."""
    if not child[1]:
        return []
    return sorted(
        {(m[0][0], m[-1][1]) for m in arrangements(terms, child)},
        key=lambda pair: (pair[1] - pair[0], pair[0]),
    )


def arrangements(terms, tree):
    alternatives = []
    for role, values, child in tree[1]:
        places = candidates(terms, child) if child else occurrences(terms, values)
        if not places:
            return
        alternatives.append([(a, b, role, child) for a, b in places])
    for layout in product(*alternatives):
        marks = sorted(layout)
        if all(x[1] <= y[0] for x, y in zip(marks, marks[1:])):
            yield marks


def assign(terms, marks, tree, counts):
    """Place typed children on given outer spans by role, copyability and token overlap."""
    assigned = {}
    for role, _, child in tree[1]:
        if not child:
            continue
        choices = [i for i, (_, _, r) in enumerate(marks) if r == role and i not in assigned]
        if not choices:
            counts["absent_outer"] += 1
            continue
        tokens = Counter(t for part in leaves(child) for t in part)

        def key(i):
            a, b, _ = marks[i]
            values = terms[a:b]
            return (-int(copyable(values, child)), -sum((tokens & Counter(values)).values()), a)

        idx = min(choices, key=key)
        assigned[idx] = child
    return [(*span, assigned.get(i, ())) for i, span in enumerate(marks)]


def lessons(data):
    lines, outer, trees = annotated(data, "train")
    decisions = []
    internal = []
    counts = Counter()

    def visit(parent, terms, children):
        for a, b, r, child in children:
            value = terms[a:b]
            decisions.append((parent, r, value, child))
            if not child:
                continue
            counts["positive"] += 1
            marks = next(arrangements(value, child), None)
            if marks is None:
                counts["unaligned"] += 1
                continue
            internal.append((child[0], value, [(i, j, name) for i, j, name, _ in marks]))
            visit(child[0], value, marks)

    for q in lines:
        tree = trees[q.key]
        counts["has_child"] += depth(tree) > 1
        counts["uncopyable"] += not copyable(q.terms, tree)
        visit(tree[0], q.terms, assign(q.terms, outer[q.key][1], tree, counts))
    counts.update(
        depth=max(map(depth, trees.values())),
        examples=len(lines),
        decisions=len(decisions),
        internal=len(internal),
    )
    return decisions, internal, dict(counts)
