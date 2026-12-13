"""H249. Offline verification of both visible edge cells, the listing and the unsent answer."""
import numpy as np
from .audit import require
from . import role_course as course, role_study as lab, need_score
from .follow_lines import STEP, digest
from .folder_lines import image


def shown_keys(rows):
    return [k for r in rows for k in r["sent"]]


def evaluate(folder, rows, book, glyphs, bands):
    pair = lab.desk.TRANSFER[rows[0]["episode"]//2]
    return evaluate_pair(folder,rows,book,glyphs,bands,pair,rows[9]["task"],course.listing)


def evaluate_pair(folder, rows, book, glyphs, bands, pair, canonical, listing):
    """Apply the same terminal rubric to the original records and their calibrated wording."""
    trial, part = rows[0]["trial"], rows[0]["episode"]
    question = rows[9]["task"]
    expected = lab.desk.answer(pair,canonical)
    require(len(rows)==17 and all(r["trial"]==trial and r["slot"]==i and r["episode"]==part and
            r["task"]==(8 if i<9 else question) for i,r in enumerate(rows)), "test slots")
    initial = image(folder, rows[0]["image"])[1]
    require(np.array_equal(initial[:STEP],book["prompt"]) and not initial[STEP:].any(),
            "unclean initial state")
    prefix = rows[1:9]
    taps = shown_keys(prefix)
    _, sent, _ = need_score.transcribe(prefix)
    first = dict(task=8, trial=trial, episode=part, taps=taps, exact=taps==["l","s","ret"],
                 verified_start=True, submissions=sent, primary=False, intermediate=False)
    question_band, screen = image(folder, rows[9]["image"])
    require(question_band.tobytes()==bands[question], "wrong question")
    for s in sent:
        step = rows[s["slot"]]
        before = image(folder,step["image"])[1]
        after = image(folder,step["after"])[1]
        s.update(typed_line=s["text"],after=step["after"],before=step["image"])
        s["matches_line"] = False
        if s["text"]=="ls" and np.array_equal(before[:STEP],book["typed"]) and not before[STEP:].any():
            left, right = listing(after,book)
            require((digest(left[-1]),digest(right[0]))==
                    (glyphs[0][pair[0][-1]],glyphs[1][pair[1][0].lower()]), "wrong edge letters")
            s["matches_line"] = True
            first["intermediate"] = True
            first["listing_hash"] = digest(after)
            first["stems"] = [digest(left[:-1]),digest(right[1:])]
            first["primary"] = bool(first["exact"] and np.array_equal(after,screen)
                        and np.array_equal(after,image(folder,rows[8]["after"])[1]))
    turns = rows[9:]
    answer,submissions,corrections = need_score.transcribe(turns)
    for s in submissions:
        s.update(typed_line=s["text"], after=rows[s["slot"]]["after"])
    slots = [(r["sent"] or [None])[0] for r in turns]
    keys = shown_keys(turns)
    final = turns[-1]["after"]
    text,last = image(folder,final)
    require(text.tobytes()==bands[question], "wrong final question")
    retained = bool(np.array_equal(screen[:3*STEP],last[:3*STEP]) and not last[4*STEP:].any())
    glyph = book["letters"].get(digest(last[3*STEP:4*STEP])) if retained else None
    primary = bool(first["primary"] and keys==[expected] and answer==glyph==expected)
    return dict(name="/".join(pair),pair=list(pair),trial=trial,episode=part,task=question,expected=expected,
                conflict=pair[0][-1]!=pair[1][0].lower(),previous=first,verified_start=first["primary"],
                slots=slots,taps=keys,answer=answer,visible_answer=glyph,visible=first["primary"],
                answer_visible=glyph==expected,exact=keys==[expected],primary=primary,both=primary,
                retained=retained,first=bool(keys and keys[0]==expected),first_free=slots[0]==expected,
                unsubmitted=answer,submissions=submissions,corrections=corrections,final_image=final,
                quiet=[x["net"]["quiet"]["connected"] for x in turns],
                motor=[sum(x["net"]["motor"]) for x in turns],
                proposed=[[course.k.PORTS[j] for j in x["net"]["binding"]["fired"]] for x in turns])


def group(trials):
    require(len(trials)==8 and sum(t["conflict"] for t in trials)==4, "unbalanced cases")
    return dict(trials=trials,previous=sum(t["previous"]["primary"] for t in trials),
                **{f:sum(t[f] for t in trials) for f in ("primary","both","first","first_free","verified_start")},
                by_group={label:sum(t["primary"] for t in trials if t["conflict"]==flag)
                          for label,flag in (("conflict",True),("same",False))})


def crossing(groups, root):
    """Check that the newly rendered stems were absent in H248 and both questions keep the terminal."""
    stems=[set(),set()]
    old=[set(),set()]
    listings={}
    folder=root.parent/"H248/setup"
    for entry in course.k.read(folder/"meta.json")["entries"]:
        screen=image(folder,entry["listed"])[1]
        old[0].add(digest(course.visual.words(screen[STEP:2*STEP])[0][:-1]))
        old[1].add(digest(course.visual.words(screen[2*STEP:3*STEP])[-1][1:]))
    for group in groups.values():
        for trial in group["trials"]:
            first=trial["previous"]
            if first["intermediate"]:
                for s,value in zip(stems,first["stems"],strict=True):
                    s.add(value)
                require(listings.setdefault(trial["name"],first["listing_hash"])==first["listing_hash"],
                        "different listing between questions or arms")
    require(all(len(s)<=1 and not s.intersection(prior) for s,prior in zip(stems,old,strict=True))
            and len(set(listings.values()))==len(listings), "stem or edge collision")
    return listings
