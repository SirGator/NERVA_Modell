"""Questions, immutable evidence blocks and optional full-sentence supervision."""

from collections import Counter, defaultdict
from dataclasses import dataclass
import json
import re
from binding_reader import data
from passage_memory import corpus

RAW = "b6703cd91cceaeda0babbc3ff56d3ec0d2f96e95cf929601989544803c865891"
END = "<stop>"
SLOTS = ("<beleg1>", "<beleg2>")
STEPS = 48
LIMIT = 64
check = data.check
TOKEN = re.compile(r"\d+(?:[.,:]\d+)*|[^\W\d_]+(?:[-’'][^\W\d_]+)*|\w|[^\w\s]", re.UNICODE)


@dataclass(frozen=True)
class Prompt:
    questions: tuple[str, ...]
    evidence: tuple[str, ...]

    def __post_init__(self):
        check(
            1 <= len(self.questions) == len(self.evidence) <= 2,
            "Eine oder zwei passende Fragen und Antworten erforderlich",
        )
        check(
            all(isinstance(s, str) and s.strip() for s in (*self.questions, *self.evidence)),
            "Leere Eingabe",
        )
        check(
            all(0 < len(words(q)) <= LIMIT for q in self.questions),
            "Frage muss 1 bis 64 Worteinheiten enthalten",
        )


@dataclass(frozen=True)
class Case:
    key: str
    group: str
    split: str
    prompt: Prompt
    target: str = ""
    contexts: tuple = ()
    plan: tuple = ()


def words(s):
    return [m.group() for m in TOKEN.finditer(s)]


def norm(s):
    return " ".join(s.casefold().split())


def split_for(article, original):
    if original == "dev":
        return "test"
    return "dev" if int(corpus.digest("satz/11701/" + article)[:8], 16) % 10 == 0 else "fit"


def german(folder, base, part, *, labels=False, contexts=False):
    path = folder / "germanrag.jsonl"
    check(data.digest(path) == RAW, "wrong GermanRAG file")
    index = defaultdict(list)
    for k in ("fit", "dev"):
        for r in corpus.read(base, k, True):
            index[norm(r.prompt.question), norm(r.prompt.context)].append((k, r))
    examples = []
    for i, line in enumerate(path.read_text().splitlines()):
        item = json.loads(line)
        n = item["positive_ctx_idx"]
        if n < 0:
            continue
        text = item["contexts"][n]
        q = item["question"]
        matches = index[norm(q), norm(text)]
        check(matches and len({k for k, _ in matches}) == 1, "missing or ambiguous split")
        # If several annotations coincide use the lowest stable ID,
        # independently of the sentence reference.
        origin, record = min(matches, key=lambda p: p[1].identity)
        article = corpus.article(record.prompt.context)
        split = split_for(article, origin)
        if split != part:
            continue
        a = record.targets[0][0]
        examples.append(
            Case(
                str(i),
                article,
                split,
                Prompt((q,), (a,)),
                item["answer"] if labels else "",
                (text,) if contexts else (),
            )
        )
    check(len(examples) == 188 if part == "test" else len(examples) > 0, "wrong group")
    return examples


def doc_question(prompt):
    return tuple(tuple(words(q.rstrip().rstrip("?"))) for q in prompt.questions)


def plan(case):
    if case.plan:
        return case.plan
    check(len(case.prompt.questions) == 1, "missing multi-fact training target")
    ref = words(case.target)
    answer = words(case.prompt.evidence[0])
    positions = [
        i
        for i in range(len(ref) - len(answer) + 1)
        if [w.casefold() for w in ref[i : i + len(answer)]] == [w.casefold() for w in answer]
    ]
    if not positions:
        return ()
    i = positions[0]
    return tuple(ref[:i] + [SLOTS[0]] + ref[i + len(answer) :])


def naturalized(token):
    # Only the first letter can change during sentence-initial capitalization.
    return token.casefold()


def lexicon(training):
    extra = Counter()
    for c in training:
        seen = {naturalized(w) for line in doc_question(c.prompt) for w in line}
        for t in plan(c):
            if t not in SLOTS and naturalized(t) not in seen:
                extra[t.lower()] += 1
    # Open names and numbers are copied only from the user's evidence or question.
    return sorted(t for t, n in extra.items() if n >= 3 and not any(ch.isdigit() for ch in t))[:190]


def layout(prompt, lex):
    values = [END, *SLOTS, *lex]
    types = [0, 1, 2] + [3] * len(lex)
    positions = [0] * len(values)
    for side, line in enumerate(doc_question(prompt)):
        values.extend(line)
        types.extend([4 + side] * len(line))
        positions.extend(range(len(line)))
    return values, types, positions


def actions(c, lex):
    target = plan(c)
    if not target or len(target) >= STEPS:
        return ()
    values, types, _ = layout(c.prompt, lex)
    lookup = defaultdict(list)
    for i, w in enumerate(values):
        lookup[naturalized(w)].append(i)
    result = []
    taken = set()
    for w in target:
        options = lookup[naturalized(w)]
        if not options:
            return ()

        def preference(i):
            return (
                int(types[i] >= 4 and i not in taken),
                int(
                    bool(result)
                    and i == result[-1] + 1
                    and types[i] == types[result[-1]]
                    and types[i] >= 4
                ),
                int(types[i] >= 4),
                int(w == values[i]),
                -i,
            )

        a = max(options, key=preference)
        result.append(a)
        taken.add(a)
    check(
        all(result.count(i + 1) == 1 for i in range(len(c.prompt.evidence))),
        "missing or repeated block",
    )
    return (*result, 0)


def render(prompt, lex, ids):
    values, types, _ = layout(prompt, lex)
    sentence = ""
    records = []
    for i in ids:
        if i == 0:
            break
        check(0 < i < len(values), "invalid output")
        if i in (1, 2):
            check(i <= len(prompt.evidence), "unavailable evidence")
            token = prompt.evidence[i - 1]
        else:
            token = values[i]
            if not sentence:
                token = token[:1].upper() + token[1:]
        gap = (
            " "
            if sentence
            and token not in (",", ".", "!", "?", ":", ";", ")", "]", "%")
            and not sentence.endswith(("(", "["))
            else ""
        )
        start = len(sentence) + len(gap)
        sentence += gap + token
        records.append(dict(address=i, kind=types[i], start=start, end=len(sentence)))
    return sentence, records
