"""Evaluate sealed predictions. Generate no training signals here."""

import argparse
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np
from .capture import validate
from .model import signals, simulate, traces
from .stimuli import (
    ALPHABET,
    LETTERS,
    CUES,
    MEANINGS,
    Display,
    digest,
    plan,
    read,
    require,
    target,
    write,
)


def identify(spec, rows):
    data = defaultdict(Counter)
    for (symbol, _, _), row in zip(spec["frames"], rows, strict=True):
        role = "letter" if symbol in LETTERS else "hint" if symbol in CUES else "empty"
        data[role]["total"] += 1
        data[role]["correct"] += int(symbol == ALPHABET[row["event"]])
    return dict(data)


def trials(spec, rows):
    results = []
    offset = 0
    for task in spec["tasks"]:
        a, b, c = task["start"], task["cue"], task["end"]
        require(a == offset and a < b < c <= len(rows), "non-contiguous tasks")
        offset = c
        chars = ["" if r["output"] is None else LETTERS[r["output"]] for r in rows[a:c]]
        early = "".join(chars[: b - a + 1])
        later = chars[b - a + 1 :]
        actual = "".join(later)
        seq = target(task)
        require(len(later) == 10 and len(seq) <= len(later), "incorrect delay")
        positions = sum(x == y for x, y in zip(later, seq))
        prep = rows[b - 1]
        results.append(
            dict(
                index=task["index"],
                word=task["word"],
                role=MEANINGS[CUES.index(task["hint"])],
                delay=b - a - len(task["word"]),
                wanted=seq,
                early=early,
                after=actual,
                correct=not early and actual == seq,
                steps=positions,
                count=len(seq),
                extra=sum(bool(x) for x in later[len(seq) :]),
                retained=prep["stored"],
                complete_slots=prep["stored"] == len(task["word"]),
                on_time=not early and actual == seq and positions == len(seq),
            )
        )
    require(offset == len(rows), "unscored frames")
    return results


def totals(entries):
    return dict(
        n=len(entries),
        exact=sum(int(t["correct"]) for t in entries),
        on_time=sum(int(t["on_time"]) for t in entries),
        early=sum(len(t["early"]) for t in entries),
        extra=sum(t["extra"] for t in entries),
        letters=sum(t["steps"] for t in entries),
        total_letters=sum(t["count"] for t in entries),
        retained=sum(t["complete_slots"] for t in entries),
    )


def summary(spec, answers, folder):
    stats = {}
    groups = {}
    outcome = {}
    for mode, rows in answers.items():
        records = trials(spec, rows)
        per_word = defaultdict(dict)
        for t in records:
            m = per_word[t["index"]]
            require(t["role"] not in m, "repeated trial")
            m[t["role"]] = t["correct"]
        require(all(set(v) == set(MEANINGS) for v in per_word.values()), "missing condition")
        groups[mode] = np.array(
            [[v[k] for k in MEANINGS] for _, v in sorted(per_word.items())], dtype=int
        )
        stats[mode] = dict(
            total=totals(records),
            recognition=identify(spec, rows),
            per_role={k: totals([r for r in records if r["role"] == k]) for k in MEANINGS},
            per_delay={k: totals([r for r in records if r["delay"] == k]) for k in (8, 12, 16)},
            all_three=int(groups[mode].all(axis=1).sum()),
            groups=len(per_word),
        )
        outcome[mode] = records
    base = groups["population"]
    draws = np.random.default_rng(9721).integers(len(base), size=(2000, len(base)))
    for mode, values in groups.items():
        diff = (base - values).mean(axis=1)
        stats[mode]["population_advantage"] = dict(
            delta=float(diff.mean()),
            interval=np.quantile(diff[draws].mean(axis=1), [0.025, 0.975]).tolist(),
            gained=int(((base == 1) & (values == 0)).sum()),
            lost=int(((base == 0) & (values == 1)).sum()),
        )
    write(folder / "cases.json", outcome)
    return stats


def evaluate(folder, policy, out):
    spec = read(folder / "plan.json")
    require(spec == plan(spec["part"]), "different display schedule")
    rows_path = folder / "observed.jsonl"
    raw = signals(rows_path)
    answers = simulate(raw, spec["n"], read(policy))
    display = Display(spec["font"])
    cache = {}
    hits = Counter()
    n = spec["n"]
    for i, (frame, row, expect) in enumerate(
        zip(spec["frames"], traces(rows_path), answers["population"], strict=True)
    ):
        validate(row, n, 4 * i)
        require(row["response"] == expect, f"circuit mismatch at {i}")
        k = tuple(frame)
        if k not in cache:
            cache[k] = digest(display.render(*frame))
        require(cache[k] == row["image"], f"changed input at {i}")
        for tick in row["bins"]:
            hits.update(
                spikes=sum(tick["core"]),
                traffic=sum(tick["traffic"]),
                up=tick["increase"],
                down=tick["decrease"],
                visual=tick["visual"],
            )
        hits["ever"] = row["bins"][-1]["ever"]
    hits["quiet_before_cue"] = sum(int(not raw[t["cue"] - 1].any()) for t in spec["tasks"])
    hits["empty_sensors_before_cue"] = sum(
        int(not raw[t["cue"] - 1, 1].any()) for t in spec["tasks"]
    )
    result = summary(spec, answers, out)
    write(
        out / "report.json",
        dict(part=spec["part"], n=n, frames=len(raw), ring=hits, results=result),
    )
    for mode, value in result.items():
        print(mode, value["total"], value["all_three"], flush=True)
    print("verified", len(raw), dict(hits), flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("folder", "policy", "out"):
        p.add_argument(name, type=Path)
    evaluate(**vars(p.parse_args()))
