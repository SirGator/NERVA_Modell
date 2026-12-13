"""Recurrent reader with a differentiable word-addressed memory and a copy decoder."""
from collections import Counter
import math
import torch
from torch import nn
from .data import words

PAD, RARE, BOS, EOS = range(4)
EMBED, HALF, HIDDEN = 16, 24, 48
STEPS = 24


def lexicon(training):
    counts = Counter(w for row in training for line in (*row.sentences,row.question,row.answer)
                     for w in words(line))
    return ["<pad>","<rare>","<bos>","<eos>"]+sorted(w for w,n in counts.items() if n>=50)


def encode(row, vocab, training=False):
    """Both the local word addresses and the sizes of inputs are fixed before reading a target."""
    addresses = {}
    def sentence(line):
        return [(vocab.get(w,RARE),addresses.setdefault(w,len(addresses))) for w in words(line)]
    facts = [sentence(line) for line in row.sentences]
    query = sentence(row.question)
    labels = []
    if training:
        for w in words(row.answer):
            labels.append(vocab[w] if w in vocab else len(vocab)+addresses[w])
        labels.append(EOS)
    return facts,query,list(addresses),labels


def tensorize(examples, vocab, training=False):
    ids = {w:i for i,w in enumerate(vocab)}
    encoded = [encode(row,ids,training) for row in examples]
    events = max(len(f) for f,_,_,_ in encoded)
    length = max(len(s) for f,q,_,_ in encoded for s in [*f,q])
    count = max(len(a) for _,_,a,_ in encoded)
    width = max(len(g) for _,_,_,g in encoded)
    xs, addr, symbols, labels, tables = [], [], [], [], []
    for facts,question,names,gold in encoded:
        if not facts or not question or any(not s for s in facts):
            raise ValueError("empty input")
        lines = facts+[[]]*(events-len(facts))+[question]
        xs.append([[w for w,_ in s]+[PAD]*(length-len(s)) for s in lines])
        addr.append([[i for _,i in s]+[0]*(length-len(s)) for s in lines])
        symbols.append([ids.get(w,len(ids)+i) for i,w in enumerate(names)]+[0]*(count-len(names)))
        labels.append(gold+[PAD]*(width-len(gold)))
        tables.append(vocab+names+["<unused>"]*(count-len(names)))
    return tuple(torch.tensor(x,dtype=torch.long) for x in (xs,addr,symbols,labels)),tables


def attention(scores, mask):
    return scores.masked_fill(~mask,-1e4).softmax(-1)*mask


def project(positions, addresses, size):
    return positions.new_zeros(*positions.shape[:-1],size).scatter_add(-1,addresses,positions)


class Network(nn.Module):
    def __init__(self, size, reference=False):
        super().__init__()
        self.size = size
        self.embedding = nn.Embedding(size,EMBED,padding_idx=PAD)
        self.encoder = nn.RNN(EMBED,HALF,bias=False,batch_first=True,bidirectional=True)
        self.roles = nn.Linear(HIDDEN,2,bias=False)
        self.gates = nn.Linear(HIDDEN,2)
        self.initial = nn.Linear(HIDDEN,HIDDEN)
        self.decoder = nn.GRU(EMBED+HIDDEN,HIDDEN,batch_first=True)
        self.attend = nn.Linear(HIDDEN,HIDDEN,bias=False)
        self.emit = nn.Linear(HIDDEN,size+3)
        self.null = nn.Parameter(torch.zeros(size-3))
        # A learned probe supplies evidence of a binding before the first output.
        self.probe = nn.Linear(HIDDEN,1,bias=False)
        self.evidence = nn.Parameter(.1*torch.randn(HIDDEN))
        if reference:
            self.topic = nn.Linear(HIDDEN,1,bias=False)
            self.refer = nn.Linear(HIDDEN,3)
        # Prefer direct writes before the initially empty store is informative.
        with torch.no_grad():
            self.gates.bias.copy_(torch.tensor([2.,-2.]))
            if reference:
                self.refer.bias.copy_(torch.tensor([-2.,-2.,1.]))

    def read(self, xs, addr, symbols, mode="full", hard=False):
        batch,lines,length = xs.shape
        mask = xs!=PAD
        hidden,_ = self.encoder(self.embedding(xs.flatten(0,1)))
        hidden = hidden.view(batch,lines,length,HIDDEN)
        summary = (hidden*mask.unsqueeze(-1)).sum(-2)/mask.sum(-1,keepdim=True).clamp(min=1)
        extent = symbols.shape[1]
        alpha = attention(self.roles(hidden[:,:-1]).transpose(2,3),mask[:,:-1,None,:])
        if hard:
            alpha = torch.zeros_like(alpha).scatter_(-1,alpha.argmax(-1,keepdim=True),1.)*mask[:,:-1,None,:]
        k,v = project(alpha,addr[:,:-1,None,:].expand_as(alpha),extent).unbind(2)
        g = self.gates(summary[:,:-1]).sigmoid()
        if hard:
            g = (g>=.5).float()
        memory = hidden.new_zeros(batch,extent,extent)
        link = hasattr(self,"topic") and mode!="local"
        if link:
            scores = self.topic(hidden[:,:-1]).squeeze(-1)
            mention = attention(scores,mask[:,:-1])
            flags = self.refer(summary[:,:-1]).sigmoid()
            if hard:
                mention = torch.zeros_like(mention).scatter_(-1,mention.argmax(-1,keepdim=True),1.)
                flags = (flags>=.5).float()
            picks = project(mention,addr[:,:-1],extent)
            flags = flags*mask[:,:-1].any(-1,keepdim=True)
            previous = memory.new_zeros(batch,extent)
        if mode!="empty":
            for t in range(lines-1):
                key,value = k[:,t],v[:,t]
                if link:
                    old = previous.sum(-1,keepdim=True)
                    use_key,use_value,save = flags[:,t].split(1,dim=-1)
                    key = key + use_key*(previous-old*key)
                    value = value + use_value*(previous-old*value)
                    previous = previous + save*(picks[:,t]-previous)
                if mode=="swap":
                    key,value = value,key
                rate,follow = g[:,t].unbind(1)
                # Absence of an outgoing edge keeps that fraction of the original value.
                moved = (value[:,None,:]@memory).squeeze(1)-value*memory.sum(-1)
                content = value+follow[:,None]*moved if mode!="direct" else value
                memory = memory+(rate[:,None]*key).unsqueeze(-1)*(content[:,None,:]-memory)
        focus = attention(self.probe(hidden[:,-1]).squeeze(-1),mask[:,-1])
        if hard:
            focus = torch.zeros_like(focus).scatter_(-1,focus.argmax(-1,keepdim=True),1.)
        cue = project(focus,addr[:,-1],extent)
        strength = (cue*memory.sum(-1)).sum(-1,keepdim=True)
        context = summary[:,-1] if mode=="blind" else summary[:,-1]+strength*self.evidence
        return (context,hidden[:,-1],mask[:,-1],addr[:,-1],symbols,memory,
                torch.tanh(self.initial(context)).unsqueeze(0))

    def emit_words(self, state, previous, mode="full", hard=False):
        context,hidden,mask,addr,symbols,memory,h = state
        emb = self.embedding(torch.where(previous>=self.size,RARE,previous))
        x = torch.cat((emb,context[:,None,:].expand(-1,emb.shape[1],-1)),dim=-1)
        outputs,h = self.decoder(x,h)
        weights = attention(self.attend(outputs)@hidden.transpose(1,2)/math.sqrt(HIDDEN),mask[:,None,:])
        if hard:
            weights = torch.zeros_like(weights).scatter_(-1,weights.argmax(-1,keepdim=True),1.)
        q = project(weights,addr[:,None,:].expand_as(weights),symbols.shape[1])
        direct = q@memory
        next_read = direct+direct@memory-direct*memory.sum(-1)[:,None,:] if mode!="one" else direct
        logits = self.emit(outputs)
        # Exclude padding, unidentified word and the beginning marker from literal output.
        probs = logits[:,:,3:].softmax(-1)
        vocab = probs[:,:,:-3]
        copy,first,second = probs[:,:,-3:].split(1,dim=-1)
        retrieved = first*direct+second*next_read
        pointer = copy*q+retrieved
        missing = (first+second-retrieved.sum(-1,keepdim=True)).clamp_min(0.)
        vocab = vocab + missing*self.null.softmax(0)
        final = torch.nn.functional.pad(vocab,(3,symbols.shape[1]))
        final = final.scatter_add(-1,symbols[:,None,:].expand_as(pointer),pointer)
        return final, (*state[:-1],h)

    def loss(self, tensors):
        xs,addr,symbols,gold = tensors
        state = self.read(xs,addr,symbols)
        previous = torch.nn.functional.pad(gold[:,:-1],(1,0),value=BOS)
        p,_ = self.emit_words(state,previous)
        target = p.gather(-1,gold.unsqueeze(-1)).squeeze(-1)
        return -target[gold!=PAD].clamp_min(1e-20).log().mean()

    @torch.inference_mode()
    def generate(self, tensors, mode="full", hard=False, trace=False):
        xs,addr,symbols,_ = tensors
        state = self.read(xs,addr,symbols,mode,hard)
        last = xs.new_full((xs.shape[0],1),BOS)
        done = torch.zeros_like(last,dtype=torch.bool)
        selected,records = [],[]
        for _ in range(STEPS):
            pred,state = self.emit_words(state,last,mode,hard)
            if trace:
                records.append(pred[:,0])
            last = pred.argmax(-1)
            selected.append(last)
            done |= last==EOS
            if done.all():
                break
        return torch.cat(selected,1).tolist(), records


def decode(sequence, table):
    return [table[i] for i in sequence[:sequence.index(EOS)]] if EOS in sequence else None


def predict(model, rows, vocabulary, mode="full", hard=False):
    result = []
    for offset in range(0,len(rows),128):
        inputs,tables = tensorize(rows[offset:offset+128],vocabulary)
        output,_ = model.generate(inputs,mode,hard)
        result.extend(decode(ids,t) for ids,t in zip(output,tables,strict=True))
    return result
