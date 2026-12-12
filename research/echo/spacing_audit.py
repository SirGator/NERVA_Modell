"""E8d. Check real display intervals, forks, neural volleys and both E8c controls."""
import argparse
from pathlib import Path

from observatory import journal
from . import order_audit as order
from .audit import require
from .transfer_audit import archive

LAGS = {f"{first}{n}":n for n in (50,150,300,450,600) for first in "xy"}


def alternating(arm,seed):
    return order.cues(arm[0]+"1",seed)


def schedule(meta,prior,rows,wrong):
    table = "ad" if meta["layout"]=="normal" else "da"
    blocks = order.check_rows(rows,meta["seed"],table,arms=LAGS,order=alternating)
    require(meta.get("spacing") is True and meta.get("lesson") is True and
            meta["source"]=="demonstration" and meta["model"] is None and meta["digest"] is None
            and meta["mislead"]==prior.get("mislead")==12 and prior["rows"]==544
            and all(meta[k]==prior[k] for k in ("seed","layout","blank","templates","iso"))
            and meta["parent_binary"]==prior["binary"]
            and meta["parent_journal"]==prior["hashes"]["journal.jsonl"],"wrong E8b parent")
    require(meta["rows"]==len(rows) and meta["units"]==blocks and meta["lags"]==LAGS
            and set(meta["checkpoints"])=={"wrong",*LAGS}
            and meta["checkpoints"]["wrong"]==wrong==prior["checkpoints"]["wrong"],
            "wrong spacing schedule or initial state")
    for r in rows:
        if r["phase"]=="lesson":
            require(r["shown_demo"]-r["shown"]>=LAGS[r["arm"]]*1000,"missing presentation interval")
    return blocks


def match(rows,reference,states,earlier):
    fields = ("stage","phase","cue","example","before","after","stimulus","demonstration",
              "answer","port","sent","net")
    for first in "xy":
        arm = first+"300"
        previous = first+"1"
        a = [r for r in rows if r["arm"]==arm]
        b = [r for r in reference if r["arm"]==previous]
        require(len(a)==len(b)==24 and all(r[k]==s[k] for r,s in zip(a,b,strict=True) for k in fields)
                and states[arm]["sha256"]==earlier[previous],"E8c control mismatch")
    return {"x300":"x1","y300":"y1"}


def audit(parent,control,folder,original,binary):
    prior,_ = archive(parent,journal.fingerprint(original))
    meta,rows = archive(folder,journal.fingerprint(binary))
    previous,reference = archive(control,prior["binary"])
    blocks = schedule(meta,prior,rows,journal.fingerprint(folder/"wrong.nvm"))
    require(previous["order"] and previous["parent_journal"]==meta["parent_journal"]
            and previous["seed"]==meta["seed"] and previous["layout"]==meta["layout"]
            and all(journal.fingerprint(control/(arm+".nvm"))==previous["checkpoints"][arm]
                    for arm in ("x1","y1")),"unmatched E8c recording")
    report,_,_ = order.verify_recording(parent,folder,binary,original,meta,rows,blocks,LAGS,lags=LAGS)
    report["controls"] = match(rows,reference,report["checkpoints"],previous["checkpoints"])
    report["previous"] = previous["hashes"]["journal.jsonl"]
    report["host_gap_us"] = {arm:[r["shown_demo"]-r["shown"] for r in rows
                                  if r["arm"]==arm and r["phase"]=="lesson"] for arm in LAGS}
    return report


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab",type=Path)
    parser.add_argument("name",choices=("7811-normal","7813-reverse"))
    args = parser.parse_args()
    root,name = args.lab.resolve(),args.name
    print(journal.compact(audit(root/"long"/name,root/"order"/name,root/"spacing"/name,
                                root/"echo",root/"echo-space")))
