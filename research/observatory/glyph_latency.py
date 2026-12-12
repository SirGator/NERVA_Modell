"""Frozen visual latency control. No training, VM access, or key masking."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from itertools import product
import json
import os
from pathlib import Path
import tempfile

from . import journal, probes
from .glyph_probes import CONTEXTS


def summarize(panel, horizon):
    intact = panel["intact"]["responses"]
    if panel["intact"] != panel["sham"] or len(intact) != 2 * len(CONTEXTS):
        raise ValueError("unmatched control")
    cut = panel["no_vision"]
    if not cut["ids"] or any(seq != cut["responses"][0] for seq in cut["responses"]):
        raise ValueError("incomplete visual blockade")
    by_context = {}
    for i, context in enumerate(CONTEXTS):
        a,b = intact[2*i:2*i+2]
        if len(a) != horizon or len(b) != horizon:
            raise ValueError("invalid test duration")
        def changed(field):
            return [j+1 for j,(x,y) in enumerate(zip(a,b)) if x[field]!=y[field]]
        by_context[context] = dict(motor=changed("motor"), keys=changed("keys"),
            correct=[int(x["keys"]==["a"])+int(y["keys"]==["d"]) for x,y in zip(a,b)])
    return by_context


def run(folder, dest, jobs):
    os.umask(0o077)
    meta = journal.validated(folder)
    dest.mkdir()
    with tempfile.TemporaryDirectory() as work:
        paths = []
        for context, key in product(CONTEXTS, "ad"):
            src = folder / "probes" / context / (key+".ppm")
            repeat = folder / "repeat" / context / (key+".ppm")
            if src.read_bytes() != repeat.read_bytes():
                raise ValueError("uncontrolled repeat")
            copy = Path(work) / f"{len(paths)}.ppm"
            copy.write_bytes(src.read_bytes())
            paths.append(str(copy))

        def one(arm):
            n, res, seed = arm
            peers = 102 if n == 256 else 128
            cfg = dict(meta["config"], seed=seed, cells=n, resolution=res, motor_scale=8/peers,
                       plastic=False, verify=False)
            plan = dict(settings=cfg, history=[], checkpoints=[0], stimuli=paths, horizon=8, regions=False)
            tag = f"n{n}-s{res}-{seed}"
            probes.trial(dest, tag, plan, [], reference=False)
            from gzip import open as decompress
            with decompress(dest / (tag+".json.gz")) as fd:
                point, = json.load(fd)
            return dict(settings=cfg, result=summarize(point["panel"], plan["horizon"]))

        arms = list(product((256,1024), (16,64), range(55,61)))
        with ThreadPoolExecutor(max_workers=jobs) as pool:
            result = list(pool.map(one, arms))
        journal.store(dest/"report.json", dict(binary=journal.fingerprint(probes.BINARY),
                      images=[journal.fingerprint(Path(p)) for p in paths], runs=result))
        for n,res in product((256,1024),(16,64)):
            rows = [r for a,t in zip(arms,result) if a[:2] == (n,res) for r in t["result"].values()]
            print(n,res,len(rows),[(k,sum(1 in r[k] for r in rows),sum(any(t<=4 for t in r[k]) for r in rows),
                                    sum(bool(r[k]) for r in rows)) for k in ("motor","keys")],
                  [sum(r["correct"][j] for r in rows) for j in (0,3,7)])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("target", type=Path)
    p.add_argument("--jobs", type=int, default=4)
    p.add_argument("--binary", type=Path, default=probes.BINARY)
    args = p.parse_args()
    probes.BINARY = args.binary.resolve(strict=True)
    run(args.folder, args.target, args.jobs)
