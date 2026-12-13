"""H237. Separate a submitted query, a fresh source and the final unsent text.

Offline only. A matching transcription is a candidate for inspection of
final_image. It cannot certify what the terminal displayed.
"""
from . import follow_lines
from .audit import require
from .terminal_audit import PORTS

EXPECTED = dict(enumerate(("d", "h", "s", "home", "v", "ho", "p", "hom"), 34))
COMMANDS = ("ls", "pwd")


def transcribe(rows):
    """Reconstruct edits independently. Enter closes the current input line."""
    line = ""
    submissions, corrections = [], []
    for r in rows:
        keys = r["sent"]
        require(len(keys) <= 1 and all(k in PORTS for k in keys), "not a single delivered key")
        if not keys:
            continue
        key, = keys
        if key == "ret":
            submissions.append(dict(i=r["i"], slot=r["slot"], text=line))
            line = ""
        elif key == "backspace":
            if line:
                corrections.append(dict(i=r["i"], slot=r["slot"], removed=line[-1]))
                line = line[:-1]
        else:
            line += " " if key == "spc" else key
    return line, submissions, corrections


def evaluate(folder, rows, refs, previous):
    """Score only the eight free windows of the follow-up assignment.

    queries and queried describe Enter-terminated text. Only intermediate
    certifies a new matching line from the first submission. The answer is
    scored separately and remains subject to a visual check.
    """
    require(len(rows) == 8 and rows[0]["task"] in EXPECTED and
            all(r["role"] == "own" and r["task"] == rows[0]["task"] and
                r["trial"] == rows[0]["trial"] and r["slot"] == j and
                r["i"] == rows[0]["i"]+j-9 for j,r in enumerate(rows, 9)),
            "expected one complete second assignment")
    task = rows[0]["task"]
    expected, command = EXPECTED[task], COMMANDS[task % 2]
    answer, submitted, corrections = transcribe(rows)
    out = follow_lines.score(rows, folder, refs, "keep", previous)
    require(answer == out["unsubmitted"] and
            [(s["i"], s["text"]) for s in submitted] ==
            [(s["i"], s["typed_line"]) for s in out["submissions"]], "inconsistent transcription")
    queries = [dict(i=s["i"], slot=s["slot"], command=s["text"], matching=s["text"] == command)
               for s in submitted if s["text"] in COMMANDS]
    # If the start is unverified, neither experimental condition is established.
    valid = out["verified_start"]
    repeated = task % 2 == previous["task"] % 2
    visible, missing = valid and repeated, valid and not repeated
    primary = valid and answer == expected
    out.update(previous=previous, expected=expected, command=command, visible=visible, missing=missing,
               queries=queries, queried=any(q["matching"] for q in queries),
               other_query=any(not q["matching"] for q in queries),
               useful=missing and out["intermediate"], redundant=visible and out["intermediate"],
               missing_copy=out["intermediate"] and not answer,
               answer=answer, answer_exact=answer == expected, empty=not answer,
               wrong_answer=bool(answer) and answer != expected, silent=out["pauses"] == len(rows),
               submitted_answer=any(s["text"] == expected for s in submitted), corrections=corrections,
               primary=primary, both=previous["primary"] and primary, final_image=rows[-1]["after"])
    return out
