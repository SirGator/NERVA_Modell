"""Few-example word learning. Only new input rows receive gradients."""
from collections import Counter
import json
import torch
from torch import nn
from . import network,data


def candidates(training, vocabulary):
    counts = Counter()
    for example in training:
        counts.update({w for s in (*example.sentences,example.question) for w in data.words(s)})
    return sorted(w for w,n in counts.items() if w not in vocabulary and n>=2)


def extended_tensor(rows, vocabulary, extension, training=False):
    (xs,addr,symbols,labels),tables = network.tensorize(rows,vocabulary,training)
    first = len(vocabulary)
    ordered = sorted(extension) if isinstance(extension,dict) else extension
    extra = {w:first+i for i,w in enumerate(ordered)}
    address_vectors = torch.tensor([[extra.get(w,network.RARE) for w in names[first:]] for names in tables])
    ids = address_vectors.gather(1,addr.flatten(1)).reshape_as(xs)
    x = torch.where(xs==network.RARE,ids,xs)
    return (x,addr,symbols,labels),tables


class Extra(nn.Module):
    def __init__(self, base, n):
        super().__init__()
        self.register_buffer("fixed",base.detach())
        self.rows = nn.Parameter(base[network.RARE].detach().repeat(n,1))

    def forward(self, index):
        return nn.functional.embedding(index,torch.cat((self.fixed,self.rows)))


def restore(payload, extension=()):
    vocab = payload["vocabulary"]
    net = network.Network(len(vocab),reference="topic.weight" in payload["weights"])
    net.load_state_dict({k:torch.tensor(w) for k,w in payload["weights"].items()})
    net.requires_grad_(False)
    net.embedding = Extra(net.embedding.weight,len(extension))
    if isinstance(extension,dict) and extension:
        with torch.no_grad():
            net.embedding.rows.copy_(torch.tensor([extension[w] for w in sorted(extension)]))
    return net


def fit(payload, rows, steps=180, only=None):
    torch.manual_seed(8306)
    vocabulary = payload["vocabulary"]
    frozen = payload.get("extension",{})
    lex = candidates(rows,set(vocabulary)|set(frozen))
    if only is not None:
        missing = set(only)-set(lex)
        if missing:
            raise ValueError("expected previously unseen words in at least two lessons: "+str(sorted(missing)))
        lex = sorted(set(only))
    if not lex:
        raise ValueError("no repeated unfamiliar words")
    model = restore(payload,lex)
    if frozen:
        # Older rows are constants, outside the optimizer and its moments.
        old = torch.tensor([frozen[w] for w in sorted(frozen)])
        model.embedding = Extra(torch.cat((model.embedding.fixed,old)),len(lex))
    inputs,_ = extended_tensor(rows,vocabulary,sorted(frozen)+lex,training=True)
    opt = torch.optim.Adam([model.embedding.rows],lr=.12)
    loss = []
    for _ in range(steps):
        sample = torch.randperm(len(rows))[:48]
        batch = tuple(t[sample] for t in inputs)
        opt.zero_grad(set_to_none=True)
        objective = model.loss(batch)
        objective.backward()
        opt.step()
        loss.append(objective.item())
    vectors = dict(zip(lex,model.embedding.rows.detach().tolist(),strict=True))
    return dict(payload,extension={**frozen,**vectors}),loss


def save(path, learned):
    with path.open("x") as f:
        json.dump(learned,f,allow_nan=False,ensure_ascii=False,separators=(",",":"))


def predict(payload,rows):
    vocab = payload["vocabulary"]
    patch = payload.get("extension",{})
    model = restore(payload,patch)
    predictions = []
    for start in range(0,len(rows),96):
        inputs,tables = extended_tensor(rows[start:start+96],vocab,patch)
        out,_ = model.generate(inputs,hard=True)
        predictions.extend(network.decode(x,t) for x,t in zip(out,tables,strict=True))
    return predictions
