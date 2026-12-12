"""Test the application at its JSON boundary after the patch has been frozen."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

from ..lab.learner import recall
from .agent import load
from .compiler import source
from .repair import RepairSpace, replace_function
from .verify import examples, reference


def recover(root, module="telemetry.py", project=None):
    folder = root / "repaired"
    files = [*sorted((folder / "project").glob("*")), *sorted((folder / "evidence").glob("*"))]
    text = "".join(hashlib.sha256(f.read_bytes()).hexdigest() + "  " + str(f.relative_to(folder)) + "\n"
                   for f in files if f.is_file())
    if (folder / "SHA256SUMS").read_text() != text:
        raise ValueError("project checksum mismatch")
    for path in (root / "fixture").iterdir():
        if not path.is_file():
            continue
        copy = folder / ("evidence/original.py" if path.name == module else "project/" + path.name)
        if path.read_bytes() != copy.read_bytes():
            raise ValueError("other project files changed")
    result = json.loads((folder / "evidence/report.json").read_text())
    knowledge, parent = load(root / "frozen" if project is None else project)
    space = RepairSpace(knowledge.tests, knowledge.known)
    memory = result["memory"]
    if memory["parent"] != parent:
        raise ValueError("wrong training history")
    program = recall(space, memory)
    old = (folder / "evidence/original.py").read_bytes()
    candidate = replace_function(old, result["function"], source(program, knowledge.tests))
    if (candidate != (folder / "project" / module).read_bytes() or
            candidate != (folder / "evidence/candidate.py").read_bytes()):
        raise ValueError("installed module differs from recalled program")
    return hashlib.sha256(text.encode()).hexdigest(), program


def evaluate(root):
    fingerprint, _ = recover(root)
    cases = examples(fingerprint)
    public = json.loads((root / "fixture/examples.json").read_text())
    cases["public"] = [xs for xs, _ in public]
    inputs = [xs for batch in cases.values() for xs in batch]
    expected = []
    requests = []
    for i, xs in enumerate(inputs):
        device = f"trial-{i}"
        requests.append(json.dumps(dict(sensor=device, values=xs)) + "\n")
        peak = None if not xs else reference([v - xs[0] for v in xs])[2]
        expected.append(dict(sensor=device, readings=len(xs), peak=peak))
    report = {}
    for version, path in (("before", root / "fixture/telemetry.py"),
                          ("after", root / "repaired/project/telemetry.py")):
        proc = subprocess.run([sys.executable, "-I", "-B", "-S", path], input="".join(requests),
                              text=True, timeout=30, check=True, capture_output=True)
        replies = list(map(json.loads, proc.stdout.splitlines()))
        if len(replies) != len(expected):
            raise ValueError("incomplete application output")
        start = 0
        scores = {}
        for label, batch in cases.items():
            stop = start + len(batch)
            hits = sum(a == b for a, b in zip(replies[start:stop], expected[start:stop]))
            scores[label] = dict(correct=hits, total=len(batch))
            start = stop
        report[version] = scores
    return dict(fingerprint=fingerprint, **report)


if __name__ == "__main__":
    print(json.dumps(evaluate(Path(sys.argv[1])), indent=2))
