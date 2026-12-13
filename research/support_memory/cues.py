"""Deterministic sensory inputs for the two support channels. No labels or corpus IDs."""

from bisect import bisect_right
from collections import Counter
import math
import zlib
from capability_lab.experiment import check, read
from event_memory.network import words
from event_memory.trial import SCALE

WIDTH = 131072
MODES = ("question", "internal", "context", "first", "selected")
STOP = set(
    "a an as at are be been being by did do does for from had has have he her him his i in is it its me of on or she that the their them they this to was were what when where which who whom why will with would you your how and can could should".split()
)
NEG = set("not never no neither without except none nor cannot t only least".split())
BOUNDARY = {".", "?", "!", ";"}


def frequency(old):
    texts = read(old / "data/initial_x.json.gz")["texts"]
    df = Counter()
    for doc in texts:
        df.update({w.casefold() for w in doc["tokens"]})
    return {w: min(10, int(math.log2((len(texts) + 1) / (n + 1)))) + 1 for w, n in df.items()}


def content(s):
    return s not in STOP and s.isalnum()


def form(s):
    return (
        "num"
        if any(v.isdigit() for v in s)
        else "title"
        if s[0].isupper()
        else "word"
        if s.isalpha()
        else "mark"
    )


def bucket(n):
    return bisect_right((1, 2, 3, 4, 6, 9, 13, 20, 32, 55, 90, 150, 250), n)


def rank(v):
    return bisect_right((0.001, 0.03, 0.08, 0.15, 0.25, 0.4, 0.6, 0.9, 1.3, 2, 3), v)


def channel(v):
    return max(-12, min(12, math.floor(v * 10 / SCALE)))


def pct(n, d):
    return 10 * n // d if d else -1


def addresses(fields):
    # Shared IDs are identical between the first and selected candidate views.
    return {zlib.crc32(v.encode()) % WIDTH for v in fields}


def align(terms, tokens, df):
    present = set(tokens) & terms
    return sum(df.get(t, 11) for t in present)


def segments(w):
    result = []
    left = 0
    for j, s in enumerate(w):
        if s in BOUNDARY or j == len(w) - 1:
            result.append((left, j + 1))
            left = j + 1
    return result


def shared(question, raw, df):
    ask = words(question)
    q = [w.casefold() for w in ask]
    head = q[0]
    target = {v for v in q if content(v)}
    w = [v.casefold() for v in raw]
    starts = {s[:4] for s in w if len(s) >= 4}
    vocab = set(w)
    links = target & vocab
    missing = target - links
    sections = segments(w)
    coverage = [align(target, w[a:b], df) for a, b in sections]
    order = sorted(range(len(coverage)), key=lambda i: -coverage[i])
    top = coverage[order[0]]
    runner = coverage[order[1]] if len(order) > 1 else 0
    total = align(target, target, df)
    scale = pct(top, total)
    trigrams = set(zip(w, w[1:], w[2:]))
    pairs = set(zip(w, w[1:]))
    hit = sum(t in pairs for t in zip(q, q[1:]))
    hit3 = sum(t in trigrams for t in zip(q, q[1:], q[2:]))
    absent = sum(df.get(t, 11) for t in missing)
    positive = bool(NEG.intersection(q))
    question_codes = [
        f"q0={head}",
        f"q01={q[:2]}",
        f"ql={bucket(len(q))}",
        f"qc={bucket(len(target))}",
        f"qn={positive}",
    ]
    for i, (token, v) in enumerate(zip(ask, q, strict=True)):
        question_codes.extend([f"q={v}", f"qform={bucket(i)},{form(token)}"])
        if i:
            question_codes.append(f"qp={q[i - 1]} {v}")
    question_codes.extend(f"qv={u}" for u in sorted(target)[:64])
    types = {
        kind: sum(form(a) == kind and v in missing for a, v in zip(ask, q, strict=True))
        for kind in ("num", "title")
    }
    summary = (
        pct(total - absent, total),
        scale,
        pct(len(links), len(target)),
        bucket(absent),
        bucket(len(missing)),
        bucket(sum(s[:4] not in starts for s in missing if len(s) >= 4)),
        bucket(hit),
        bucket(hit3),
        pct(hit, len(q) - 1),
        pct(hit3, len(q) - 2),
        bucket(len(w)),
        bucket(len(sections)),
        bucket(top),
        bucket(top - runner),
        bucket(types["num"]),
        bucket(types["title"]),
        int(positive) + 2 * int(bool(NEG.intersection(vocab))),
        bucket(max((df.get(t, 11) for t in missing), default=0)),
    )
    context = []
    for i, n in enumerate(summary):
        context.extend([f"d{i}={n}", f"dh{i}={head},{n}", f"dc{i}={scale},{n}"])
    for i, (s, v) in enumerate(zip(ask, q, strict=True)):
        if v.isalnum():
            flag = int(v in vocab)
            context.extend(
                [f"v={v},{flag}", f"v4={v[:4]},{flag}", f"vf={form(s)},{bucket(i)},{flag}"]
            )
            if v in missing:
                context.extend(
                    [
                        f"missing={v}",
                        f"missingform={head},{form(s)}",
                        f"missingleft={q[i - 1] if i else ''},{form(s)}",
                    ]
                )
    return (
        addresses(question_codes),
        addresses(context),
        (w, target, total, sections, coverage, top, head, positive),
        top,
    )


def anchored(raw, df, context, span):
    w, terms, total, sections, coverage, top, head, positive = context
    a, b = span
    check(0 <= a < b <= len(w), "invalid candidate")
    part = next(j for j, (left, r) in enumerate(sections) if left <= a < r)
    left, r = sections[part]
    before = w[left:a]
    after = w[b:r]
    chosen = w[a:b]
    earlier = align(terms, before, df)
    later = align(terms, after, df)
    outside = align(terms, before + after, df)
    focus = align(terms, before[-6:] + after[:6], df)
    loc = coverage[part]
    neg = bool(NEG.intersection(w[left:r]))
    inside = sum(v in terms for v in chosen)

    def distance(values):
        return bucket(next((j for j, v in enumerate(values) if v in terms), 1024))

    geometry = (
        bucket(b - a),
        form(raw[a]),
        form(raw[b - 1]),
        int(r < b),
        bucket(len(before)),
        bucket(len(after)),
        int(positive) + 2 * int(neg),
        int(neg and not positive),
        pct(loc, total),
        pct(outside, total),
        pct(focus, total),
        pct(earlier, total),
        pct(later, total),
        bucket(top - loc),
        int(top == loc),
        bucket(inside),
        pct(inside, b - a),
        distance(reversed(before)),
        distance(after),
        int(w[a] in STOP),
        int(w[b - 1] in STOP),
        int(w[b - 1] in BOUNDARY),
        int(any(v in terms for v in before)) + 2 * int(any(v in terms for v in after)),
        bucket(part),
    )
    result = []
    for i, v in enumerate(geometry):
        result.extend([f"a{i}={v}", f"ah{i}={head},{v}", f"al{i}={bucket(b - a)},{v}"])
    for j, k in enumerate([a - 1, a, b - 1, b]):
        token = w[k] if 0 <= k < len(w) else ""
        result.extend([f"edge{j}={token}", f"edgeh{j}={head},{token}"])
    return addresses(result)


def internals(t, s):
    j = s["pick"]
    gaps = t["gaps"]
    a = channel(s["evidence"])
    b = channel(s["useful"])
    values = [
        a,
        b,
        rank(s["gap"] / SCALE),
        rank(s["lead"] / SCALE),
        j,
        rank(gaps[j]),
        rank(gaps[-1]),
        len(gaps),
        rank(max(s["full"]) - min(s["full"])),
        rank(max(s["full"]) - s["full"][0]),
    ]
    cues = []
    for i, v in enumerate(values):
        cues.extend((f"p{i}={v}", f"pr{i}={v},{int(j > 0)}", f"po{i}={v},{a // 3}"))
        for k in range(i):
            cues.append(f"pair{i}_{k}={v},{values[k]}")
    for i, v in enumerate((a, b, values[2], values[3])):
        for h in range(-12 if i < 2 else 0, 12):
            cues.append(f"c{i}={h},{int(v > h)}")
    return addresses(cues)


def views(q, t, s, df):
    raw = q["tokens"]
    only, links, ctx, overlap = shared(q["question"], raw, df)
    inter = internals(t, s)
    first = anchored(raw, df, ctx, t["spans"][0])
    final = first if s["pick"] == 0 else anchored(raw, df, ctx, t["spans"][s["pick"]])
    doc = only | links
    common = doc | inter
    return dict(
        question=only, internal=inter, context=doc, first=common | first, selected=common | final
    ), overlap


def encode(q, t, s, df):
    cues, count = views(q, t, s, df)
    encoded = {k: sorted(v) for k, v in cues.items()}
    check(all(0 < len(v) <= 2048 for v in encoded.values()), "invalid cue width")
    return encoded, count
