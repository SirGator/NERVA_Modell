"""Paired seed variation of supervision at the beginning of a story."""
import argparse
import json
from pathlib import Path
from . import discourse, prefix, prefix_test, evaluate as ev, references_test, second, transfer


def fit(out,seed,side):
    from . import train
    corpus = prefix.corpus() if side=="after" else discourse.corpus()
    train.fit(out,corpus=corpus,reference=True,seed=seed)


def score(binary,checkpoint):
    from . import network
    import torch
    torch.set_num_threads(3)
    model,digest = ev.load(checkpoint)
    vocab = model["vocabulary"]
    net = network.Network(len(vocab),reference=True)
    net.load_state_dict({k:torch.tensor(w) for k,w in model["weights"].items()})
    net.eval()
    detail = {}
    groups = list(prefix_test.groups())
    groups.append(("narrative",[discourse.narrative("test",i) for i in range(384)]))
    for label in ("mixed","everyday"):
        groups.append((label,[r for _,kind,r in second.cases() if kind==label]))
    for label,rows in groups:
        predictions = ev.native(binary,checkpoint,rows,"full",model)
        discrete = network.predict(net,rows,vocab,hard=True)
        if label in ("mixed","everyday"):
            results = [transfer.judge(row,answer,second.CITIES)
                       for row,answer in zip(rows,predictions,strict=True)]
            stat = dict(total=len(rows),correct=sum(r["exact"] for r in results),
                        locations=sum(r["locations"] for r in results))
        else:
            stat = references_test.metrics(label,rows,predictions)
        stat["disagreements"] = sum(x!=y for x,y in zip(predictions,discrete,strict=True))
        detail[label] = stat
    ev.check(ev.load(checkpoint)[1]==digest,"changed reader")
    return dict(seed=model["seed"],epoch=model["epoch"],digest=digest,detail=detail,
                pairs=sum(stat.get("both",0) for stat in detail.values()))


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out",type=Path)
    parser.add_argument("seed",type=int,choices=(3491,3492,3493))
    parser.add_argument("side",choices=("before","after"))
    parser.add_argument("--score",type=Path)
    args = parser.parse_args()
    if args.score:
        result = score(args.score.resolve(),args.out/"model.json")
        ev.check(result["seed"]==args.seed,"wrong seed")
        with (args.out/"scores.json").open("x") as f:
            json.dump(dict(side=args.side,**result),f,indent=2)
        print(args.seed,args.side,result["epoch"],result["pairs"],flush=True)
    else:
        fit(args.out,args.seed,args.side)
