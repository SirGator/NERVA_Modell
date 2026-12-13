"""Evaluate the original 48 questions on identical NERVA-retrieved texts."""
import argparse
from pathlib import Path

from passage_memory import corpus as c, measure, reference
from . import corpus, policy, score


def requests(base, data, blind):
    original = reference.sample(c.read(base, "test"))
    order = corpus.question_order(corpus.load(base, None, "test"))
    positions = {r.key:i for i,r in enumerate(order)}
    bank = corpus.read(data/"mixed-bank.json")
    questions = corpus.read(data/"test-questions.json")
    live = corpus.read(blind/"test/live.json")
    decisions = corpus.read(blind/"test/decisions.json")
    c.check(len(original) == 48 and questions == [v.question for v in order], "different sample")
    selected = []
    for row in original:
        j = positions["g"+str(row.identity)]
        pick = live[j][decisions[j]["winner"]]
        addr, q = pick["address"], row.prompt.question
        c.check(q == questions[j], "different question")
        policy.check_rows(bank, [(q,addr)], [pick])
        task = c.Example(row.identity, c.Input(bank[addr],q), ())
        selected.append((row, task, pick))
    return selected


def generate(cases, previous, models, dest):
    local = reference.local
    prior = corpus.read(previous/"settings.json")
    verified = reference.manifest(models)
    with local.local(models,dest) as (port, meta):
        info = dict(model=meta, options=reference.OPTIONS, server=local.request(port,"/api/version"))
        c.check(info == prior and meta["digest"] in verified, "different local model or options")
        settings = dest/"settings.json"
        if settings.exists():
            c.check(corpus.read(settings) == info, "different run settings")
        else:
            corpus.write(settings, info)
        for i, (row, task, _) in enumerate(cases, 1):
            path = dest/f"{row.identity}.json"
            prompt = reference.prompt(task)
            reused = task.prompt == row.prompt
            if path.exists():
                item = corpus.read(path)
            elif reused:
                item = corpus.read(previous/path.name)
            else:
                reply = local.request(port, "/api/generate", dict(model=local.MODEL,prompt=prompt,
                                      stream=False,options=reference.OPTIONS,keep_alive="2m"))
                item = dict(prompt=c.digest(prompt),model=meta["digest"],
                            reply={k:v for k,v in reply.items() if k != "context"})
            reply = item["reply"]
            c.check(item["model"] == meta["digest"] and item["prompt"] == c.digest(prompt)
                    and reply["done"] and reply["model"] == local.MODEL
                    and reply["prompt_eval_count"] < reference.OPTIONS["num_ctx"]-reference.OPTIONS["num_predict"],
                    "incorrect request, response or context overflow")
            if not path.exists():
                corpus.write(path,item)
            print(i, "same" if reused else "changed", reply["done_reason"], flush=True)


def evaluate(cases, base, previous, dest):
    gold = {r.identity:r.targets for r in reference.sample(c.read(base,"test",labels=True))}
    labels, metrics = [], {k:[] for k in ("active","local","given_local")}
    quoted = dict(local=0, given_local=0)
    incomplete, different = 0, 0
    for row, task, pick in cases:
        target = gold[row.identity]
        labels.append(c.article(row.prompt.context))
        different += task.prompt != row.prompt
        metrics["active"].append(measure.credit(pick["answer"],target))
        for name, folder, example in (("local",dest,task),("given_local",previous,row)):
            item = corpus.read(folder/f"{row.identity}.json")
            c.check(item["prompt"] == c.digest(reference.prompt(example)), "changed prompt")
            reply = item["reply"]
            done = reply["done_reason"] == "stop"
            text = reply["response"] if done else ""
            metrics[name].append(measure.credit(text,target))
            quoted[name] += int(bool(text) and text in example.prompt.context)
            if name == "local":
                incomplete += not done
    c.check(len(set(labels)) == 48, "not one question per article")
    return dict(n=len(labels), different=different, quoted=quoted, incomplete=incomplete,
                scores={k:measure.mean(vals) for k,vals in metrics.items()},
                active_minus_local=score.comparison(labels,metrics["active"],metrics["local"]))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("base","data","blind","previous","dest","report"):
        p.add_argument(key,type=Path)
    p.add_argument("--models",type=Path,default=Path.home()/".ollama/models")
    args = p.parse_args()
    pairs = requests(args.base,args.data,args.blind)
    generate(pairs,args.previous,args.models.resolve(),args.dest.resolve())
    result = evaluate(pairs,args.base,args.previous,args.dest)
    corpus.write(args.report,result)
    print(result)
