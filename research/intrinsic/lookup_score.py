"""H243. Post hoc only. Verify each listing and read a single unsent glyph from the terminal."""
import numpy as np
from observatory import journal
from .audit import require
from . import folder_lines as visual, lookup_study as lab, need_score
from .follow_lines import STEP, digest
from .sequence_origin import archive

ANSWER=slice(3*STEP,4*STEP)


def reference(root):
    """Deduce the alphabet from separate old rendered transitions, never from test answers."""
    prior=root.parent/"H136"
    _,_,examples=archive(prior,"tests")
    letters={}
    for key in "abcdefghijklmnopqrstuvwxyz":
        found=set()
        for row in examples:
            if row["external"]==[key] and row["slot"]==0:
                require(not row["sent"] and row["cue"]==[key],"external alphabet")
                found.add(digest(visual.image(prior/"tests",row["after"])[1][:STEP]))
        require(len(found)==1 and next(iter(found)) not in letters,"ambiguous glyph")
        letters[found.pop()]=key
    origin=root.parent/"H239/setup"
    _,_,(prompt,typed,echo,output)=visual.anchors(origin)
    home=visual.words(output)
    prior_entries=visual.read(origin/"meta.json")["entries"]
    initials,ends={},set()
    for entry in prior_entries:
        screen=visual.image(origin,entry["listed"])[1]
        word=visual.listing(screen[STEP:3*STEP],home)
        key=entry["name"][0].lower()
        require(initials.setdefault(key,digest(word[0]))==digest(word[0]),"original initials")
        ends.add(digest(word[1:]))
        if entry["answer"]:
            line=visual.image(origin,entry["answer"])[1][ANSWER]
            require(letters.get(digest(line))==key,"H239 answer in H136 alphabet")
    return dict(letters=letters,prompt=prompt,typed=typed,echo=echo,home=home,
                initials=initials,ends=ends,proof=journal.fingerprint(prior/"tests/audit.json"))


def inserted(block,home,name):
    """Match the unchanged originals in column order. Desktop precedes Dfern."""
    upper,lower=visual.words(block[:STEP]),visual.words(block[STEP:])
    require(len(upper)==5 and len(lower)==4 and len(home)==8,"wrong listing dimensions")
    words=[x for pair in zip(upper[:-1],lower,strict=True) for x in pair]+upper[-1:]
    positions=[i for i in range(len(words)) if len(words[i])==5 and all(
        np.array_equal(a,b) for a,b in zip(words[:i]+words[i+1:],home,strict=True))]
    require(positions==[1 if name=="Dfern" else 0],"unexpected position or changed original entry")
    return words[positions[0]]


def listings(folder,batches,ref):
    """Verify all 12 visible source presentations and use them to check any own lookup."""
    sources={}
    suffixes=set()
    for trial,batch in enumerate(batches):
        name=lab.NAMES[trial%4]
        screen=visual.image(folder,batch[0]["image"])[1]
        if lab.CONDITIONS[trial//4]=="missing":
            require(np.array_equal(screen[:STEP],ref["prompt"]) and not screen[STEP:].any(),
                    "source already shown")
            continue
        require(np.array_equal(screen[:STEP],ref["echo"]) and np.array_equal(screen[ANSWER],ref["prompt"])
                and not screen[4*STEP:].any(),"wrong terminal history")
        word=inserted(screen[STEP:3*STEP],ref["home"],name)
        require(digest(word[0])==ref["initials"][name[0].lower()],"incorrect first glyph")
        suffixes.add(digest(word[1:]))
        require(np.array_equal(sources.setdefault(name,screen),screen),"different output for same name")
    require(len(sources)==4 and len({digest(s) for s in sources.values()})==4 and
            len(suffixes)==1 and suffixes.isdisjoint(ref["ends"]),"new common suffix")
    return sources


def evaluate(folder,batch,ref,sources,bands):
    trial=batch[0]["trial"]
    condition,name=lab.CONDITIONS[trial//4],lab.NAMES[trial%4]
    first_name="Desktop" if name=="Dfern" else name
    planned_expected=name[-1] if condition=="last" else name[0].lower()
    expected=first_name[-1] if condition=="last" else first_name[0].lower()
    visible=condition!="missing"
    task=batch[0]["task"]
    turns=batch[1:]
    require(len(turns)==8 and not batch[0]["sent"] and all(r["trial"]==trial and r["task"]==task
            and r["slot"]==i for i,r in enumerate(batch)),"test layout")
    slots=[(r["sent"] or [None])[0] for r in turns]
    taps=[p for p in slots if p is not None]
    answer,submissions,corrections=need_score.transcribe(turns)
    source=sources[name]
    queries=[s for s in submissions if s["text"]=="ls"]
    for s in queries:
        row=batch[s["slot"]]
        before=visual.image(folder,row["image"])[1]
        after=visual.image(folder,row["after"])[1]
        # Verify the full new listing at the actual command line, including the new prompt.
        matches=[]
        for i in range(7):
            y=i*STEP
            if (np.array_equal(before[y:y+STEP],ref["typed"]) and not before[y+STEP:].any()
                    and np.array_equal(after[:y],before[:y]) and
                    np.array_equal(after[y:y+4*STEP],source[:4*STEP]) and not after[y+4*STEP:].any()):
                matches.append(i)
        s["line"]=matches[0] if len(matches)==1 else None
    listed=any(s["line"] is not None for s in queries)
    text,screen=visual.image(folder,turns[-1]["after"])
    require(text.tobytes()==bands[task],"final text")
    retained=np.array_equal(screen[:3*STEP],source[:3*STEP]) and not screen[4*STEP:].any()
    glyph=ref["letters"].get(digest(screen[ANSWER])) if retained else None
    exact=taps==([] if visible else ["l","s","ret"])+[expected]
    primary=bool(exact and (visible or listed) and glyph==answer==expected)
    return dict(trial=trial,name=name,condition=condition,task=task,expected=expected,visible=visible,
                first_name=first_name,new_first=first_name==name,planned_expected=planned_expected,
                slots=slots,taps=taps,answer=answer,visible_answer=glyph,submissions=submissions,
                queried=bool(queries),listed=listed,exact=exact,primary=primary,corrections=corrections,
                retained=bool(retained),first=next(iter(taps),None),silent=not taps,
                final_image=turns[-1]["after"])
