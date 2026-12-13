"""Export integer postorder trees for the independent Lean diagnosis."""

import argparse
from pathlib import Path
import subprocess
from capability_lab.experiment import check, read
from corroboration.evaluate import read as load
from role_feedback.corpus import fingerprint
from .diagnosis import children, rule
from .trees import annotated, shape, freeze


def verify(math, data, report, out):
    inputs, _, train = annotated(data, "train")
    lines, _, truth = annotated(data, "test")
    doc = read(report / "intervention.json.gz")
    check(doc["inputs"] == fingerprint(lines), "input drift")
    rows = doc["methods"]
    metrics = load(report / "diagnosis.json")
    trees, forms, rules = {}, {}, {}

    def identity(t):
        return trees.setdefault(t, len(trees))

    def postorder(t):
        for c in children(t):
            yield from postorder(c)
        r = rules.setdefault(rule(t), len(rules))
        yield f"{r},{len(children(t))},{identity(t)}"

    def encode(t):
        f = forms.setdefault(shape(t), len(forms))
        return f"{f}|" + ";".join(postorder(t))

    output = [encode(train[q.key]) for q in inputs]
    for q, a, b in zip(lines, rows["memory"], rows["depth4"], strict=True):
        output.append(f"{encode(truth[q.key])}|{identity(freeze(a))}|{identity(freeze(b))}")

    def exact(part, key="depth4"):
        return metrics[part]["results"][key]["exact"]

    expected = [len(lines), metrics["nested"]["n"], exact("nested", "memory"), exact("nested")]
    for part in ("new_child", "recombined", "new_rule"):
        expected.extend([metrics[part]["n"], exact(part)])

    def test(name, records):
        path = out / name
        with path.open("x") as f:
            f.write("\n".join(records) + "\n")
        return subprocess.run(
            [
                "lake",
                "env",
                "lean",
                "-DwarningAsError=true",
                "--run",
                "research/validation/ReplayTreeAssembly.lean",
                str(path.resolve()),
            ],
            cwd=math,
            capture_output=True,
            text=True,
        )

    actual = test("trees.txt", output)
    check(
        actual.returncode == 0 and actual.stdout.strip() == ",".join(map(str, expected)),
        actual.stderr + actual.stdout,
    )
    for count, (message, bad) in enumerate(
        (
            ("stored unseen child", "2|1,0,1;2,1,2|2|2"),
            ("known shape with unseen rule", "0|1,0,1;2,1,2|0|2"),
            ("missing children", "2|1,1,1|0|1"),
        )
    ):
        ctrl = test(f"bad-{count}.txt", ["0|0,0,0", bad])
        check(
            ctrl.returncode != 0 and message in ctrl.stderr + ctrl.stdout,
            "failed negative control " + message,
        )
    print("verified", expected, "three negative controls rejected")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("math", "data", "report", "out"):
        p.add_argument(name, type=Path)
    verify(**vars(p.parse_args()))
