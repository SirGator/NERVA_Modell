"""Offline test of whether a measured pixel difference can explain a split.

No VM connection. Use a matched physical prefix only, stopping at its first
unequal decision. Change one supplied rectangle only in offline forks.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import tempfile

from PIL import Image, ImageChops

from . import journal
from .audit_task import audit


def pair(folder_a, folder_b, area):
    roots = [folder_a, folder_b]
    meta = [journal.validated(p) for p in roots]
    for root, m in zip(roots, meta):
        audit(root)
        if m["binary"] != journal.fingerprint() or m["document"]["preopened"]:
            raise ValueError("use the archived observer and initially closed files")
    if meta[0]["config"] != meta[1]["config"] or meta[0]["mode"] != meta[1]["mode"]:
        raise ValueError("different initial settings")
    a, b = [list(journal.entries(p)) for p in roots]
    if len(a) != len(b):
        raise ValueError("unequal lengths")
    until = next((i+1 for i,(l,r) in enumerate(zip(a,b)) if l["sent"] != r["sent"]), None)
    if not until:
        return dict(first_difference=None, matched=len(a))
    if any(x["executed"] != y["executed"] for x,y in zip(a[:until], b[:until])):
        raise ValueError("action feedback is not paired")
    with tempfile.TemporaryDirectory() as work:
        paths = []
        differences = []
        for i, (l,r) in enumerate(zip(a[:until], b[:until])):
            originals = []
            for root, row in zip(roots, (l, r)):
                path = Path(work) / (row["image"] + ".ppm")
                if not path.exists():
                    journal.restore_frame(root, row["image"], path)
                originals.append(path)
            if l["image"] == r["image"]:
                paths.append(originals + originals)
                continue
            with Image.open(originals[0]) as u, Image.open(originals[1]) as v:
                x,y,w,h = area
                if not 0 <= x < x+w <= u.width or not 0 <= y < y+h <= u.height:
                    raise ValueError("test region outside screen")
                delta = ImageChops.difference(u, v)
                box = (x,y,x+w,y+h)
                changes = dict(window=i+1, bbox=delta.getbbox())
                delta.paste((0,0,0), box)
                changes["residual"] = delta.getbbox()
                differences.append(changes)
                forks = []
                for j, (src,other) in enumerate(((u,v),(v,u))):
                    alt = src.copy()
                    alt.paste(other.crop(box),box)
                    dst = Path(work) / f"arm{j}-{i}.ppm"
                    alt.save(dst)
                    forks.append(dst)
                paths.append(originals + forks)

        def replay(arm):
            with journal.process(dict(meta[0]["config"], verify=False, bare=True)) as (_, query, _):
                return [(rec["keys"], rec["motor"]) for rec in
                        (query(dict(frame=str(frames[arm]), feedback=r["executed"]))
                         for frames,r in zip(paths,a[:until], strict=True))]
        with ThreadPoolExecutor(max_workers=4) as pool:
            left,right,lr,rl = list(pool.map(replay, range(4)))
        for original, replayed in zip((a,b),(left,right)):
            if replayed != [(r["keys"],r["motor"]) for r in original[:until]]:
                raise ValueError("original motor replay diverged")
        return dict(first_difference=until, area=area, changes=differences,
                    differences=sum(x["sent"]!=y["sent"] for x,y in zip(a,b)),
                    counterfactual_a_matches_b=lr==right, counterfactual_b_matches_a=rl==left,
                    original_decisions=[r[until-1]["sent"] for r in (a,b)])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("first", type=Path)
    parser.add_argument("second", type=Path)
    parser.add_argument("--area", nargs=4, type=int, required=True, metavar=("X","Y","W","H"))
    args = parser.parse_args()
    print(json.dumps(pair(args.first, args.second, args.area), indent=2))
