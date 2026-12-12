"""Compare complete input and output spike trains up to the first different action.

The two arguments are local observation folders. The optional pixel control
inverts one point to black or white in the first differing window only.
The diagnostic never connects to a VM.
"""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile

from . import journal
from .audit_task import audit


def inputs(folder, rows, temp):
    frames = []
    seen = set()
    for row in rows:
        path = temp / (row["image"] + ".ppm")
        if row["image"] not in seen:
            journal.restore_frame(folder, row["image"], path)
            seen.add(row["image"])
        frames.append(str(path))
    return frames


def compare(left, right, binary, pixel=None):
    roots = [left, right]
    meta = [journal.validated(p) for p in roots]
    for folder, m in zip(roots, meta):
        if m["parent"] or not m.get("document"):
            raise ValueError("use fresh document trials")
        audit(folder)
    if (any(meta[0].get(k) != meta[1].get(k) for k in ("config", "mode", "binary"))
            or meta[0].get("act_every", 1) != meta[1].get("act_every", 1)):
        raise ValueError("different initial settings or observer")
    a, b = [list(journal.entries(p)) for p in roots]
    end = next((i+1 for i, (l, r) in enumerate(zip(a, b)) if l["sent"] != r["sent"]), None)
    if end is None:
        raise ValueError("no divergent physical action in the shared history")
    pairs = list(zip(a[:end], b[:end], strict=True))
    start = next((i for i, (l, r) in enumerate(pairs) if l["image"] != r["image"]), None)
    if start is None or any(l["executed"] != r["executed"] for l, r in pairs):
        raise ValueError("need a visual contrast with matched action copies")

    digest = journal.fingerprint(binary)
    with tempfile.TemporaryDirectory() as work:
        # Authenticate both copies, even for an identical image hash. Keep the
        # same path for equal pixels since the late intervention uses equality.
        x, y = [inputs(p, rows[:end], Path(work)) for p, rows in zip(roots, (a, b))]
        # Only settings, anonymous frame paths and actual motor copies reach Rust.
        history = [dict(frame=x[i], feedback=a[i]["executed"]) for i in range(start)]
        contrast = [dict(left=x[i], right=y[i], feedback=a[i]["executed"]) for i in range(start, end)]
        plan = dict(settings=meta[0]["config"], history=history, pairs=contrast, pixel=pixel)
        raw = subprocess.check_output([binary], input=journal.compact(plan), text=True)
    data = json.loads(raw)
    prefix = data.pop("history")
    if len(prefix) != start or journal.fingerprint(binary) != digest:
        raise ValueError("bad replay prefix or changed executable")
    for j, rows in enumerate((a, b)):
        result = prefix + [{k: row[k][j] for k in ("keys", "motor")}
                           for row in data["recorded"]["original"]["steps"]]
        for row, expected in zip(result, rows[:end], strict=True):
            if any(row[k] != expected[k] for k in row):
                raise ValueError(f"motor replay diverged at {expected['i']+1}")

    for arms in data.values():
        for label, arm in arms.items():
            if len(arm["steps"]) != end-start:
                raise ValueError("incomplete contrast")
            for i, row in enumerate(arm["steps"], start+1):
                row["step"] = i
                if row["root_outside"] or row["sensor_outside"]:
                    raise ValueError(f"unrelated channel changed in {label} at {i}")
                if label in ("selected", "blind") and (row["core_trains"] or row["motor_trains"]
                        or row["motor_counts"] or row["keys"][0] != row["keys"][1]):
                    raise ValueError(f"difference after {label} blockade at {i}")
    return dict(binary=digest, observer=meta[0]["binary"], journals=[m["journal_sha256"] for m in meta],
                first_image=start+1, first_action=end, sent=[a[end-1]["sent"], b[end-1]["sent"]],
                control_pixel=pixel, runs=data)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("left", type=Path)
    p.add_argument("right", type=Path)
    p.add_argument("--binary", type=Path, default=Path("target/release/examples/channel_contrast"))
    p.add_argument("--pixel", type=int, nargs=2, metavar=("X", "Y"))
    args = p.parse_args()
    print(json.dumps(compare(args.left, args.right, args.binary, args.pixel), indent=2))
