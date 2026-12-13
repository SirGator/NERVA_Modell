"""Generate all derivations, without the reference or any partition identifier."""

from collections import defaultdict
from functools import lru_cache
from itertools import combinations
import re
from zlib import crc32
from event_memory.network import words
from revision_memory.passages import extract

WIDTH = 262144
BASE = 10000
OPS = (
    "adapted",
    "original",
    "number",
    "count",
    "total",
    "sum",
    "difference",
    "percent",
    "constant",
)
DIGITS = re.compile(r"(?<!\w)(?:[0-9]{1,3}(?:,[0-9]{3})+|[0-9]{1,13})(?:\.[0-9]{1,4})?(?!\w)")
SPELL = {
    w: i
    for i, w in enumerate(
        "zero one two three four five six seven eight nine ten eleven twelve".split()
    )
}
SKIP = set(
    "the to on in of for a an and their he she it his her at be by from was were how what which when who did do does is are had have many much long more less most most than i during there this that or as all".split()
)
ALIASES = {
    "td": "touchdown",
    "tds": "touchdown",
    "fg": "goal",
    "yd": "yard",
    "yds": "yard",
    "%": "percent",
}


@lru_cache(maxsize=60000)
def term(w):
    w = w.casefold()
    if w in ALIASES:
        return ALIASES[w]
    return w[:-1] if len(w) >= 4 and w.endswith("s") and not w.endswith("ss") else w


def parse(s):
    if s.casefold() in SPELL:
        return SPELL[s.casefold()] * BASE
    before, _, after = s.replace(",", "").partition(".")
    return int(before) * BASE + int(after.ljust(4, "0"))


def render(v):
    whole, sub = divmod(abs(v), BASE)
    return ("-" if v < 0 else "") + str(whole) + (f".{sub:04}".rstrip("0") if sub else "")


def scale(n):
    return n if n <= 4 else 5 if n <= 8 else 6 if n <= 15 else 7 if n <= 30 else 8


@lru_cache(maxsize=180000)
def addr(s):
    return crc32(s.encode()) % WIDTH


def signals(items):
    return sorted({addr(s) for s in items})


def quantities(q):
    offset = {a: i for i, (a, _) in enumerate(q["offsets"])}
    stops = {b: i + 1 for i, (_, b) in enumerate(q["offsets"])}
    nums = [
        (offset[m.start()], stops[m.end()], parse(m[0]))
        for m in DIGITS.finditer(q["text"])
        if m.start() in offset and m.end() in stops and len(m[0]) <= 19
    ]
    nums.extend((i, i + 1, parse(w)) for i, w in enumerate(q["tokens"]) if w.casefold() in SPELL)
    return sorted(nums)


def segments(w):
    sections = []
    n = 0
    for i, t in enumerate(w):
        sections.append(n)
        if t in (".", ";", "!", "?") and not (
            i > 0 and i + 1 < len(w) and w[i - 1].isdigit() and w[i + 1].isdigit()
        ):
            n += 1
    return sections


def aspect(v):
    if v % BASE:
        return "fraction"
    t = v // BASE
    if 1000 <= t <= 2100:
        return "year"
    return scale(t)


class Context:
    def __init__(self, q, first, old):
        self.q = q
        self.raw = q["tokens"]
        self.w = [term(t) for t in self.raw]
        self.sections = segments(self.w)
        self.n = len(self.w)
        self.ask = [term(t) for t in words(q["question"]) if t[0].isalnum() or t == "%"]
        self.prefix = " ".join(self.ask[:3])
        self.keys = {v for v in self.ask if v not in SKIP}
        self.hits = defaultdict(list)
        for i, t in enumerate(self.w):
            if t in self.keys:
                self.hits[t].append(i)
        self.shared = self.hits.keys()
        self.sites = [i for i, t in enumerate(self.w) if t in self.keys]
        self.first = first
        self.old = old
        self.nums = quantities(q)
        self.unit = {a: self.after(b) for a, b, v in self.nums}
        self.related = defaultdict(list)
        for s in self.nums:
            self.related[self.unit[s[0]]].append(s)
        globals = [
            "bias",
            "start=" + self.prefix,
            "pair=" + " ".join(self.ask[:2]),
            "len=" + str(scale(len(self.ask))),
            "amounts=" + str(scale(len(self.nums))),
            f"agreement={first['spans'][0] == old['spans'][0]}",
        ]
        for j, t in enumerate(self.ask):
            globals.extend([f"q={t}", f"index{min(5, j)}={t}"])
            if j:
                globals.append(f"bigram={self.ask[j - 1]}/{t}")
            if t in self.hits:
                globals.append(f"freq={t}/{scale(len(self.hits[t]))}")
        self.cues = [signals(globals)]
        self.paths = []
        self.offers = []

    def after(self, b):
        for i in range(b, min(b + 3, self.n)):
            if self.w[i] not in ("-", "–", "—"):
                return self.w[i]
        return ""

    def local(self, a, b):
        near = set(self.w[max(a - 5, 0) : b + 5]) & self.shared
        context = set(self.w[max(a - 13, 0) : b + 13]) & self.shared
        above = self.w[max(0, a - 1) : a]
        right = self.after(b)
        fields = [
            f"near={len(near)}",
            f"context={len(context)}",
            f"all={near == self.shared}",
            f"right={right}",
            f"prev={above[0] if above else ''}",
            f"first={scale(a)}",
            f"last={scale(self.n - b)}",
            f"place={a * 6 // self.n}",
            f"unitMatch={right in self.keys}",
            f"cue={self.prefix}/{len(near)}",
        ]
        fields.extend("found=" + t for t in near)
        for band in [2, 8]:
            for side, nearby in enumerate((self.w[max(0, a - band) : a], self.w[b : b + band])):
                selected = set(nearby) & self.shared
                fields.extend(
                    (f"side{band}/{side}={len(selected)}", f"self{band}/{side}={right in selected}")
                )
        for j, net in enumerate([self.first, self.old]):
            spans = net["spans"]
            lo, hi = spans[0]
            overlap = lo < b and hi > a
            fields.extend(
                (
                    f"matches{j}={overlap}",
                    f"place{j}={scale(min([r for r, (left, end) in enumerate(spans) if left < b and end > a], default=50))}",
                )
            )
        return fields

    def cue(self, fields):
        self.cues.append(signals(fields))
        return len(self.cues) - 1

    def offer(self, k, answer, source, a, b=0, c=0):
        self.paths.append([k, a, b, c])
        self.offers.append((answer, source))

    def copy(self, net, k):
        for j, ((a, b), gap) in enumerate(zip(net["spans"][:4], net["gaps"][:4], strict=True)):
            answer = extract(self.q, (a, b))
            form = (
                "digit"
                if any(v.isdigit() for v in answer)
                else "title"
                if answer[:1].isupper()
                else "word"
            )
            fields = self.local(a, b) + [
                f"rank={j}",
                f"gap={scale(int(gap * 8))}",
                f"form={form}",
                f"size={scale(b - a)}",
                f"formAsk={form}/{self.prefix}",
                f"repeated={bool(self.shared & set(self.w[a:b]))}",
            ]
            nearby = [s for s in self.nums if a - 7 <= s[0] <= b + 7]
            if nearby:
                d, _, v = min(nearby, key=lambda m: min(abs(m[0] - a), abs(m[0] - b)))
                group = self.related[self.unit[d]]
                vals = [x[2] for x in group]
                fields.extend(f"adj={t}/{v == max(vals)}/{v == min(vals)}" for t in self.ask[:9])
            self.offer(k, answer, [(a, b)], self.cue(fields))

    def numbers(self):
        def proximity(m):
            a, b, _ = m
            return len(set(self.w[max(0, a - 8) : b + 8]) & self.shared)

        # Keep at most 24 mentions. Preserve text order among equally close occurrences.
        focus = sorted(sorted(self.nums, key=proximity, reverse=True)[:24])
        sites = []
        values = [m[2] for m in focus]
        for j, (a, b, v) in enumerate(focus):
            unit = self.unit[a]
            members = self.related[unit]
            vals = [m[2] for m in members]
            hi, lo = v == max(vals), v == min(vals)
            props = [
                f"kind={aspect(v)}",
                f"amountRank={scale(j)}",
                f"fromEnd={scale(len(focus) - 1 - j)}",
                f"token={self.w[a] in self.keys}",
                f"sizeGroup={scale(len(vals))}",
                f"spell={self.w[a] in SPELL}",
                f"maximum={v == max(values)}",
                f"minimum={v == min(values)}",
                f"max={hi}",
                f"min={lo}",
                f"firstUnit={a == members[0][0]}",
                f"lastUnit={a == members[-1][0]}",
            ]
            for t in self.ask[:12]:
                props.extend((f"ext={t}/{hi}/{lo}", f"units={t}/{unit}", f"type={t}/{aspect(v)}"))
            cue = self.cue(self.local(a, b) + props)
            sites.append((a, b, v, cue))
            self.offer(2, render(v), [(a, b)], cue)
            if 0 < v < 100 * BASE:
                self.offer(7, render(100 * BASE - v), [(a, b)], cue)
        relations = {}
        for i, j in combinations(range(len(sites)), 2):
            a, b, u, left = sites[i]
            c, d, v, right = sites[j]
            same = self.unit[a] == self.unit[c]
            together = self.sections[a] == self.sections[c]
            kind = aspect(u) == aspect(v)
            gap = scale(c - b)
            key = (same, together, kind, gap, j == i + 1)
            if key not in relations:
                relations[key] = self.cue(
                    [
                        f"same={same}",
                        f"together={together}",
                        f"like={kind}",
                        f"distance={gap}",
                        f"pairnext={j == i + 1}",
                        f"pairclass={same}/{kind}/{together}",
                    ]
                )
            source = [(a, b), (c, d)]
            for k, value in ((5, u + v), (6, abs(u - v))):
                self.offer(k, render(value), source, left, right, relations[key])

    def aggregates(self):
        counts = set()
        totals = set()

        def add(members, kind, word, total=False):
            if not members or len(members) > 128:
                return
            k = 4 if total else 3
            value = sum(s[2] for s in members) if total else len(members) * BASE
            source = tuple((s[0], s[1]) for s in members)
            group = totals if total else counts
            if (source, value) in group or len(group) >= 40:
                return
            group.add((source, value))
            fields = [
                f"what={kind}",
                f"tag={word}",
                f"aggregate_n={scale(len(members))}",
                f"qtype={self.prefix}/{kind}",
                f"mentioned={word in self.shared}",
                f"askend={self.ask[-1:] == [word]}",
                f"class={aspect(value)}",
            ]
            fields.extend(f"selector={kind}/{w}" for w in self.ask[:8])
            self.offer(k, render(value), source, self.cue(fields))

        for t, ids in self.hits.items():
            add([(i, i + 1, 0) for i in ids], "occurrences", t)
            for other in self.hits:
                if other == t:
                    continue
                add(
                    [(i, i + 1, 0) for i in ids if other in self.w[max(i - 6, 0) : i + 7]],
                    "near",
                    t,
                )
        for t, group in self.related.items():
            if len(group) >= 2 or t in self.keys:
                add(group, "unit", t)
                add(group, "unit", t, True)
        for t in self.hits:
            group = [s for s in self.nums if t in self.w[max(0, s[0] - 4) : s[1] + 6]]
            add(group, "associated", t)
            add(group, "associated", t, True)
        for i in range(11):
            self.offer(
                8,
                str(i),
                [],
                self.cue(
                    [f"literal={i}", f"literalq={i}/{self.prefix}"]
                    + [f"lit={i}/{t}" for t in self.ask[:6]]
                ),
            )

    def build(self):
        self.copy(self.first, 0)
        self.copy(self.old, 1)
        self.numbers()
        self.aggregates()
        return dict(cues=self.cues, paths=self.paths), self.offers
