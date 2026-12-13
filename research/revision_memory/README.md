# Kann NERVA eine erste Antwort verbessern?

[Ergebnisse](RESULTS.md) · [Nachbau](REPRODUCE.md) · [Versuchsplan](PLAN.md) ·
[Erster Satzleser](../event_memory/README.md)

Zwei Leser lösen unterschiedliche Teile der Aufgabe. Der erste sucht im
englischen Text bis zu acht zusammenhängende Textstellen. Der zweite sieht
die Frage und die gefundenen Stellen und darf die Auswahl ändern.
Die [Messung](RESULTS.md) trennt fehlende Vorschläge, richtige und falsche
Änderungen sowie die Entscheidung, überhaupt eine Antwort anzuzeigen.

Der zusätzliche Leser verbessert die Trefferzahl in drei Aufgaben. Bei
Absätzen ohne Beleg antwortet das Standardverfahren noch in fast der Hälfte
der Fälle. Die Anwendung eignet sich zum Untersuchen einzelner Entscheidungen.
Sie liefert weder freie Erklärungen noch eine zuverlässige Faktenprüfung.

## Anwendung nach dem Nachbau

Die Befehle setzen die Variablen aus [REPRODUCE.md](REPRODUCE.md) voraus.
Alle Eingaben werden lokal verarbeitet.

```bash
"$PYTHON" -B -m revision_memory.ask --erklaeren \
    --absatz 'Mira Chen founded the Northstar Museum in 1986. The museum is located in Bristol. In 2009, Taro Kim donated a silver key to the museum.' \
    --frage 'Who founded the Northstar Museum?' \
    --frage 'When was the Northstar Museum founded?' \
    --frage 'Where is the museum located?' \
    --frage 'What did Taro Kim donate?' \
    --frage 'Who designed the museum?' \
    --frage 'When was the museum closed?'
```

Die ersten drei Antworten lauten „Mira Chen“, „1986“ und „Bristol“.
Bei der Spende endet das Zitat schon nach „a silver“. Das Modell erfindet
einen Zusammenhang zwischen Gründung und Entwurf sowie zwischen Gründung
und Schließung. Es antwortet „Mira Chen“ und „1986“, obwohl der Absatz
weder Entwurf noch Schließung erwähnt. Auch die vorsichtige Variante macht
beide Fehler. Sie hält das unvollständige Zitat zur Spende zurück.

* `--datei pfad.txt` liest alternativ einen UTF-8-Absatz.
  Die Grenze sind 1.024 Wörter einschließlich Satzzeichen im Absatz,
  512 im Satz und 64 je Frage. Die beiden Modi teilen Wortgrenzen
  bei Apostrophen unterschiedlich.
* `--ausgabe normal` nutzt beim Absatz den auf Beantwortbarkeit
  trainierten Leser. `--ausgabe immer` zeigt alle Antworten.
  `--ausgabe vorsichtig` benutzt ein [zusätzliches Signal](SELECTIVE.md)
  und lässt wesentlich mehr Fragen offen.
* `--json` enthält auch alle Vorschläge und bei einer ausgegebenen
  Antwort deren Zeichenpositionen. Der Start zählt ab null, das Ende ist
  ausgeschlossen. Bei Enthaltung sind Antwort und beide Positionen
  `null`. Die Diagnose mit `--json` oder `--erklaeren` macht auch
  zurückgehaltene Inhalte sichtbar.

### Mehrere Fragen zu einem Satz

```bash
"$PYTHON" -B -m revision_memory.ask --satz 'Mira handed Taro a key.' \
    --frage 'Who handed someone something?' \
    --frage 'Who did someone hand something to?' \
    --frage 'What did someone hand someone?' --gemeinsam --erklaeren
```

Die gemeinsame Prüfung erhält „Mira“, „Taro“ und „a key“. Ohne sie
ändert der zweite Leser die letzte Antwort irrtümlich zu „Taro“.
Die [Zusatzprüfung](JOINT.md) kann bei verschiedenen Fragen mit derselben
richtigen Antwort schaden. Daher bleibt sie optional. Für frei formulierte
Satzfragen wählt `--frei` die mit QAMR trainierte Variante.
Die Enthaltungsoptionen sind auf Absätze beschränkt.

## Wie die Auswahl entsteht

[Der erste Absatzleser](extract.py) lernt aus den Grenzen richtiger
Textstellen. Der [Rust-Code](../examples/fast_memory/events.rs) bewertet
Anfang, Ende und Innenpositionen. Die [Suche](prior.py) überprüft, dass
der erste Kandidat mit dem direkten Gewinner übereinstimmt. Die zwei
Satzaufgaben verwenden die unveränderten ersten Leser des Vorversuchs.
Der Absatzleser wird dafür separat von Grund auf trainiert.

[Der zweite Leser](../examples/fast_memory/review.rs) kodiert unter anderem
Wortumfeld, Fragebezüge sowie Rang und Abstand der Vorschläge.
[Die Auslese](../examples/fast_memory/allocation.rs) benutzt präsynaptische
NERVA-Impulse und postsynaptische Potenziale. Die Differenz zweier Ausgänge
bewertet jede Stelle. Beim Lernen vergleicht das Programm die beste
zulässige Stelle mit dem stärksten falschen Konkurrenten und korrigiert
bei zu geringem Abstand die beteiligten Gewichte. Die Referenzstellen
liefern dabei externe Aufsicht. Merkmale, Aufgaben, Reihenfolge und
Korrektursignal sind vorgegeben. Ein autonomer Erwerb dieser Hierarchie
im 100-Millionen-Netz ist damit offen.

[Die Entscheidung](decision.py) behält die erste Stelle bei Gleichstand.
Für einen Wechsel muss der Vorsprung strikt größer als der kalibrierte
Zuschlag zur ersten Stelle sein. Bei der Enthaltung genügt Gleichheit
mit der Ausgabeschwelle. Die Störgrenze in der Diagnose ist der halbe
Abstand zum nächsten Konkurrenten nach dem Zuschlag. Kleinere unabhängige
Änderungen jedes Wertes erhalten einen eindeutigen Sieger. Bei Gleichstand
entscheidet die Reihenfolge. Die Grenze misst keine Wahrscheinlichkeit
und bezieht sich ausschließlich auf die unabhängige Auswahl bei fester
Liste. Die Beweise und eine getrennte Nachrechnung stehen unter LR-0064
im Schwesterprojekt NERVA_Math.
