"""Zwei Leser beantworten deutsche Fragen mit einem gemeinsamen wörtlichen Ausschnitt."""
import argparse
import json
import os
from pathlib import Path
import sqlite3
import sys

from passage_memory import corpus as c, encode, evidence
from document_memory import corpus as docs, library, policy, read, run, search
from document_memory.ask import DEMO, visible
from . import agreement, blind, brief, pairs, predict


class Source:
    def __init__(self,paths,vectors,binary,weights,config,direct):
        self.direct = direct
        self.vectors = vectors
        if direct:
            c.check(len(paths)==1 and paths[0].is_file(),"Der Direktmodus braucht genau eine Datei.")
            path, = library.sources(paths)
            text = path.read_bytes().decode("utf-8")
            c.check(1 <= len(c.words(text)) <= 65536,"Eine direkte Quelle braucht 1 bis 65 536 Worteinheiten.")
            self.texts = [text]
            self.origins = [[library.Source(path,text,0)]]
        else:
            self.plan = run.frozen(config,binary)
            self.texts,self.origins = library.collect(paths)
            self.bank = search.Bank(self.texts,vectors.get)
            self.bank.encoder = vectors.memory
            self.reader = read.Reader(binary,weights,self.texts,self.lookup)

    def lookup(self,text):
        return self.vectors.get(text) if text in self.texts else self.vectors.memory(text)

    def find(self,q):
        if self.direct:
            return 0,dict(direct=True,certified=True,opened=1,passages=1)
        rank, = self.bank.candidates([q])
        scale = self.plan["scale"]
        rows, = policy.active(self.reader,[q],[rank],self.plan["gate"],scale)
        choice = policy.choose(rank,rows,scale)
        winner = rows[choice["winner"]]
        return winner["address"],dict(direct=False,certified=choice["certified"],opened=len(rows),
                                      passages=len(self.texts),rank=choice["winner"]+1)


class Answer:
    def __init__(self,source,encoder,model,original,weights,learned,plan,gate=None,style=None):
        self.source = source
        self.encoder = encoder
        self.net = predict.Network(model,original,weights/"semantic",learned,source.lookup,
                                   lambda p:pairs.paired(encoder,p))
        modes,_ = blind.settings(plan,self.net)
        self.key = brief.settings(style,plan) if style else modes["selected"]
        self.gate = gate
        if gate:
            c.check(gate["reader"] == self.net.identity["first"],"Falsche Belegprüfung.")

    def ask(self,q,prefer_shared=False):
        size = len(self.encoder.tokenizer.encode(q,add_special_tokens=False).ids)
        c.check(1 <= size <= pairs.QUESTION,
                "Die Frage muss nach der Zerlegung zwischen 1 und 60 Unterworteinheiten lang sein.")
        addr,search_info = self.source.find(q)
        p = c.Input(self.source.texts[addr],q)
        keys = [] if self.key in ("first","second") else [self.key]
        result, = self.net.batch([p],keys)
        all_outputs = result["outputs"]
        choice = all_outputs[self.key]
        extra = {}
        if prefer_shared:
            choice,info = agreement.choose(result,self.key,0)
            extra = dict(agreement=info,joint_candidate=all_outputs[self.key]["answer"])
        where = [v.locate(choice) for v in self.source.origins[addr]]
        support = None
        if self.gate:
            # The frozen abstention rule was calibrated for the first reader.
            # It screens this question and text before offering the joint quote.
            seq = self.net.sequence
            first = result["record"]["first"]
            entry = dict(**all_outputs["first"],strength=first[0][2],
                         margin=first[0][2]-first[1][2] if len(first)>1 else None)
            features = evidence.features(seq(p.context),seq(q),entry)
            support, = evidence.predict(self.net.original,[features],self.gate)
        answers = [all_outputs[k]["answer"] for k in ("first","second")]
        proposal = choice["answer"]
        return dict(question=q,answer=proposal if support is None or support>=0 else None,
                    candidate=proposal,readers=answers,locations=where,search=search_info,
                    evidence=support,changed=proposal!=answers[0],rule=self.key,**extra)


def render(result,details):
    ref = result["locations"][0]
    a,b = ref["line"],ref["end_line"]
    line = f"Zeile {a}" if a==b else f"Zeilen {a}–{b}"
    if result["answer"] is None:
        print("Keinen hinreichenden Beleg erkannt.")
    else:
        print(f'{visible(result["answer"])}  [{visible(ref["path"])}, {line}]')
    search_info = result["search"]
    if not search_info["certified"]:
        print("  Leselimit erreicht. Ein anderer Abschnitt könnte höher bewertet sein.")
    if details:
        if result["answer"] is None:
            print(f'  Zurückgehaltener Vorschlag „{visible(result["candidate"])}“')
        first,second = map(visible,result["readers"])
        print(f'  Erster Leser „{first}“')
        print(f'  Zweiter Leser „{second}“')
        if result.get("agreement",{}).get("changed"):
            print(f'  Beide Leser bevorzugen dieselbe Stelle. Die Abstimmung ergab „{visible(result["joint_candidate"])}“.')
        if not search_info["direct"]:
            print(f'  Zur Quellenwahl {search_info["opened"]} von {search_info["passages"]} Abschnitten gelesen.')
        if result["evidence"] is not None:
            print(f'  Belegsignal des ersten Lesers {result["evidence"]:.3f}')
    sys.stdout.flush()


def questions(lines,stream=False):
    """Keep the text seen by both readers identical to the supplied question."""
    for line in lines:
        question = line.rstrip("\r\n") if stream else line
        if question.strip():
            yield question


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("quellen",nargs="*",type=Path,help="Textdateien (.txt oder .md) und Ordner in UTF-8")
    parser.add_argument("--frage",action="append",help="Wiederholbar, sonst eine Frage pro Zeile.")
    parser.add_argument("--direkt",action="store_true",help="Genau eine Datei ohne Unterteilung vollständig lesen.")
    parser.add_argument("--kurz",action="store_true",help="Knappe Antworten bevorzugen. Es gibt keine feste Wortgrenze.")
    parser.add_argument("--einig",action="store_true",help="Experimentell den gemeinsamen Favoriten beider Leser bewahren.")
    parser.add_argument("--speicher",type=Path,help="Wortvektoren der Quellen lokal wiederverwenden.")
    parser.add_argument("--pruefen",action="store_true",help="Die frühere Belegprüfung des ersten Lesers verwenden.")
    parser.add_argument("--details",action="store_true",help="Vorschläge beider Leser und Suchaufwand anzeigen.")
    parser.add_argument("--json",action="store_true",help="Je Frage ein JSON-Objekt mit Fundstellen ausgeben.")
    for name in ("model","original","weights","learned","policy","decision","representation"):
        parser.add_argument("--"+name,type=Path,required=True,help=argparse.SUPPRESS)
    args = parser.parse_args()
    style = args.decision.with_name("brief.json") if args.kurz else None
    if style and not style.is_file():
        parser.error("Die Kurzregel brief.json fehlt neben der Entscheidung.")
    example = not args.quellen
    paths = args.quellen or [Path(__file__).parent.parent/"document_memory/beispiele"]
    os.umask(0o077)
    try:
        encoder = encode.Encoder(args.representation)
        vectors = library.Vectors(encoder,args.speicher)
        try:
            source = Source(paths,vectors,args.original,args.weights,args.policy,args.direkt)
            gate = docs.read(args.weights/"gate.json") if args.pruefen else None
            answer = Answer(source,encoder,args.model,args.original,args.weights,args.learned,args.decision,gate,style)
            if not args.frage and not example and sys.stdin.isatty():
                print("Eine Frage pro Zeile. Mit Strg+D beenden.",file=sys.stderr)
            answered = False
            lines = args.frage or (DEMO if example else sys.stdin)
            for q in questions(lines,stream=lines is sys.stdin):
                result = answer.ask(q,prefer_shared=args.einig)
                if args.json:
                    print(json.dumps(result,ensure_ascii=False,allow_nan=False),flush=True)
                else:
                    if example or args.frage and len(args.frage)>1:
                        print(visible(q))
                    if example:
                        for item in result["locations"]:
                            item["path"] = Path(item["path"]).name
                    render(result,args.details)
                answered = True
            if not answered:
                parser.error("Keine Frage übergeben.")
        finally:
            vectors.close()
    except (OSError,ValueError,sqlite3.Error) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
