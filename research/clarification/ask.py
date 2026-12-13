"""Eine deutsche Absicht erkennen, bei Bedarf nachfragen und Bestätigungen lokal lernen."""

import argparse
import json
import os
from pathlib import Path
import subprocess

from allocation.ask import TITLES, LIMIT, locked, store
from allocation.corpus import Utterance
from capability_lab.experiment import check, read, signature
from corroboration.evaluate import read as load
from .context import ask, channels, cue, project, resolve, route
from .crossfit import probe
from .policy import scores, choose


class Reader:
    def __init__(self, binary, root):
        self.binary = binary
        self.model = read(root / "best.json.gz")
        self.gate = read(root / "gate.json.gz")
        self.guard = load(root / "development.json")
        self.names = self.model["names"]
        check(
            len(self.names) == 60
            and set(self.names) == set(TITLES)
            and self.model["mode"] == "D"
            and self.gate["chosen"] == "margin"
            and self.guard["chosen"] == "cosine"
            and self.gate["base"]
            == signature([self.model["training"], self.names, self.model["state"]]),
            "Unerwartetes Modell.",
        )
        self.binding = signature(["clarification/1", self.gate, self.guard])

    def infer(self, text, hint=None, teacher=None, directory=None):
        def name(i):
            return None if i is None else self.names[i]

        learn = teacher is not None
        check(
            not learn or teacher in self.names,
            "Unbekannte Absicht. --liste zeigt die gültigen Kürzel.",
        )
        a = channels(text)
        q = Utterance("local", text)
        (x,) = probe(self.binary, self.model, [q])
        (row,) = scores(self.binary, self.gate, [q], [x], set(self.model["vocabulary"]))
        initial = cue(a, [], row["choice"])
        with locked(directory, self.binding, learn) as prior:
            image, frame = route(self.binary, prior, [], [initial])
            (first,) = frame["probes"]
            pool = project(image, a)
            requested = ask(row, self.gate, pool, first["exact"])
            source = "first"
            alternative = None
            stimulus = initial
            if hint is not None:
                b = channels(hint, True)
                (z,) = probe(self.binary, self.model, [Utterance("later", hint)])
                decision, source = resolve(x, z, pool, self.gate, self.guard)
                alternative = name(choose(z))
                stimulus = cue(a, b, decision)
            if learn or hint is not None:
                lessons = [[stimulus, self.names.index(teacher)]] if learn else []
                image, frame = route(self.binary, image, lessons, [stimulus])
            (reply,) = frame["probes"]
            if reply["exact"] is not None:
                source = "memory"
            if learn:
                check(name(reply["choice"]) == teacher, "Bestätigung nicht abrufbar.")
                pool = project(image, a)
                store(directory, self.binding, image)
        pending = (
            (requested and hint is None and not learn)
            or reply["choice"] is None
            or source == "rejected"
        )
        options = [name(i) for i in pool] if len(pool) >= 2 else []
        question = None
        if pending:
            question = "Kannst du dein Anliegen noch einmal anders formulieren?"
            if options:
                question = "Welche Bedeutung meinst du? Bitte beschreibe sie in eigenen Worten."
            elif source == "rejected":
                question = "Kannst du dein Anliegen in einem vollständigen Satz beschreiben?"
        chosen = None if pending else name(reply["choice"])
        return dict(
            code=chosen,
            title=TITLES.get(chosen),
            first=name(first["choice"]),
            hint_alone=alternative,
            source=source,
            requested=requested,
            question=question,
            options=options,
            learned=learn,
            used=frame["used"],
            evicted=frame["costs"]["evicted"],
            executed=False,
        )


def show_question(result):
    print(result["question"])
    for code in result["options"]:
        print("  ·", TITLES[code])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("frage", nargs="*", help="Kurze deutsche Anfrage")
    parser.add_argument(
        "--hinweis", metavar="TEXT", help="Eine zweite Formulierung desselben Anliegens"
    )
    parser.add_argument(
        "--dialog", action="store_true", help="Eine Rückfrage direkt hier beantworten"
    )
    parser.add_argument(
        "--speicher",
        type=Path,
        metavar="ORDNER",
        help="Privater Ordner für 256 bestätigte Anfragen oder Paare",
    )
    parser.add_argument(
        "--lernen", metavar="KÜRZEL", help="Diese Absicht ausdrücklich bestätigen oder korrigieren"
    )
    parser.add_argument("--liste", action="store_true", help="Alle Kürzel anzeigen")
    parser.add_argument("--json", action="store_true")
    opt = parser.parse_args()
    if opt.liste:
        if (
            opt.frage
            or opt.dialog
            or any(x is not None for x in (opt.hinweis, opt.lernen, opt.speicher))
        ):
            parser.error("--liste bitte separat verwenden.")
        if opt.json:
            print(json.dumps(TITLES, ensure_ascii=False, sort_keys=True))
        else:
            for k, v in sorted(TITLES.items()):
                print(f"{k:26s} {v}")
        return
    if opt.dialog and (opt.json or opt.hinweis is not None or opt.lernen is not None):
        parser.error("--dialog lässt sich mit --speicher und einer Frage verwenden.")
    if opt.lernen is not None and opt.speicher is None:
        parser.error("Bitte zum Lernen einen eigenen Ordner mit --speicher angeben.")
    if not opt.frage and (
        opt.hinweis is not None or opt.lernen is not None or opt.speicher or opt.dialog
    ):
        parser.error("Die erste Anfrage fehlt.")
    text = " ".join(opt.frage) if opt.frage else "Morgen bitte"
    if not opt.frage and not opt.json:
        print("Beispiel ·", text)
    try:
        reader = Reader(Path(os.environ["NERVA_LAB"]), Path(os.environ["NERVA_DIALOG"]))
        result = reader.infer(text, opt.hinweis, opt.lernen, opt.speicher)
        if opt.dialog and result["question"]:
            show_question(result)
            try:
                hint = input("Dein Hinweis > ")
            except EOFError:
                hint = ""
            if not hint.strip():
                print("Die Absicht bleibt offen.")
                return
            result = reader.infer(text, hint, None, opt.speicher)
    except (
        OSError,
        ValueError,
        TypeError,
        KeyError,
        IndexError,
        subprocess.CalledProcessError,
    ) as err:
        parser.error(str(err))
    if opt.json:
        print(json.dumps(result, ensure_ascii=False, sort_keys=True))
        return
    if result["source"] == "rejected":
        print("Ich kann die beiden Aussagen nicht sicher verbinden. Die Zuordnung bleibt offen.")
        if result["hint_alone"]:
            print("Mögliche Bedeutung des Hinweises allein ·", TITLES[result["hint_alone"]])
    if result["question"]:
        show_question(result)
        if not opt.dialog and opt.hinweis is None:
            print('Den Aufruf mit --hinweis "weitere Formulierung" wiederholen.')
    else:
        print(f"{result['title']} ({result['code']})")
    if result["learned"]:
        print("Bestätigung gespeichert.")
    elif result["source"] == "memory":
        print("Aus dem persönlichen Speicher.")
    if opt.speicher:
        print(f"{result['used']} von {LIMIT} Plätzen belegt.")
    if result["evicted"]:
        print("Ein älterer Eintrag wurde verdrängt.")
    print("Nur die Absicht wurde ausgewertet. Keine Handlung ausgeführt.")


if __name__ == "__main__":
    main()
