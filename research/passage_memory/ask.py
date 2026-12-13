"""Lokale Sachfragen zu einem eigenen UTF-8-Text, jeweils eine Frage pro Zeile."""
import argparse
import json
from pathlib import Path
import sys

import torch

from . import corpus as c, encode, evidence, features as ft, native, train


class Document:
    def __init__(self,binary,weights,text,representation=None,gate=None,threshold=None):
        self.binary = binary
        self.net,self.lex = train.restore(weights)
        self.gate = gate
        self.threshold = threshold
        if gate:
            c.verify(weights/"reader.pt",gate["reader"])
            c.check(self.net.semantic,"die Belegprüfung gehört zum Leser mit Sprachencoder")
        c.check(1<=len(c.words(text))<=65536,"erwartet werden 1 bis 65 536 Worteinheiten")
        self.encoder = encode.Encoder(representation) if self.net.semantic else None
        self.ctx = ft.Sequence(text,self.lex,self.encoder)

    @torch.inference_mode()
    def ask(self,question):
        c.check(1<=len(c.words(question))<=256,"erwartet werden 1 bis 256 Worteinheiten pro Frage")
        q = ft.Sequence(question,self.lex,self.encoder)
        cues = ft.alignment(self.ctx,q)
        current,_ = self.net(*ft.batch([(self.ctx,q,cues)],self.net.semantic))
        selection, = native.select(self.binary,[current[0].numpy()])
        result = native.text_choice(self.ctx,selection)
        gate_score = None
        if self.gate:
            features = evidence.features(self.ctx,q,result)
            gate_score, = evidence.predict(self.binary,[features],self.gate)
        uncertain = (self.threshold is not None and result["margin"] is not None and
                     result["margin"]<self.threshold)
        answer = result.pop("answer")
        return dict(question=question,answer=answer if gate_score is None or gate_score>=0 else None,
                    candidate=answer,line=self.ctx.text.count("\n",0,result["start"])+1,
                    end_line=self.ctx.text.count("\n",0,result["end"]-1)+1,
                    evidence=gate_score,small_margin=uncertain,**result)


def render(result,verbose=False):
    a,b = result["line"],result["end_line"]
    place = f"Zeile {a}" if a==b else f"Zeilen {a}–{b}"
    if result["answer"] is None:
        print("Kein hinreichend sicherer Beleg erkannt.")
    else:
        print(f'{result["answer"]}  [{place}]')
        if result["small_margin"]:
            print("  Unsicher. Eine weitere Textstelle erhielt einen ähnlichen Wert.")
    if verbose:
        if result["answer"] is None:
            print(f'  Zurückgehaltener Vorschlag „{result["candidate"]}“  [{place}]')
        if result["alternative"] is not None:
            print(f'  Alternative „{result["alternative"]}“  Abstand {result["margin"]:.3f}')
        if result["evidence"] is not None:
            print(f'  Belegsignal {result["evidence"]:.3f}')
    sys.stdout.flush()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("datei",type=Path)
    parser.add_argument("--binary",required=True,type=Path)
    parser.add_argument("--weights",required=True,type=Path)
    parser.add_argument("--representation",type=Path)
    parser.add_argument("--gate",type=Path)
    parser.add_argument("--threshold",type=float)
    parser.add_argument("--frage",action="append")
    parser.add_argument("--details",action="store_true")
    parser.add_argument("--json",action="store_true")
    parser.add_argument("--echo",action="store_true")
    args = parser.parse_args()
    torch.set_num_threads(3)
    try:
        # Keep CRLF verbatim so character offsets can index the original text.
        text = args.datei.read_bytes().decode("utf-8")
        gate = json.loads(args.gate.read_text()) if args.gate else None
        doc = Document(args.binary,args.weights,text,args.representation,gate,args.threshold)
        count = 0
        if not args.frage and sys.stdin.isatty():
            print("Eine Frage pro Zeile. Mit Strg+D beenden.",file=sys.stderr)
        for raw in args.frage or sys.stdin:
            if not raw.strip():
                continue
            result = doc.ask(raw.strip())
            if args.json:
                print(json.dumps(result,ensure_ascii=False,allow_nan=False),flush=True)
            else:
                if args.echo:
                    print(raw.strip())
                render(result,args.details)
            count += 1
        if not count:
            parser.error("Keine Frage übergeben.")
    except (OSError,ValueError) as error:
        parser.error(str(error))


if __name__=="__main__":
    main()
