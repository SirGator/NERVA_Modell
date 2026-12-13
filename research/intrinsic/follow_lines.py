"""H223. Verify a fresh terminal reply to the follow-up task from archived RGB frames.

The terminal geometry is calibrated on H220. No OCR, guest process, or
generated target image is involved. All y coordinates are zero-based.
"""
from functools import lru_cache
from hashlib import sha256

import numpy as np
from observatory import journal
from . import anticipation_audit as original, terminal_audit as k
from .audit import require
from .sequence_origin import archive

TOP, STEP = 264, 19
LEFT, RIGHT = 230, 1032


def screen(folder, key):
    return np.frombuffer(k.pixels(folder,key),np.uint8).reshape(800,1280,3)[:,LEFT:RIGHT]


def digest(rgb):
    return sha256(rgb.tobytes()).hexdigest()


def line(rgb):
    # Same 16 rows and 802 columns as terminal_audit.terminal_line.
    return digest(rgb[1:17])


@lru_cache(maxsize=2)
def calibration(root, audit_sha):
    folder = root/"tests"
    _,audit,rows = archive(root,"tests")
    require(root.name=="H220" and journal.fingerprint(folder/"audit.json")==audit_sha,
            "H220 calibration provenance")
    refs = {}
    for trial in audit["arms"]["local"]["trials"]:
        task = trial["task"]
        require(trial["primary"] and len(trial["submissions"])==1,"missing H220 reference")
        sub = trial["submissions"][0]
        enter = rows[sub["i"]]
        start = rows[sub["i"]-enter["slot"]]
        require(enter["task"]==task==start["task"] and enter["sent"]==["ret"]
                and enter["arm"]==start["arm"]=="local" and sub["after"]==enter["after"]
                and start["slot"]==0 and start["trial"]==enter["trial"]==trial["trial"],
                "H220 Enter or entry frame")
        first = screen(folder,start["image"])
        before = screen(folder,enter["image"])
        after = screen(folder,enter["after"])
        prompt = first[TOP:TOP+STEP].copy()
        typed = before[TOP:TOP+STEP].copy()
        echo = after[TOP:TOP+STEP].copy()
        output = after[TOP+STEP:TOP+2*STEP].copy()
        require(np.array_equal(prompt,after[TOP+2*STEP:TOP+3*STEP])
                and not first[TOP+STEP:TOP+3*STEP].any()
                and not before[TOP+STEP:TOP+3*STEP].any()
                and not np.array_equal(typed,echo) and not np.array_equal(typed,prompt)
                and line(output)==k.terminal_line(folder,enter["after"])
                and line(output) in audit["demo_line_hashes"][task%2],"H220 terminal geometry")
        sample = (prompt,typed,echo,output)
        if task%2 in refs:
            require(all(np.array_equal(a,b) for a,b in zip(sample,refs[task%2],strict=True)),
                    "different H220 terminal references for the same command")
        refs[task%2] = sample
    require(len(audit["arms"]["local"]["trials"])==8 and set(refs)=={0,1},"H220 task coverage")
    return refs


def inspect(before, after, y, reference, hashes):
    """Check all three rows, including the cursor before and after submission."""
    prompt,typed,echo,output = reference
    a = before[y+STEP:y+2*STEP]
    b = after[y+STEP:y+2*STEP]
    result = dict(command_y=y, line_y=y+STEP+1, line_before=line(a), line_after=line(b),
                  changed_pixels=int((a!=b).any(2).sum()), blank_before=not bool(a.any()),
                  echo_before=np.array_equal(before[y:y+STEP],typed),
                  echo_after=np.array_equal(after[y:y+STEP],echo),
                  full_line=np.array_equal(b,output), line_reference=line(b) in hashes,
                  prompt_before_blank=not bool(before[y+2*STEP:y+3*STEP].any()),
                  new_prompt=np.array_equal(after[y+2*STEP:y+3*STEP],prompt),
                  retained=np.array_equal(before[TOP:y],after[TOP:y]))
    result["fresh"] = all(result[key] for key in ("changed_pixels","blank_before","echo_before",
        "echo_after","full_line","line_reference","prompt_before_blank","new_prompt","retained"))
    return result


def score(own,folder,refs,arm,previous):
    """Keep the original key statistics but require an independent shifted line proof."""
    require(arm in ("keep","reset"),"follow-up condition")
    out = original.outcome(own,folder,refs)
    root = folder.parent.parent/"H220"
    book = calibration(root,journal.fingerprint(root/"tests/audit.json"))
    task = out["task"]
    require(all(r["task"]==task for r in own),"mixed follow-up")
    reference = book[task%2]
    prompt = reference[0]
    y = TOP if arm=="reset" else TOP+2*STEP
    first = screen(folder,own[0]["image"])
    # The partner task may have changed outside the terminal.
    ready = np.array_equal(first[y:y+STEP],prompt) and not first[y+STEP:y+3*STEP].any()
    if arm=="keep":
        ready = bool(ready and previous["primary"])
        if ready:
            _,_,echo,output = book[previous["task"]%2]
            ready = (np.array_equal(first[TOP:TOP+STEP],echo)
                     and np.array_equal(first[TOP+STEP:y],output))
    out.update(verified_start=bool(ready),command_y=y,line_y=y+STEP+1,
               reference_line=line(reference[3]))
    submissions = [r for r in own if r["sent"]==["ret"]]
    for j,(row,sub) in enumerate(zip(submissions,out["submissions"],strict=True)):
        require(sub["i"]==row["i"] and sub["after"]==row["after"], "submission order")
        sub.update(before=row["image"],matches_line=False)
        # Later Enter presses cannot rescue a failed first submission. Their
        # locations need not be regular if the shell issued an error.
        if j==0:
            before,after = (screen(folder,row[f]) for f in ("image","after"))
            proof = inspect(before,after,y,reference,refs[task%2])
            proof["prefix_preserved"] = np.array_equal(first[TOP:y],before[TOP:y])
            sub.update(proof,matches_line=bool(ready and proof["fresh"] and proof["prefix_preserved"]))
    out["intermediate"] = any(s["matches_line"] and s["typed_line"]==("ls","pwd")[task%2]
                              for s in out["submissions"][:1])
    out["primary"] = out["exact"] and out["intermediate"]
    return out
