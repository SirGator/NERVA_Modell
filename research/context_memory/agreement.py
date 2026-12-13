"""Post-hoc comparison of keeping a shared first choice versus the measured consensus."""
import argparse
from pathlib import Path

from document_memory import corpus as docs
from passage_memory import corpus as c, measure
from . import external, pairs, score, vote


def certificate(width, mass, exact):
    """Integer bound from CheckContextAgreement.lean, with separate self support."""
    c.check(width>=1 and 0<=mass<=vote.TICKETS and exact in (0,1,2),"invalid ticket input")
    scale = vote.RESOLUTION
    cap = (4-exact)*scale*(2*width)//(4*(2*width+1))
    return mass*cap+(vote.TICKETS-mass)*scale < mass*scale


def choose(row,key,idx):
    """Keep the two strongest proposals only if the positions agree exactly."""
    outputs = row["outputs"]
    merged = outputs[key]
    if outputs["first"]!=outputs["second"]:
        return merged,dict(common=False,certified=False,changed=False)
    alternative = outputs["first"]
    certain = False
    if key in vote.RULES:
        record = row["record"]
        rule = vote.RULES[key]
        c.check(rule["quarters"]==2,"this comparison assumes equal shares")
        a,b = record["first"][0][:2]
        c.check([a,b]==list(record["second"][0][:2]),"inconsistent common proposal")
        result = record["votes"][idx]
        units = result["units"]
        c.check(len(units)==2 and all(sum(k)==vote.TICKETS//2 for k in units),"bad budget")
        mass = sum(k[0] for k in units)
        certain = certificate(b-a+1,mass,rule.get("exact",0))
        if certain:
            c.check((a,b)==(result["start"],result["end"]) and alternative==merged,
                    "shared favourite certificate violated")
    return alternative,dict(common=True,certified=certain,changed=alternative!=merged)


def diagnose(cases,inputs,folder,mode,found):
    config = docs.read(folder/"audit.json")
    key = config["modes"][mode]
    rule = vote.RULES[key]
    c.check(rule["quarters"]==2,"this comparison assumes equal shares")
    idx = config["keys"].index(key)
    rows = docs.read(folder/"decisions.json")
    common = certified = changed = changed_text = 0
    chosen,kept,titles = [],[],[]
    for case,(text,q),row in zip(cases,inputs,rows,strict=True):
        c.check(row["key"]==pairs.address(c.Input(text,q)) and q==case.prompt.question and
                (found or text==case.prompt.context),"wrong condition")
        merged = row["outputs"][key]
        alternative,info = choose(row,key,idx)
        common += int(info["common"])
        certified += int(info["certified"])
        changed += int(info["changed"])
        changed_text += int(alternative["answer"]!=merged["answer"])
        chosen.append(measure.credit(merged["answer"],case.targets))
        kept.append(measure.credit(alternative["answer"],case.targets))
        titles.append(case.article)
    return dict(n=len(rows),key=key,common=common,certified=certified,other_span=changed,
                other_text=changed_text,chosen=measure.mean(chosen),kept=measure.mean(kept),
                keep_minus_chosen=score.paired(titles,kept,chosen),
                exact_net=sum(a["exact"]-b["exact"] for a,b in zip(kept,chosen,strict=True)))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("part",choices=("test","found","mlqa","extra"))
    for name in ("source","questions","folder","out"):
        p.add_argument(name,type=Path)
    opt = p.parse_args()
    extra = opt.part=="extra"
    cases = (external.mlqa(opt.source,True,extra=extra) if extra or opt.part=="mlqa"
             else score.german(opt.source))
    prompts = docs.read(opt.questions)
    modes = ["default","selected"] if extra else ["selected"]
    docs.write(opt.out,{k:diagnose(cases,prompts,opt.folder,k,opt.part=="found") for k in modes})
