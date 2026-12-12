"""H172. Can rescaling the two recorded sets of observations fix the last pair?"""
import argparse
from pathlib import Path

import numpy as np
from observatory import journal
from .audit import require
from . import variety_study as lab, variety_path, variety_contrast, terminal_audit as k
from .dendrite import Dendrites
from .learning_lag import coefficient
from .long_audit import checked_lines
from .order_replay import memory


def difference(total, start):
    """Remove the first block from a copy of the cumulative sufficient statistics."""
    b = Dendrites()
    b.n = total.n-start.n
    require(b.n == start.n == 96, "two complete blocks required")
    for field in ("sx","sz","sxz"):
        delta = getattr(total,field)-getattr(start,field)
        require(np.all(delta >= 0), "negative observation count")
        setattr(b,field,delta)
    return b


def expansion(a,b,q):
    """Columns correspond to k³, k²l, kl² and l³ in CheckLessonMixture."""
    require(a.n == b.n and 0 < a.n <= 96, "equal blocks within the integer bound")
    ca,cb = coefficient(a),coefficient(b)
    between = np.outer(a.sz-b.sz,a.sx-b.sx)
    m = ca+cb+between
    u,v = a.n*q-a.sx,b.n*q-b.sx
    return np.stack((ca@u,m@u+ca@v,m@v+cb@u,cb@v),axis=1)


def evaluate(polynomial, first, second):
    require(first >= 0 and second >= 0, "negative multiplicity")
    a,b,c,d = map(int,polynomial)
    return a*first**3+b*first**2*second+c*first*second**2+d*second**3


def contrast(a,b,q,r):
    delta = q-r
    early = 4*a.n*(coefficient(a) @ delta)
    late = 4*b.n*(coefficient(b) @ delta)
    between = 2*a.n*(a.sz-b.sz)*int((a.sx-b.sx) @ delta)
    return early,late,between


def measure(root, derived, lean):
    train = k.read(root/"train/audit.json")
    tests = k.read(root/"tests/audit.json")
    meta = k.read(root/"tests/meta.json")
    currents = k.read(derived)
    require(train["replayed"] and tests["replayed"] and
            train["manifest_sha256"] == meta["lessons"] == journal.fingerprint(root/"train/meta.json")
            and tests["manifest_sha256"] == currents["recording"] == journal.fingerprint(root/"tests/meta.json")
            and currents["source"] == journal.fingerprint(Path(variety_contrast.__file__))
            and currents["audit"] == journal.fingerprint(root/"tests/audit.json"), "recording identity")
    start = root/"start.nvm"
    end = "train/states/varied-0.nvm"
    require(journal.fingerprint(start) == k.read(root/"study.json")["artifacts"]["start.nvm"]
            and journal.fingerprint(root/end) == train["endpoints"][end]["sha256"], "training states")
    a,total = memory(start),memory(root/end)
    b = difference(total,a)
    require(np.array_equal(coefficient(total),2*(coefficient(a)+coefficient(b))
            +np.outer(a.sz-b.sz,a.sx-b.sx)), "combined covariance")
    rows = checked_lines(root/"tests/journal.jsonl",meta["hashes"]["journal.jsonl"])
    grids,polys = {},{}
    for i,c in enumerate(lab.schedule()):
        if c.arm != "varied":
            continue
        r,s = rows[6*i:6*i+2]
        require(r["task"] == s["task"] == c.task and r["arm"] == s["arm"] == c.arm
                and r["cue"] == s["cue"] == [c.cue], "presentation order")
        x = variety_path.image(root/"tests",r["image"],r["sensor"])[2]
        if c.task in grids:
            require(np.array_equal(x,grids[c.task]), "different preview")
        grids[c.task] = x
        columns = expansion(a,b,x)
        require(columns.sum(1).tolist() == s["net"]["dendritic"]["current"], "mixed stream")
        polys[c.cue,c.task] = columns[k.PORTS.index(c.cue)].tolist()
    require(len(polys) == 16, "test coverage")
    source = lean.read_text()
    results = []
    for cue in "wx":
        p = k.PORTS.index(cue)
        for t in range(34,42,2):
            left,right = polys[cue,t],polys[cue,t+1]
            parts = [int(u[p]) for u in contrast(a,b,grids[t],grids[t+1])]
            require(sum(left)-sum(right) == sum(parts), "between-block term")
            if t == 40:
                for i,poly in enumerate((left,right)):
                    check_lean(source,cue,t+i,poly)
            results.append(dict(cue=cue,first=t,copy=left,wait=right,parts=parts))
    return dict(protocol="H172",training=journal.fingerprint(root/"train/audit.json"),
                tests=journal.fingerprint(root/"tests/audit.json"),currents=journal.fingerprint(derived),
                source=journal.fingerprint(Path(__file__)),lean=journal.fingerprint(lean),results=results)


def check_lean(source,cue,task,poly):
    # Compare only the explicit definitions used by the theorem untrennbar.
    values = ", ".join(str(int(v)) for v in poly)
    require(f"def {cue}{task} : Zeile := ⟨{values}⟩" in source.splitlines(), "Lean row mismatch")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    cli.add_argument("contrasts",type=Path)
    cli.add_argument("lean",type=Path)
    cli.add_argument("output",type=Path)
    args = cli.parse_args()
    require(not args.output.exists() and not args.output.resolve().is_relative_to(args.archive.resolve()),
            "preserve recording")
    result = measure(args.archive.resolve(),args.contrasts,args.lean)
    journal.store(args.output,result)
    for row in result["results"]:
        print(row["cue"],row["first"],row["parts"],sum(row["parts"]))
