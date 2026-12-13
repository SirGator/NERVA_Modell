"""H239/H240. Offline RGB evidence for a new listing and one unsubmitted letter.

The four new folders have no recorded answer. Only a single prompt line
can be compared with the eight teaching examples at the same position.
"""
from itertools import groupby

import numpy as np
from observatory import journal
from . import follow_lines as lines, need_score
from .audit import require
from .follow_lines import TOP, STEP, LEFT, RIGHT, digest
from .terminal_audit import pixels, read

LETTERS = "abcd"
SUFFIXES = ("arch", "bell", "blue")
ANSWER_Y = TOP + 3*STEP


def image(folder, key):
    rgb = np.frombuffer(pixels(folder, key), np.uint8).reshape(800, 1280, 3)
    return rgb[80:135], rgb[TOP:TOP+10*STEP, LEFT:RIGHT]


def anchors(folder):
    """Unchanged command, echo, prompt, home entries and assignment bands."""
    root = folder.parent.parent
    lab = root/"H220"
    book = lines.calibration(lab, journal.fingerprint(lab/"tests/audit.json"))
    start = root/"H223/setup"
    question = root/"H237/setup"
    text = image(start, read(start/"meta.json")["initial"])[0]
    key, = [e["image"] for e in read(question/"meta.json")["entries"] if e["task"] == 34]
    return text, image(question, key)[0], book[0]


def words(row):
    """Split a terminal row into nonblank runs of ten-pixel character cells."""
    cells = row[:,1:801].reshape(STEP, 80, 10, 3).transpose(1,0,2,3)
    return [cells[list(group)] for ink,group in groupby(range(80), lambda j:bool(cells[j].any())) if ink]


def listing(block, home):
    """Check all eight older entries in the new column-major layout."""
    upper, lower = words(block[:STEP]), words(block[STEP:])
    require(len(upper) == 5 and len(lower) == 4 and len(upper[0]) == 5 and
            all(np.array_equal(a,b) for a,b in
                zip([x for pair in zip(lower, upper[1:], strict=True) for x in pair], home, strict=True)),
            "changed folder order or missing original entry")
    return upper[0]


def references(folder, entries):
    """Return one JSON-compatible record per name. Blue entries must have no answer."""
    names = {letter.upper()+suffix for letter in LETTERS for suffix in SUFFIXES}
    require(len(entries) == len(names) and {e["name"] for e in entries} == names, "folder coverage")
    first, second, (prompt, typed, echo, output) = anchors(folder)
    home = words(output)
    require(len(home) == 8 and not np.array_equal(first, second), "original layout")
    refs, letters, initials, suffixes = {}, {}, {}, {}
    for entry in entries:
        name = entry["name"]
        expected, suffix = name[0].lower(), name[1:]
        require((entry["answer"] is None) == (suffix == "blue"), "answer outside teaching")
        if "quiet" in entry:
            require((entry["quiet"] is None) == (entry["answer"] is None), "quiet outside teaching")
        for field in ("initial", "typed", "listed", "question", "answer"):
            if entry[field] is None:
                continue
            band, screen = image(folder, entry[field])
            require(np.array_equal(band, second if field in ("question","answer") else first),
                    f"assignment at {name}/{field}")
            if field == "initial":
                initial = screen
                require(np.array_equal(screen[:STEP], prompt) and not screen[STEP:].any(),
                        "nonempty initial prompt")
            elif field == "typed":
                before = screen
                require(np.array_equal(screen[:STEP], typed) and not screen[STEP:].any(), "typed ls")
            elif field == "listed":
                after = screen
                require(np.array_equal(screen[:STEP], echo) and np.array_equal(screen[3*STEP:4*STEP], prompt)
                        and not screen[4*STEP:].any(), "echo or following prompt")
                block = screen[STEP:3*STEP]
                word = listing(block, home)
                require(initials.setdefault(expected, digest(word[0])) == digest(word[0]) and
                        suffixes.setdefault(suffix, digest(word[1:])) == digest(word[1:]), "unstable glyphs")
            elif field == "question":
                require(np.array_equal(screen, after), "terminal changed during question")
            else:
                line = screen[3*STEP:4*STEP]
                # The old cursor covers x=381..390. The new one must be exactly one cell later.
                x = 381-LEFT
                require(np.array_equal(screen[:3*STEP], after[:3*STEP]) and not screen[4*STEP:].any()
                        and np.array_equal(line[:,:x], prompt[:,:x])
                        and np.array_equal(line[:,x+10:x+20], prompt[:,x:x+10])
                        and np.array_equal(line[:,x+20:], prompt[:,x+20:])
                        and line[:,x:x+10].any() and not np.array_equal(line[:,x:x+10], prompt[:,x:x+10])
                        and letters.setdefault(expected, digest(line)) == digest(line), "answer glyph")
                if entry.get("quiet") is not None:
                    q_text, q_screen = image(folder, entry["quiet"])
                    require(np.array_equal(q_text, band) and np.array_equal(q_screen, screen),
                            "answer changed before quiet frame")
        refs[name] = dict({k:entry[k] for k in ("name","initial","typed","listed","question","answer")},
                          quiet=entry.get("quiet"), expected=expected,
                          initial_hash=digest(initial), typed_hash=digest(before),
                          listed_hash=digest(after), listing_hash=digest(block), line_hash=lines.line(block),
                          changed_pixels=int(block.any(2).sum()), answer_y=ANSWER_Y, answer_height=STEP,
                          first_band=digest(first), question_band=digest(second))
    require(len({v["listing_hash"] for v in refs.values()}) == len(names) and
            len(set(initials.values())) == len(set(letters.values())) == 4 and
            len(set(suffixes.values())) == 3, "indistinct listings or letters")
    for item in refs.values():
        item["letter_hash"] = letters[item["expected"]]
    return refs


def evaluate(folder, rows, refs, name):
    """Score the actual first Enter, then the free answer. No substitutions after an error."""
    require(len(rows) == 17 and name in refs and all(
        (r["trial"],r["i"],r["slot"],r["role"],r["task"]) ==
        (rows[0]["trial"],rows[0]["i"]+j,j,"own" if j else "preview",8 if j<9 else 34)
        for j,r in enumerate(rows)) and not rows[0]["sent"], "episode layout")
    ref = refs[name]
    expected = ref["expected"]
    def matches(key, band, frame):
        text, view = image(folder, key)
        return digest(text) == ref[band] and digest(view) == ref[frame]
    first = lines.original.outcome(rows[1:9], folder, [{ref["line_hash"]}, set()])
    first["verified_start"] = matches(rows[0]["image"], "first_band", "initial_hash")
    for j,s in enumerate(first["submissions"]):
        r = rows[s["i"]-rows[0]["i"]]
        s["before"] = r["image"]
        s["matches_line"] = bool(j == 0 and first["verified_start"] and s["typed_line"] == "ls"
            and matches(s["before"], "first_band", "typed_hash")
            and matches(s["after"], "first_band", "listed_hash"))
        s["changed_pixels"] = int(np.any(
            image(folder, s["before"])[1][STEP:3*STEP] != image(folder, s["after"])[1][STEP:3*STEP],
            axis=2).sum())
    first["intermediate"] = any(s["matches_line"] for s in first["submissions"])
    first["primary"] = (first["exact"] and first["intermediate"]
                        and matches(rows[8]["after"], "first_band", "listed_hash"))
    turns = rows[9:]
    valid = first["primary"] and matches(turns[0]["image"], "question_band", "listed_hash")
    answer, submissions, corrections = need_score.transcribe(turns)
    for s in submissions:
        s.update(typed_line=s["text"], after=rows[s["slot"]]["after"])
    slots = [(r["sent"] or [None])[0] for r in turns]
    taps = [k for k in slots if k]
    final = turns[-1]["after"]
    text, screen = image(folder, final)
    old = image(folder, turns[0]["image"])[1]
    retained = bool(np.array_equal(old[:3*STEP], screen[:3*STEP]) and not screen[4*STEP:].any()
                    and digest(text) == ref["question_band"])
    letters = {item["letter_hash"]:item["expected"] for item in refs.values() if item["answer"] is not None}
    decoded = letters.get(digest(screen[3*STEP:4*STEP])) if retained else None
    primary = valid and taps == [expected] and decoded == expected
    return dict(name=name, trial=rows[0]["trial"], episode=rows[0]["episode"], task=34,
                previous=first, expected=expected, target=[expected], verified_start=valid, visible=valid,
                answer=answer, unsubmitted=answer, answer_exact=answer == expected, visible_answer=decoded,
                answer_visible=decoded == expected, retained=retained, primary=primary, both=primary,
                first=bool(taps and taps[0] == expected), first_free=slots[0] == expected,
                prefix=int(bool(taps and taps[0] == expected)), exact=taps == [expected],
                slots=slots, taps=taps, submissions=submissions, silent=not taps, empty=not answer,
                pauses=slots.count(None), enters=len(submissions), backspaces=taps.count("backspace"),
                corrections=corrections, submitted_answer=any(s["text"] == expected for s in submissions),
                wrong_answer=bool(answer) and answer != expected, final_image=final)
