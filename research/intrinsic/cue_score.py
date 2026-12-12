"""H136. Physical key and post-action image scores for a single visible model character."""
from collections import Counter
import numpy as np
from .audit import require
from .terminal_audit import PORTS, pixels


def visible_copy(before, after):
    """External pixel verification only, never passed to the model.

    Compare the new glyph with the demonstration one cell to the left.
    Require that the first glyph is retained and the visible cursor moves.
    """
    def strip(rgb):
        return np.frombuffer(rgb,np.uint8).reshape(800,1280,3)[264:283,381:411]
    a,b = strip(before),strip(after)
    glyph, cursor, blank = np.split(a,3,axis=1)
    first, second, third = np.split(b,3,axis=1)
    return (not np.array_equal(glyph,blank) and not np.array_equal(glyph,cursor)
            and not np.array_equal(cursor,blank) and np.array_equal(first,glyph)
            and np.array_equal(second,glyph) and np.array_equal(third,cursor))


def trial(folder, rows, known):
    lab, first = rows[:2]
    own = rows[1:]
    require(len(own)==4 and lab["after"]==first["image"] and not first["executed"], "cue exposure")
    key = (lab["cue"] or [None])[0]
    slots = [(r["sent"] or [None])[0] for r in own]
    taps = [k for k in slots if k is not None]
    local = [PORTS[p] for p in first["net"]["local"]["fired"]]
    match = key is not None and slots[0]==key
    physical = key is not None and visible_copy(pixels(folder,first["image"]),pixels(folder,first["after"]))
    require(match == physical, "visible copy disagrees with motor event")
    return dict(trial=lab["trial"], arm=lab["arm"], task=lab["task"], cue=key, slots=slots, taps=taps,
                experienced=key in known, demo=key in tuple("lspwd"), local=local,
                first=match, visible=physical, first_sent=bool(taps and taps[0]==key),
                once=match and not any(slots[1:]), silent=not taps, pauses=slots.count(None),
                opportunities=sum(k is not None for k in slots[:-1]),
                repeats=sum(a is not None and a==b for a,b in zip(slots,slots[1:])),
                backspaces=taps.count("backspace"), enters=taps.count("ret"))


def score(trials):
    letters = [t for t in trials if t["cue"] is not None]
    def group(rows):
        counts = {k:sum(r[k] for r in rows) for k in
                  ("first","visible","first_sent","once","silent","pauses","opportunities","repeats","backspaces","enters")}
        counts.update(n=len(rows), unique=sum(t["local"]==[t["cue"]] for t in rows),
                      first_keys=dict(Counter(t["slots"][0] or "-" for t in rows)),
                      correct=[t["cue"] for t in rows if t["first"]])
        return counts
    data = {"letters":group(letters)}
    for tag in ("experienced","demo"):
        data[tag] = group([r for r in letters if r[tag]])
        data["no_"+tag] = group([r for r in letters if not r[tag]])
    return data
