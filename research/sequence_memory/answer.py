"""Read German statements and questions from stdin using the native NERVA reader."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
import unicodedata

from . import data, evaluate


def requests(lines):
    history = []
    for line in lines:
        text = unicodedata.normalize("NFC",line.strip())
        if text=="---":
            history.clear()
            continue
        if not text:
            continue
        for sentence in re.split(r"(?<=[.!?])\s+",text):
            tokens = data.words(sentence)
            if not tokens or tokens[-1] not in (".","!","?"):
                raise ValueError("Bitte jede Aussage und Frage mit Satzzeichen abschließen.")
            if len(tokens)>128:
                raise ValueError("Zu viele Wörter in einem Satz.")
            if tokens[-1]=="?":
                yield data.Example(tuple(history),sentence,"")
            else:
                history.append(sentence)
                if len(history)>128:
                    raise ValueError("Mehr als 128 Aussagen. Mit --- beginnt eine neue Geschichte.")


def render(tokens):
    return re.sub(r" +([.,?!])",r"\1"," ".join(tokens))


def chat(binary,checkpoint,source,echo=False,trace=False):
    model,_ = evaluate.load(checkpoint)
    use = 0
    count = 0
    with subprocess.Popen([binary,"sequence",checkpoint],stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE,text=True,encoding="utf-8") as reader:
        previous = ()
        for row in requests(source):
            payload = row.request()
            reader.stdin.write(json.dumps(payload,ensure_ascii=False)+"\n")
            reader.stdin.flush()
            received = reader.stdout.readline()
            if not received:
                raise ValueError("Die NERVA-Schaltung konnte die Eingabe nicht auswerten.")
            state = json.loads(received)
            result = evaluate.audit(payload,state,model)
            if echo:
                common = len(previous) if row.sentences[:len(previous)]==previous else 0
                for statement in row.sentences[common:]:
                    print(statement)
                previous = row.sentences
                print(row.question)
            if trace:
                print(json.dumps(state,ensure_ascii=False),file=sys.stderr)
            if result is None:
                print("[Keine abgeschlossene Antwort]",flush=True)
                use = 1
            else:
                print(render(result),flush=True)
            count += 1
        reader.stdin.close()
        if reader.wait():
            raise ValueError("Fehler bei der Ausführung des Lesers.")
    if not count:
        raise ValueError("Eine Frage mit Fragezeichen fehlt.")
    return use


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary",type=Path)
    parser.add_argument("checkpoint",type=Path)
    parser.add_argument("--echo",action="store_true")
    parser.add_argument("--trace",action="store_true")
    args = parser.parse_args()
    try:
        return chat(args.binary.resolve(),args.checkpoint,sys.stdin,args.echo,args.trace)
    except (OSError,ValueError) as error:
        parser.error(str(error))


if __name__=="__main__":
    sys.exit(main())
