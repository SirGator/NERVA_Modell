"""H257. Verify six-letter folder names and competing proposals at successive prompt positions."""
import argparse
import os
from pathlib import Path

import numpy as np
from observatory import journal
from .audit import require
from . import edge_study as lab, shift_audit as ref, role_score as score, role_course as course
from .follow_lines import STEP, digest
from .folder_lines import image, words
from .hundred_controls import memory_limit
from .sequence_origin import archive, raster


def gestures(trial):
    return lab.gestures(lab.PAIRS[lab.CASES[trial][0]])


def references(root,book,glyphs):
    """Recover reference cells from earlier GUI listings and visible single-letter answers."""
    original=root.parent/"H249"
    _,audit,rows=archive(original,"tests")
    require(audit["arms"]["joined"]["primary"]==8,"reference trials")
    suffixes,single={},{}
    for t in audit["arms"]["joined"]["trials"]:
        r=rows[17*t["trial"]+9]
        left,right=course.listing(image(original/"tests",r["image"])[1],book)
        key=t["pair"][1]
        suffixes[key]=digest(right)
        stem=digest(left[:4])
        for char,cell in zip("Brin",left[:4],strict=True):
            require(suffixes.setdefault(char,digest(cell))==digest(cell),"inconsistent reference stem")
        reply=image(original/"tests",r["after"])[1][3*STEP:4*STEP]
        letter=book["letters"].get(digest(reply))
        require(stem==suffixes.setdefault("Brin",stem) and letter==t["expected"],"old stem or key")
        single[letter]=reply
    require(set(single)=={"x","y"} and {"Xmint","Ymint"}<=suffixes.keys(),"old evidence")
    alphabet=root.parent/"H136"
    _,_,examples=archive(alphabet,"tests")
    for row in examples:
        if len(row["external"])==1 and row["slot"]==0 and row["external"][0] in book["letters"].values():
            letter,=row["external"]
            line=image(alphabet/"tests",row["after"])[1][:STEP]
            require(book["letters"].get(digest(line))==letter and
                    np.array_equal(single.setdefault(letter,line),line),"inconsistent alphabet")
    require(len(single)==26,"incomplete alphabet")
    lesson=root.parent/"H248/setup"
    first=lab.k.read(lesson/"meta.json")["entries"][0]
    require(first["pair"][1]=="Xvale","reference a")
    _,right=course.listing(image(lesson,first["listed"])[1],book)
    cells=dict(glyphs[0],a=digest(right[2]))
    require(len(set(cells.values()))==3,"distinct fifth letters")
    return suffixes,cells,single


def listing(screen,book,pair,refs,*,length=6):
    upper,lower=(words(screen[i*STEP:(i+1)*STEP]) for i in (1,2))
    require(len(upper)==len(lower)==5 and len(upper[0])==length==len(pair[0]) and len(lower[-1])==5,"list geometry")
    middle=[w for a,b in zip(upper,lower,strict=True) for w in (a,b)][1:-1]
    require(len(book["home"])==8 and all(np.array_equal(a,b) for a,b in zip(middle,book["home"],strict=True))
            and np.array_equal(screen[:STEP],book["echo"])
            and np.array_equal(screen[3*STEP:4*STEP],book["prompt"]) and not screen[4*STEP:].any(),
            "old listing changed")
    left,right=upper[0],lower[-1]
    suffixes,cells,_=refs
    letters={**suffixes,**cells}
    require(digest(right)==suffixes[pair[1]] and [digest(cell) for cell in left]==
            [letters[item] for item in pair[0]],"wrong terminal cells")
    return left,right


def prompt_letters(line,single):
    """Offline independent check for a single or two adjacent known glyphs with the cursor."""
    for a,first in single.items():
        if np.array_equal(first,line):
            return a
        if not np.array_equal(line[:,:161],first[:,:161]):
            continue
        for b,last in single.items():
            # The first character begins 151 pixels from the calibrated left edge.
            if np.array_equal(line,np.hstack((first[:,:161],last[:,151:-10]))):
                return a+b
    return None


def evaluate(folder,rows,book,glyphs,bands,refs):
    index=rows[0]["trial"]
    part,task=lab.CASES[index]
    pair=lab.PAIRS[part]
    require(rows[9]["task"]==task and rows[0]["episode"]==index,"wrong question or episode")
    q=ref.baseline.canonical(task)
    result=score.evaluate_pair(folder,rows,book,glyphs,bands,pair,q,
                               lambda screen,book:listing(screen,book,pair,refs))
    a,b=pair[0][-2:]
    group="neutral" if a=="a" else ("same" if a==b else "opposite")
    known=[]
    for r in rows[9:]:
        if r["sent"]:
            screen=image(folder,r["after"])[1]
            known.append(prompt_letters(screen[3*STEP:4*STEP],refs[-1]))
    result.update(canonical=q,spaces=0,indented=False,group=group,fifth=a,letters=known)
    return result


def compare(folder,rows,mask):
    comparisons=[]
    for i,j in ((0,3),(1,2),(4,7),(5,6)):
        a,b=rows[i*17+9],rows[j*17+9]
        require(a["task"]==b["task"],"different question")
        left,right=(raster(folder,r) for r in (a,b))
        changed=left!=right
        y,x=np.nonzero(changed)
        require(len(y) and 281<=x.min()<=x.max()<291 and 283<=y.min()<=y.max()<302,
                "change not confined to the sixth character")
        inside=int((((left<=71)!=(right<=71)).ravel() & mask).sum())
        comparisons.append(dict(prior=i,trial=j,task=a["task"],changed=int(len(y)),inside=inside,
                                sent=[a["sent"],b["sent"]],binding=[a["net"]["binding"],b["net"]["binding"]],
                                displacement=[a["net"]["displacement"],b["net"]["displacement"]]))
    return comparisons


def assess(root,rows,bands,glyphs,mask):
    book=course.lookup_score.reference(root)
    refs=references(root,book,glyphs)
    trials=[evaluate(root/"tests",rows[j:j+17],book,glyphs,bands,refs) for j in range(0,len(rows),17)]
    listings={}
    for t in trials:
        if t["previous"]["intermediate"]:
            value=t["previous"]["listing_hash"]
            require(listings.setdefault(t["name"],value)==value,"inconsistent list")
    require(len(set(listings.values()))==len(listings),"list collision")
    by_group={label:sum(t["primary"] for t in trials if t["group"]==label)
              for label in ("same","opposite","neutral")}
    return trials,listings,by_group,compare(root/"tests",rows,mask)


def audit(root):
    design=((0,43),(0,44),(1,44),(1,43),(2,44),(2,43),(3,43),(3,44),(4,43),(4,44),(5,44),(5,43))
    require(lab.PAIRS==(("Brinxx","Ymint"),("Brinxy","Ymint"),("Brinyy","Xmint"),
                        ("Brinyx","Xmint"),("Brinax","Ymint"),("Brinay","Xmint")),"planned names")
    ref.audit_study(root,"H257",lab,design,gestures,assess,Path(__file__))


if __name__=="__main__":
    os.umask(0o077)
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive",type=Path)
    memory_limit(100_000_000)
    audit(cli.parse_args().archive.resolve())
