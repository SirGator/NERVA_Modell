"""Cross the two trained interactions with both native time courses."""

import argparse
from pathlib import Path
from . import data, score
from .data import check, read, write


def analysis(config, folder, reference, out):
    inputs = {k: Path(v) for k, v in read(config).items()}
    baseline = read(reference)
    report = {}
    for k in ("xquad", "test", "mlqa"):
        source = inputs["german"] if k == "test" else inputs[k]
        rows = data.examples(source, k, True)
        answers = score.predictions(rows, k, inputs)
        held = read(folder / k / "answers.json")
        check(
            held["kind"] == k and held["paired"] and held["training"] == "held",
            "not trained with constant coupling",
        )
        records = held["items"]
        for r, v in zip(rows, records, strict=True):
            score.check_prompt(r, v)
        for label, readout in (
            ("constant", "held"),
            ("constant_decay", "paired"),
            ("constant_off", "additive"),
        ):
            answers[label] = [
                score.quote(r.prompt.context, v["answers"][readout])
                for r, v in zip(rows, records, strict=True)
            ]
        result, cases = score.collect(rows, answers)
        for mode in ("paired", "held", "disconnected", "additive"):
            check(result["results"][mode] == baseline[k]["results"][mode], "changed comparison")
        cross = score.Bootstrap([r.group for r in rows], 11311)
        result["constant_minus"] = {
            m: cross.paired([x["f1"] for x in cases["constant"]], [x["f1"] for x in cases[m]])
            for m in ("additive", "constant_decay", "constant_off")
        }
        report[k] = result
        print(k, {m: round(v["f1"] * 100, 3) for m, v in result["results"].items()}, flush=True)
        write(out / (k + ".json"), cases)
    write(out / "report.json", report)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("config", "folder", "reference", "out"):
        p.add_argument(name, type=Path)
    analysis(**vars(p.parse_args()))
