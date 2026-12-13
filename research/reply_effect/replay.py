"""Compare alternate sensory inputs from the same saved pre-decision state."""
from hashlib import sha256
from pathlib import Path
import tempfile

import numpy as np

from observatory import journal, paced_test, rate_audit, reply_pixels, sensory_test, teaching_audit
from . import motor


ARMS = "IKXDB"
CHANGES = ("blank", "mirror")
BACKGROUND = (241, 236, 248)


def reply_body(rgb):
    """Locate the latest text area and verify it against the detector's signature."""
    messages = reply_pixels.bubbles(rgb)
    if len(messages) < 2 or [b.role for b in messages[-2:]] != ["you", "reply"]:
        raise ValueError("expected a submission followed by a visible reply")
    # The body excludes the author, rounded edges and draft in the fixed GTK layout.
    padding = rgb[194:648, [47, 48, 163, 164, 839, 840]]
    purple = np.all(padding == BACKGROUND, axis=2).sum(axis=1) >= 5
    bounds = np.flatnonzero(np.diff(np.r_[False, purple, False])) + 194
    top, bottom = bounds[-2:]
    rect = np.s_[top:bottom, 178:836]
    body = rgb[rect]
    if (sha256(body.tobytes()).digest() != messages[-1].signature
            or np.any(body[[0, -1]] != BACKGROUND) or np.any(body[:, [0, -1]] != BACKGROUND)):
        raise ValueError("ambiguous or clipped reply text")
    return rect


def variants(rgb):
    rect = reply_body(rgb)
    for mode in CHANGES:
        altered = rgb.copy()
        altered[rect] = BACKGROUND if mode == "blank" else rgb[rect][:, ::-1]
        changed = int(np.any(rgb[rect] != altered[rect], axis=2).sum())
        yield mode, altered, changed


def trials(turns, cutoff):
    """Journal indices start at zero. The fourth press ends the next post inclusively."""
    for n, turn in enumerate(turns):
        i = turn["visible_index"]
        end = turns[n+1]["submitted"] if n+1 < len(turns) else cutoff
        if (turn["id"] != n+1 or not 1 <= turn["submitted"] <= end <= cutoff
                or i is not None and not turn["submitted"] <= i < end):
            raise ValueError("reply outside its submission interval")
        yield dict(id=turn["id"], status=turn["display_status"], fallback=bool(turn["fallback"]),
                   journal_index=i, stop_exclusive=end)


def sequence(folder, rows, checkpoint, frame, *, config, pending, save=None, replacements=None):
    """Run an original segment or replace selected frames by absolute journal index."""
    if not rows or (save is None) == (replacements is None):
        raise ValueError("expected a nonempty reference segment or an isolated intervention")
    if replacements is not None and (rows[0]["i"] not in replacements
                                     or replacements.keys() - {row["i"] for row in rows}):
        raise ValueError("invalid intervention interval")
    with journal.process(config, load_model=checkpoint, save_model=save) as (head, query, _):
        if (head["offset"] * paced_test.WIDTH + 1 != rows[0]["start"]
                or head["keys"] != ["a", "d"] or head["window_us"] != paced_test.WIDTH):
            raise ValueError("wrong checkpoint time or decoder")
        ids = motor.channels(head)
        choices = []
        sensory_changed = core_changed = False
        for n, row in enumerate(rows):
            if replacements is not None and row["i"] in replacements:
                # The same anonymous input path and the same prior action in all branches.
                rgb = replacements[row["i"]]
                if rgb.shape != (800, 1280, 3) or rgb.dtype != np.uint8:
                    raise ValueError("expected a full RGB desktop")
                frame.write_bytes(b"P6\n1280 800\n255\n" + rgb.tobytes())
            else:
                journal.restore_frame(folder, row["image"], frame)
            result = query(dict(frame=str(frame), feedback=row["executed"]))
            if (result["identical"] is not True or result["keys"] not in ([], ["a"], ["d"])
                    or any(result[k] != row[k] for k in ("start", "end"))):
                raise ValueError(f"twin, decoder or clock differs at {row['i']}")
            choice, pending = motor.decode(ids, result, pending)
            choices.append(choice)
            if save is not None:
                for key in ("keys", "motor", "spikes", "regions", "copies", "feedback"):
                    if result[key] != row[key]:
                        raise ValueError(f"original {key} diverged at {row['i']}")
            else:
                if n == 0:
                    # Supplementary diagnostics. Each entry counts spikes in one region.
                    original = [r[0] for r in row["regions"]]
                    counts = [r[0] for r in result["regions"]]
                    sensory_changed = counts[0] != original[0]
                    core_changed = counts[1:9] != original[1:9]
                # Never feed an action copy from a path that we have left.
                if result["keys"] != row["sent"]:
                    break
    return choices, pending, sensory_changed, core_changed


def run_segment(folder, rows, checkpoint, frame, *, pending=(), save=None, substitute=None):
    """PACED replies change only the first frame in the segment."""
    replacements = {rows[0]["i"]: substitute} if rows and substitute is not None else None
    choices, pending, sensory_changed, core_changed = sequence(
        folder, rows, checkpoint, frame, config=paced_test.CONFIG, pending=pending,
        save=save, replacements=replacements)
    if save is not None:
        return choices, pending
    first_motor = next((r["i"] for r, c in zip(rows, choices) if c["counts"] != r["motor"]), None)
    last = rows[len(choices)-1]
    changed = choices[-1]["keys"] != last["sent"]
    return dict(sensory_changed=sensory_changed, core_changed=core_changed,
                first_motor=first_motor, first_choice=last["i"] if changed else None,
                alternative=choices[-1] if changed else None)


def replay(folder, label, parent, prior):
    meta, _ = sensory_test.continuation(folder, parent, prior, label)
    journal.native_input(folder, meta)
    session = teaching_audit.session(folder)
    rows = list(journal.entries(folder))
    cutoff = meta["social"]["midpoint"] if label == "B" else len(rows)
    events = list(trials(session["turns"], cutoff))
    with tempfile.TemporaryDirectory() as work:
        frame = Path(work) / "camera.ppm"
        state = parent / "model.nvm"
        pending = motor.initial_pending(parent, prior)
        seen = [e for e in events if e["journal_index"] is not None]
        reference, points = [], {}
        for i in [e["journal_index"] for e in seen] + [len(rows)]:
            point = Path(work) / f"{i}.nvm"
            choices, pending = run_segment(folder, rows[len(reference):i], state, frame,
                                           pending=pending, save=point)
            reference.extend(choices)
            points[i] = point, pending
            state = point
        if journal.fingerprint(state) != meta["native"]["sha256"]:
            raise ValueError(f"{label} original trajectory did not reproduce the live state")
        # A branch never advances a later checkpoint or changes another branch's inputs.
        for event in seen:
            i = event["journal_index"]
            point, pending = points[i]
            rgb = np.asarray(rate_audit.frame(folder, rows[i]["image"]))
            event.update(frame_t=rows[i]["t"], display_window=i+1, checkpoint=journal.fingerprint(point))
            for mode, altered, count in variants(rgb):
                effect = run_segment(folder, rows[i:event["stop_exclusive"]], point, frame,
                                     pending=pending, substitute=altered)
                if effect["first_choice"] is not None:
                    effect["original"] = reference[effect["first_choice"]]
                event[mode] = dict(changed_pixels=count, **effect)
    return dict(name=folder.name, journal=meta["journal_sha256"], dialogue=meta["dialogue_sha256"],
                original_windows=len(rows), final=meta["native"]["sha256"], cutoff=cutoff, events=events)
