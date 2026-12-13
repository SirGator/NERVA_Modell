"""Short suppression after an earlier refusal. Every passage is removed in turn."""

import argparse
from collections import Counter
from pathlib import Path
import subprocess
from passage_memory import corpus, measure
from . import competition, data, panels
from .data import check, read, write


def sequences(path, predictions, run, report):
    labels = data.examples(path, "mlqa", True)
    jobs = list(competition.tasks(data.examples(path, "mlqa")))
    rules = read(run / "thresholds.json")
    check(rules == read(report / "report.json")["rule"], "different calibration")
    cutoff = rules["gap"]
    neg = read(run / "answers.json")
    panels.verify_rows(panels.question_rows(jobs, False), neg)
    cache = competition.decisions(neg)
    original = read(predictions / "mlqa/answers.json")["items"]
    for row, item in zip(labels, original, strict=True):
        check(row.key == item["key"], "id mismatch")
        cache[panels.address(item)] = item["answers"]["paired"]
    results = []
    for row, job, old in zip(labels, jobs, read(report / "mlqa.json"), strict=True):
        key, _, q, text, others = job
        check(key == row.key == old["key"] and row.prompt == corpus.Input(text, q), "alignment")
        rank = competition.ranked(cache, q, [text, *others])
        answer = cache[corpus.digest(q) + "-" + corpus.digest(text)]
        exact = bool(measure.credit(answer["answer"], row.targets)["exact"])
        before = rank[0][0] - rank[1][0] > cutoff
        check(before == old["gap"]["accepted"], "changed first admission")
        for idx in range(4):
            remaining = rank[:idx] + rank[idx + 1 :]
            after = remaining[0][0] - remaining[1][0] > cutoff
            absent = rank[idx][1] == corpus.digest(text)
            if absent:
                check(after == old["gap"]["wrong_source_only"], "changed removal")
            correct = remaining[0][1] == corpus.digest(text)
            results.append(
                dict(
                    key=key,
                    index=idx,
                    absent=absent,
                    before=before,
                    after=after,
                    correct=correct,
                    exact=correct and exact,
                )
            )
    results.sort(key=lambda r: (r["key"], r["index"]))
    return results


def simulate(binary, rows):
    n = len(rows)
    check(n % 4 == 0 and n > 0, "empty sequence")
    stream = bytes(
        (2 * row["after"] + rows[(i + shift) % n]["before"])
        for shift in (0, 4)
        for i, row in enumerate(rows)
    )
    proc = subprocess.run(
        [str(binary.resolve())], input=stream, stdout=subprocess.PIPE, timeout=60, check=True
    )
    check(len(proc.stdout) == 2 * n, "incomplete response")
    for i, r in enumerate(rows):
        normal, moved = proc.stdout[i], proc.stdout[n + i]
        prior = rows[(i + 4) % n]["before"]
        check(
            normal == int(r["after"]) * (5 + 2 * r["before"])
            and moved == int(r["after"]) * (5 + 2 * prior),
            "unexpected spike pattern",
        )
        r.update(
            fresh=bool(normal & 1),
            short=bool(normal & 2),
            long=bool(normal & 4),
            shifted=bool(moved & 2),
        )
    return stream, proc.stdout


def evaluate(rows):
    report = dict(n=len(rows), previous=sum(r["before"] for r in rows))
    for k in ("fresh", "short", "long", "shifted"):
        active = [r for r in rows if r[k]]
        report[k] = dict(
            admitted=len(active),
            correct=sum(r["correct"] for r in active),
            new=sum(not r["before"] for r in active),
            exact=sum(r["exact"] for r in active),
            new_exact=sum(r["exact"] and not r["before"] for r in active),
            improved_questions=len({r["key"] for r in active if r["exact"] and not r["before"]}),
        )
    return report


def run_trial(path, predictions, run, report, binary, out):
    rows = sequences(path, predictions, run, report)
    stream, spikes = simulate(binary, rows)
    result = {
        ("removed" if absent else "kept"): evaluate([r for r in rows if r["absent"] == absent])
        for absent in (True, False)
    }
    check(
        result["removed"]["n"] == 4517 and result["kept"]["n"] == 3 * 4517,
        "incomplete intervention",
    )
    result["input_counts"] = dict(Counter(stream))
    result["output_counts"] = dict(Counter(spikes))
    for name, value in (("signals.bin", stream), ("spikes.bin", spikes)):
        with (out / name).open("xb") as file:
            file.write(value)
    write(out / "cases.json", rows)
    write(out / "report.json", result)
    print(result)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("path", "predictions", "run", "report", "binary", "out"):
        p.add_argument(name, type=Path)
    run_trial(**vars(p.parse_args()))
