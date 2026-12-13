"""H245. Offline multiplicity and location controls on audited H243 preview rasters."""
import argparse
from collections import Counter
import os
from pathlib import Path

import numpy as np
from observatory import journal
from . import anticipation_study, located_trace as spatial, lookup_study as lab, terminal_audit as k
from .audit import require
from .sequence_origin import archive, raster

TOP, END, BORDER = 80, 135, 7


def words(gray):
    """Return half-open ink bounds (left, top, right, bottom) in screen pixels."""
    ink = gray[TOP:END] <= 71
    xs = np.flatnonzero(ink.any(axis=0))
    require(len(xs) > 0, "blank question")
    result = []
    for part in np.split(xs,np.flatnonzero(np.diff(xs)>2*BORDER)+1):
        ys = np.flatnonzero(ink[:,part].any(axis=1))
        result.append((int(part[0]),TOP+int(ys[0]),int(part[-1])+1,TOP+int(ys[-1])+1))
    return result


def crop(grid, box):
    """Field origins that intersect a bounding rectangle, including its left and top fringe."""
    x,y,end,bottom = box
    require(BORDER <= x < end <= grid.shape[1] and BORDER <= y < bottom <= grid.shape[0],
            "incomplete field margin")
    return grid[y-BORDER:bottom,x-BORDER:end]


def histogram(grid):
    keys,counts = np.unique(grid,return_counts=True)
    return Counter(dict(zip(keys.tolist(),counts.tolist(),strict=True)))


def distance(a,b):
    """Count differing coordinates of the code vector and its L1 distance."""
    changed = [key for key in a.keys()|b.keys() if a[key]!=b[key]]
    return dict(lost=len(a.keys()-b.keys()),gained=len(b.keys()-a.keys()),
                exact=len(changed),exact_l1=sum(abs(a[x]-b[x]) for x in changed),
                capped=sum(min(a[x],b[x])<2 for x in changed),
                capped_l1=sum(abs(min(2,a[x])-min(2,b[x])) for x in changed))


def residual(full,*parts):
    rest = full.copy()
    for part in parts:
        rest.subtract(part)
    require(all(v>=0 for v in rest.values()),"overlapping or incorrect crop")
    return +rest


def view(folder,row,known):
    gray = raster(folder,row)
    grid = spatial.fields(gray)
    counts = histogram(grid)
    familiar = Counter({x:n for x,n in counts.items() if x in known})
    net = row["net"]
    source = net["source"]
    pred = source["prediction"]
    require(len(counts)==pred["active"] and len(familiar)==pred["familiar"],"wrong optical input")
    bounds = words(gray)
    require(len(bounds)==len(lab.TASKS[row["task"]].split()),"word segmentation")
    info = dict(i=row["i"],task=row["task"],sensor=row["sensor"],words=bounds,
                active=len(counts),familiar=len(familiar),zero=counts[0],
                fired=pred["fired"],raw=net["required"]["fired"])
    readout = (pred["excite"],pred["fired"],source["quiet"],net["required"])
    return dict(gray=gray,grid=grid,full=counts,known=familiar,info=info,readout=readout)


def compare(a,b):
    delta = a["gray"]!=b["gray"]
    require(not delta[264:454,230:1032].any(), "different terminal")
    return dict(gray=int(delta.sum()),outside=int(delta.sum()-delta[TOP:END].sum()),
                field_locations=int(np.count_nonzero(a["grid"]!=b["grid"])),
                all=distance(a["full"],b["full"]),known=distance(a["known"],b["known"]),
                same_readout=a["readout"]==b["readout"])


def decomposition(a,b,c,known):
    """Check all four first tokens in tasks 34, 40 and 42, plus the single last."""
    def token(v,index,width=None):
        x,y,end,bottom = v["info"]["words"][index]
        if width is not None:
            end = x+width-BORDER
            require(end+BORDER<=v["info"]["words"][index+1][0], "next word within crop")
        gray = v["gray"][y-BORDER:bottom+BORDER,x-BORDER:end+BORDER]
        tile = crop(v["grid"],(x,y,end,bottom))
        require(np.array_equal(spatial.fields(gray),tile),"word field alignment")
        return gray,tile
    tokens = [token(a,2),token(a,6),token(b,6),token(c,5)]
    first,second,kept,other = [x[1] for x in tokens]
    _,last = token(b,2)
    left = residual(a["full"],histogram(first),histogram(second))
    right = residual(b["full"],histogram(last),histogram(kept))
    # Also take a rectangle as wide as first using actual blank columns after last.
    _,wide = token(b,2,first.shape[1])
    wide_rest = residual(b["full"],histogram(wide),histogram(kept))
    equal_full = left==wide_rest
    zeros = [left.pop(0,0),right.pop(0,0)]
    f,l = histogram(first),histogram(last)
    exclusive = (f.keys()-l.keys()) & (known-{0})
    return dict(equal_gray=[bool(np.array_equal(tokens[0][0],g)) for g,_ in tokens[1:]],
                equal_first=[bool(np.array_equal(first,x)) for x in (second,kept,other)],
                first_fields=first.size,last_fields=last.size,
                first_codes=len(f),last_codes=len(l),first_nonzero=first.size-f[0],
                last_nonzero=last.size-l[0],residual_zero=zeros,residual=distance(left,right),
                residual_nonzero=[left.total(),right.total()],
                wide_equal=equal_full,wide_added=wide.size-last.size,
                wide_extra_nonzero=int(np.count_nonzero(wide[:,last.shape[1]:])),
                first_only_known=len(exclusive),
                twice_to_once=sum(a["full"][x]==2 and b["full"][x]==1 for x in exclusive),
                last_added_known=len((l.keys()-f.keys()-left.keys()) & (known-{0})))


def consistent(pairs):
    """Same direction in all four pairings. No fitted labels or code selection during testing."""
    for sign in (-1,1):
        common = set.intersection(*[{x for x in a.keys()|b.keys() if
            sign*(min(2,b[x])-min(2,a[x]))>0} for a,b in pairs])
        yield len(common)


def measure(root):
    folder = root/"tests"
    runs,audit,rows = archive(root,"tests")
    study = k.read(root/"study.json")
    path = root/"course.nvm"
    digest = journal.fingerprint(path)
    require(root.name=="H243" and len(rows)==audit["windows"]==144 and len(runs)==16
            and digest==study["artifacts"]["course.nvm"]==journal.fingerprint(root.parent/"H242/course.nvm")
            and audit["reference"]==study["reference"]==journal.fingerprint(root.parent/"H242/study.json"),
            "H243 origin")
    seen = anticipation_study.header(path)["source"]["seen"]
    known = {int(x) for x,v in seen.items() if v==2}
    pairs,counts = [],[]
    for i,name in enumerate(("Afern","Bfern","Cfern","Dfern")):
        views = []
        for trial,task,condition in ((i,34,"visible"),(i+12,40,"last"),(i+8,42,"reworded")):
            row, outcome = rows[9*trial],audit["outcomes"][trial]
            require((row["i"],row["trial"],row["task"],row["slot"],row["role"])==
                    (9*trial,trial,task,0,"preview") and not row["sent"] and not row["executed"]
                    and runs[trial]["before"]==digest and runs[trial]["first"]==row["i"]
                    and (outcome["name"],outcome["condition"],outcome["first_name"])==
                    (name,condition,"Desktop" if i==3 else name), "wrong preview")
            views.append(view(folder,row,known))
        a,b,c = views
        counts.append((a["known"],b["known"]))
        pairs.append(dict(name=name,first=outcome["first_name"],images=[x["info"] for x in views],
                          last=compare(a,b),reworded=compare(a,c),words=decomposition(a,b,c,known)))
    down,up = consistent(counts)
    return dict(protocol="H245",audit=journal.fingerprint(folder/"audit.json"),
                common_decrease=down,common_increase=up,
                course=digest,known=len(known),script=journal.fingerprint(Path(__file__)),
                plan=journal.fingerprint(Path(__file__).with_name("H245.md")),pairs=pairs)


if __name__=="__main__":
    os.umask(0o077)
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    base=cli.parse_args().archive.resolve()
    data=measure(base/"H243")
    dest=base/"H245"
    dest.mkdir(exist_ok=True)
    out=dest/"results.json"
    with out.open("x") as stream:
        print(journal.compact(data),file=stream)
    print(journal.fingerprint(out))
