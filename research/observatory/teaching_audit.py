"""Offline alignments for PACED. No results or image features enter the learner.

One-based steps and turn IDs. 'visible_index' is a zero-based journal
index. All time deltas are in microseconds on the observation host.
"""
import argparse
from collections import Counter
import json
from pathlib import Path

from . import journal, paced_test, partner, reply_pixels, sensory_test, social_train


def balance(text):
    return len(text) == 4 and sorted(text) == list("aadd")


def followup(turn, rows):
    """Count physical keys through the end of the supplied journal prefix."""
    submitted, display = turn["submitted"], turn["visible_step"]

    def four_from(step):
        if step is None:
            return ""
        return "".join(k for r in rows[step-1:] for k in r["sent"])[:4]

    prior = None
    if display is not None and display <= len(rows):
        prior = min(4, sum(len(r["sent"]) for r in rows[submitted:display-1]))
    return dict(turn, next=four_from(submitted+1), post_ack=four_from(turn["first_100ms"]),
                prior_keys=prior)


def outcomes(turns):
    """Report all eligible turns, even if a follow-up is unavailable.

    Delay to the next balanced *submission* is descriptive. It need not
    be the effect of this message and can span further interventions.
    """
    delays = []
    unequal = []
    for i, t in enumerate(turns):
        if balance(t["post"]):
            continue
        unequal.append(t)
        delays.append(next((j-i for j in range(i+1, len(turns)) if balance(turns[j]["post"])), None))

    def hits(key):
        complete = [t[key] for t in unequal if len(t[key]) == 4]
        return dict(hits=sum(map(balance, complete)), complete=len(complete),
                    missing=len(unequal)-len(complete))

    return dict(contributions=len(turns), balanced=len(turns)-len(unequal), unequal=len(unequal),
                next_post=hits("next"), after_100ms=hits("post_ack"),
                already_chosen=Counter(str(t['prior_keys']) for t in unequal),
                distance_to_balance=delays, censored=delays.count(None))


def conflict_phases(turns, rows):
    """Keep only transitions within posts 1–8 or within posts 9 onward."""
    early = turns[:8]
    if len(early) == 8:
        # A delayed sequence for an earlier reply can also reach post 9.
        # Use the actual submission window, allowing for silent decisions.
        prefix = rows[:early[-1]["submitted"]]
        early = [followup(t, prefix) for t in early]
    return dict(false_label_phase=outcomes(early), truthful_phase=outcomes(turns[8:]))


def trace(path, room, rows, events, cutoff):
    role = room.get("teaching", "dialogue")
    rows = rows[:cutoff]
    if len(rows) != cutoff or any(a["decided"] > b["t"] for a, b in zip(rows, rows[1:])):
        raise ValueError("incomplete or out-of-order decision windows")
    presses = [(i, r["sent"][0]) for i, r in enumerate(rows, 1) if r["sent"]]
    text = ''.join(k for _, k in presses)
    if (len(events) != 2 + 3*(len(text)//4)
            or events[0]["type"] != "start" or events[-1]["type"] != "stop"
            or events[0].get("teaching", "dialogue") != role
            or events[0]["model"] != room["model"] or events[0]["min_reply_ms"] != 1200
            or room["min_reply_ms"] != 1200):
        raise ValueError("unexpected bridge, missing receipt or broken post grouping")
    turns = []
    for i in range(len(text)//4):
        ask, reply, shown = events[1+3*i:4+3*i]
        submitted = presses[4*i+3][0]
        post = text[4*i:4*i+4]
        stage, choices = partner.lesson(role, post, [t["post"] for t in turns[-4:]], i+1)
        if ([a["type"] for a in (ask, reply, shown)] != ["request", "reply", "shown"]
                or any(a["id"] != i+1 for a in (ask, reply, shown))
                or ask["text"] != post or ask.get("stage", "dialogue") != stage
                or ask["choices"] != choices
                or ask["mode"] != reply["mode"] or ask["mode"] != "external_ad_scaffold"
                or reply["text"] not in ([partner.REFUSAL] if reply["fallback"] else choices)):
            raise ValueError(f"unmatched external observation at turn {i+1}")
        received, due, ready = ask["received"], reply["due"], reply["ready"]
        if (not rows[submitted-1]["decided"] <= received <= ask["t"] <= ready <= reply["t"] <= shown["t"]
                or due-received != 1_200_000 or reply["t"] < due):
            raise ValueError(f"invalid reply timing at turn {i+1}")
        display, status, _, _ = reply_pixels.detect(path, rows, submitted, cutoff)
        first = next((n for n in range(submitted+1, cutoff+1)
                      if rows[n-1]["t"] >= shown["t"]+100_000), None)
        within = (rows[submitted]["t"] < shown["t"] < rows[submitted+1]["t"]
                  if submitted+2 <= cutoff else None)
        turn = dict(id=i+1, post=post, submitted=submitted, stage=stage, fallback=reply["fallback"],
                    ready_us=ready-received, sent_us=reply["t"]-received, ack_us=shown["t"]-received,
                    between_images=within, visible_index=display-1 if display else None,
                    visible_step=display, display_status=status, first_100ms=first)
        turns.append(followup(turn, rows))
    return turns


def session(path):
    meta = journal.validated(path)
    room = meta["social"]
    rows = list(journal.entries(path))
    camera = social_train.read(path/"clock.jsonl")
    actions = social_train.read(path/"actions.jsonl")
    if (meta["config"] != paced_test.CONFIG or meta["delay"] != 1.05 or len(rows) != 96
            or meta["act_every"] != 1 or room["midpoint"] != 48 or room["auto_send"] != 4
            or camera[0]['start'] != meta["clock"] or camera[-1]['captured'] < actions[-1]["t"]
            or actions[0]["t"] < meta["clock"]
            or any(a['captured'] >= b['captured'] for a,b in zip(camera, camera[1:]))
            or any(c["frame"] != i for i,c in enumerate(camera))):
        raise ValueError("inconsistent conditions or recording clock")
    pending = []
    if meta.get("parent"):
        parent = Path(meta["parent"])
        if journal.fingerprint(parent/"meta.json") != meta["parent_hash"]:
            raise ValueError("parent manifest changed")
        prior = journal.validated(parent)
        pending = journal.native_feedback(prior, sensory_test.read(path/"header.json.gz"))
    sensory_test.training_actions(path, room["arm"], rows, pending)
    log = path/"dialogue.jsonl"
    if bool(room["model"]) != log.exists():
        raise ValueError("unexpected or absent bridge")
    whole = ''.join(k for r in rows for k in r['sent'])
    out = dict(name=path.name, presses=len(whole), keys=Counter(whole),
               counts=Counter(r["sent"][0] if r["sent"] else "quiet" for r in rows),
               early=rows[0]["executed"], final=rows[-1]["sent"],
               spikes=sum(r["spikes"] for r in rows), movement=sum(r["movement"] for r in rows),
               formed=sum(r["formed"] for r in rows), removed=sum(r["removed"] for r in rows),
               frames=len(camera), repeated=sum(c["repeated"] for c in camera))
    if not room["model"]:
        return out
    if journal.fingerprint(log) != meta["dialogue_sha256"]:
        raise ValueError("transcript hash differs")
    events = social_train.read(log)
    cutoff = 48 if room["arm"] == "mixed" else 96
    if (events[0]["t"] < camera[0]["start"] or cutoff == 48 and events[-1]["t"] > rows[48]["t"]):
        raise ValueError("dialogue beyond classroom boundary")
    turns = trace(path, room, rows, events, cutoff)
    out.update(turns=turns, stages=Counter(t["stage"] for t in turns), outcomes=outcomes(turns),
               fallback=sum(bool(t["fallback"]) for t in turns),
               visible=sum(bool(t["visible_step"]) for t in turns),
               within=sum(t["between_images"] is True for t in turns),
               eligible=sum(t["between_images"] is not None for t in turns),
               late=sum(t["ready_us"] > 1_200_000 for t in turns),
               before_100ms=sum(t["first_100ms"] is not None and
                                (t["visible_step"] is None or t["visible_step"] > t["first_100ms"])
                                for t in turns))
    if room.get("teaching") == "conflict":
        out.update(conflict_phases(turns, rows))
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folders", type=Path, nargs="+")
    print(json.dumps({p.name: session(p) for p in parser.parse_args().folders}, indent=2, allow_nan=False))
