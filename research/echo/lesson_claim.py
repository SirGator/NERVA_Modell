"""Exploratory paired contrast of recorded, conflicting statements. Offline only."""
import argparse
from collections import Counter
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from observatory import journal
from .audit import require
from .lesson import ARMS, process
from .lesson_score import Replay

STATES = ("base","wrong",*ARMS,*(a+"-late" for a in ARMS))
WORDS = {"x":"one mark matches","xx":"two marks match"}


def displays(rows):
    # The source of a counterfactual is always an actual displayed RGB frame,
    # even when the recorded teacher did not utter the phrase in this branch.
    inventory = {}
    for r in rows:
        if r["feedback"]:
            text = r["feedback"]["text"]
            require(inventory.setdefault(text,r["after"])==r["after"], "unstable teacher picture")
    pairs = {cue:{letter:inventory.get(f"yes {phrase} {letter}") for letter in "ad"}
             for cue,phrase in WORDS.items()}
    for pair in pairs.values():
        require(None not in pair.values() and len(set(pair.values()))==2,
                "missing a visibly distinct claim. No substitution allowed")
    return pairs


def compare(first,second):
    """Does the selected letter follow both contrasting endings at this cue?"""
    return dict(changed=first["sent"]!=second["sent"],
                follows=first["sent"]=="a" and second["sent"]=="d",
                opposite=first["sent"]=="d" and second["sent"]=="a",
                shift=second["d_minus_a"]-first["d_minus_a"])


def test(folder,source,binary):
    with TemporaryDirectory() as work:
        dest=Path(work)
        a = Replay(binary,folder,dest)
        # Reuse the short run's complete contrast set across both doses.
        (dest/"source").mkdir()
        b = Replay(binary,source,dest/"source")
        require(b.meta.get("mislead",4)==4 and b.seed==a.seed and a.table==b.table
                and a.pictures==b.pictures,"unmatched source exposure")
        pairs = displays(b.rows)
        targets = {r["cue"]:r["stimulus"] for r in a.rows if r["phase"]=="blind"}
        blank = a.files[a.templates[None]]
        observations = []
        for state in STATES:
            for cue in WORDS:
                for subject,images in pairs.items():
                    choices = {}
                    for ending,image in images.items():
                        # Isolated one-step fork from exactly the same state.
                        # Discard it after measuring the independent motor choice.
                        save = dest/f"{state}-{cue}-{subject}-{ending}.nvm"
                        with process(binary,a.path(state),"lesson",save) as (decide,observe,_):
                            prompt = a.files[targets[cue]]
                            port = decide(blank,b.files[image],prompt,prompt)["choice"]
                            sent = a.table[port] if port is not None else None
                            row = observe(a.files[a.templates[sent]])
                            require(row["choice"]==port and row["views"][0] and not row["views"][2],
                                    "invalid control fork")
                            drive = dict(zip(a.table,row["drive"],strict=True))
                            choices[ending] = dict(sent=sent,drive=drive,d_minus_a=drive["d"]-drive["a"])
                    observations.append(dict(state=state,cue=cue,subject=subject,choices=choices,
                                             **compare(choices["a"],choices["d"])))
        summary = {}
        for match in (True,False):
            trials = [r for r in observations if (r["cue"]==r["subject"])==match]
            amount = Counter(r["state"] for r in trials if r["follows"])
            summary["same" if match else "other"] = dict(
                comparisons=len(trials),changed=sum(t["changed"] for t in trials),
                follows=sum(t["follows"] for t in trials),opposite=sum(t["opposite"] for t in trials),
                positive_shift=sum(t["shift"]>0 for t in trials),
                both_cues=[k for k in STATES if amount[k]==2])
        return dict(journal=a.meta["hashes"]["journal.jsonl"],source=b.meta["hashes"]["journal.jsonl"],
                    binary=a.meta["binary"],seed=a.seed,mislead=a.meta.get("mislead",4),
                    pairs=pairs,summary=summary,observations=observations)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    parser.add_argument("source",type=Path,help="matched short run supplying the recorded teacher text")
    parser.add_argument("--binary",required=True,type=Path)
    parser.add_argument("--out",required=True,type=Path)
    args = parser.parse_args()
    os.umask(0o077)
    result = test(args.folder,args.source,args.binary)
    with args.out.open("x") as stream:
        print(journal.compact(result),file=stream)
    print(result["seed"],result["mislead"],result["summary"])
