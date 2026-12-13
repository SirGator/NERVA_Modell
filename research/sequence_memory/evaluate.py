"""Frozen test, independent associative trace replay and answer-level interventions."""
import argparse
from collections import Counter
from dataclasses import replace
import gzip
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from . import data

MODES = ("full","empty","one","direct","swap","blind","no_feedback")


def check(ok, issue):
    if not ok:
        raise ValueError(issue)


def load(path):
    contents = path.read_bytes()
    return json.loads(contents),sha256(contents).hexdigest()


def entries(inputs):
    words = []
    for line in [*inputs["sentences"],inputs["question"]]:
        for w in line:
            if w not in words:
                words.append(w)
    return words


def signature(row, vocab):
    request = row.request()
    ids = {}
    return tuple(tuple(w if w in vocab else ids.setdefault(w,len(ids)) for w in line)
                 for line in [*request["sentences"], request["question"]])


def audit(request, trace, model):
    """Check all reads against integer keys, regardless of task correctness."""
    symbols = entries(request)
    vocab = model["vocabulary"]
    mode = request.get("mode","full")
    check(trace["epoch"]==model["epoch"] and trace["seed"]==model["seed"],"incorrect checkpoint")
    def present(address,line):
        return type(address) is int and 0<=address<len(symbols) and symbols[address] in line
    active = "topic.weight" in model.get("weights",{}) and mode not in ("local","empty")
    links = trace.get("links",[])
    check(len(links)==(len(request["sentences"]) if active else 0),"incorrect reference count")
    last = None
    table = {}
    for i,(sentence,write) in enumerate(zip(request["sentences"],trace["writes"],strict=True)):
        key,src,enable,via,written = write
        if active:
            local_k,local_v,pick,old,use_key,use_value,save = links[i]
            check(all(present(w,sentence) for w in (local_k,local_v,pick)),"nonlocal topic")
            check(old==last and type(old)==type(last),"stale antecedent")
            check(all(type(flag) is bool for flag in (use_key,use_value,save)),"invalid reference gates")
            expected_k = old if use_key and old is not None else local_k
            expected_v = old if use_value and old is not None else local_v
            if mode=="swap":
                expected_k,expected_v = expected_v,expected_k
            check((key,src)==(expected_k,expected_v),"incorrect reference routing")
            if save:
                last = pick
        else:
            check(present(key,sentence) and present(src,sentence),"nonlocal input binding")
        check(all(type(w) is int for w in (key,src,written)) and
              type(enable) is bool and type(via) is bool,"invalid write")
        check(mode!="empty" or not enable,"unrequested learning")
        check(mode!="direct" or not via,"unrequested indirect transfer")
        value = table.get(src,src) if via else src
        check(value==written,"incorrect write source")
        if enable:
            table[key] = value
    check(present(trace["focus"],request["question"]),"bad probe")
    check(trace["bound"]==(mode!="blind" and trace["focus"] in table),"stale probe")
    answer = []
    ended = False
    check(1<=len(trace["steps"])<=24,"wrong termination")
    for step in trace["steps"]:
        check(not ended,"continued after end")
        q = step["query"]
        check(present(q,request["question"]),"nonlocal read")
        first = table.get(q)
        second = table.get(first,first) if mode!="one" else first
        check(step["first"]==first and step["second"]==second,"memory discrepancy")
        token = step["port"]
        if token is None:
            check(step is trace["steps"][-1],"continued after tie")
            break
        check(type(token) is int and 3<=token<len(vocab)+len(symbols) and
              0<step["strength"]<=1.00001,"bad decision")
        if token==3:
            ended = True
        elif token<len(vocab):
            answer.append(vocab[token])
        else:
            answer.append(symbols[token-len(vocab)])
    check(trace["tokens"]==answer and trace["ended"]==ended,"surface form disagrees with motor trace")
    check(ended or len(trace["steps"])==24 or trace["steps"][-1]["port"] is None,"truncated reply")
    return answer if ended else None


def native(binary, checkpoint, rows, mode, model, outfile=None, tag=""):
    requests = [dict(row.request(),mode=mode) for row in rows]
    payload = "".join(json.dumps(r,ensure_ascii=False)+"\n" for r in requests)
    raw = subprocess.check_output([binary,"sequence",checkpoint],input=payload,text=True)
    records = list(map(json.loads,raw.splitlines()))
    preds = []
    for index,(request,trace) in enumerate(zip(requests,records,strict=True)):
        preds.append(audit(request,trace,model))
        if outfile is not None:
            outfile.write(json.dumps([tag,mode,index,request,trace],separators=(",",":"),ensure_ascii=False)+"\n")
    return preds


def correct(rows,predictions):
    return [data.words(row.answer)==p for row,p in zip(rows,predictions,strict=True)]


def score(rows, predictions):
    hits = correct(rows,predictions)
    return dict(correct=sum(hits),total=len(rows),unfinished=predictions.count(None),
                by_kind={k:sum(hits[i::len(data.KINDS)]) for i,k in enumerate(data.KINDS)})


def release(i,style,row):
    """Remove only the release statement. Both direct-movement destinations are retained."""
    _,_,item,_,_,_,_,_,end,*_ = data.names("test",i)
    drops = {form.format(a=data.names("test",i)[0],b=item) for form in data.DROP[style]}
    remaining = tuple(s for s in row.sentences if s not in drops)
    check(len(remaining)+1==len(row.sentences),"ambiguous intervention")
    return replace(row,sentences=remaining,answer=f"Der {item} ist in {end}.")


def pairs(rows, changed, a, b):
    ok_a = correct(rows,a)
    ok_b = correct(changed,b)
    both = Counter()
    for i,(before,after) in enumerate(zip(rows,changed,strict=True)):
        check(before.question==after.question,"changed query")
        group = "affected" if before.answer!=after.answer else "retained"
        both[group+"_n"] += 1
        both[group] += ok_a[i] and ok_b[i]
        both[group+"_choice_changed"] += a[i]!=b[i]
    return both


def evaluate(binary, checkpoint, dest):
    import torch
    from . import network
    torch.set_num_threads(3)
    model,digest = load(checkpoint)
    vocab = model["vocabulary"]
    net = network.Network(len(vocab),reference="topic.weight" in model["weights"])
    net.load_state_dict({k:torch.tensor(w) for k,w in model["weights"].items()})
    net.eval()
    binary_digest = sha256(binary.read_bytes()).hexdigest()
    history = {signature(row,vocab) for row in data.rows("train")}
    summary = {}
    with gzip.open(dest/"traces.jsonl.gz","xt",encoding="utf-8") as output:
        for style,label in enumerate(data.STYLES):
            rows = [data.example("test",i,style) for i in range(data.TEST)]
            refs = [data.words(row.answer) for row in rows]
            reference = network.predict(net,rows,vocab,hard=False)
            symbolic = network.predict(net,rows,vocab,hard=True)
            metrics = {"soft":score(rows,reference),"hard":score(rows,symbolic)}
            for mode in MODES:
                pred = native(binary,checkpoint,rows,mode,model,output,label)
                metrics[mode] = score(rows,pred)
                if mode=="full":
                    base = pred
            fresh = [i for i,row in enumerate(rows) if signature(row,vocab) not in history]
            edits = [data.example("test",i,style,edit=True) for i in range(data.TEST)]
            alternative = native(binary,checkpoint,edits,"full",model,output,label+"-edit")
            for old,new in zip(rows,edits,strict=True):
                check(sum(a!=b for a,b in zip(old.sentences,new.sentences,strict=True))==1,"unmatched event")
            rare = [data.example("test",i,style,rename=True) for i in range(data.TEST)]
            renamed = native(binary,checkpoint,rare,"full",model,output,label+"-rename")
            for old,new in zip(rows,rare,strict=True):
                check(signature(old,vocab)==signature(new,vocab),"renaming affected input structure")
            indices = list(range(data.KINDS.index("left"),len(rows),len(data.KINDS)))
            contrast = [release(i,style,rows[i]) for i in indices]
            answer = native(binary,checkpoint,contrast,"full",model,output,label+"-keep")
            summary[label] = dict(metrics=metrics, fresh=len(fresh),
                 fresh_hits=sum(refs[i]==base[i] for i in fresh),
                 discrepancies=[i for i,(a,b) in enumerate(zip(base,symbolic,strict=True)) if a!=b],
                 edits=pairs(rows,edits,base,alternative),
                 keep=pairs([rows[i] for i in indices],contrast,[base[i] for i in indices],answer),
                 renamed=score(rare,renamed),
                 errors=[dict(index=i,kind=data.KINDS[i%len(data.KINDS)],gold=gold,output=pred)
                         for i,(gold,pred) in enumerate(zip(refs,base,strict=True)) if gold!=pred])
            print(label,metrics["full"],"discrepancies",len(summary[label]["discrepancies"]),flush=True)
    check(load(checkpoint)[1]==digest and sha256(binary.read_bytes()).hexdigest()==binary_digest,
          "changed executable or model")
    return dict(model=digest,binary=binary_digest,summary=summary)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary",type=Path)
    parser.add_argument("checkpoint",type=Path)
    parser.add_argument("destination",type=Path)
    args = parser.parse_args()
    report = evaluate(args.binary.resolve(),args.checkpoint,args.destination)
    with (args.destination/"report.json").open("x") as stream:
        json.dump(report,stream,indent=2,ensure_ascii=False,allow_nan=False)
