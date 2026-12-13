# NERVA · Vom gefundenen Beleg zum Satz

Das lokale Programm sucht zu einer oder zwei Fragen Textstellen
und setzt sie zu einem Satzentwurf zusammen. Es kann auch mit
vorgegebenen Werten arbeiten. Jeder Wortschritt löst einen echten
Impuls in einer NERVA-Zelle aus. Die Zellen tragen Informationen
über frühere Ausgabeschritte weiter. Sprachmerkmale und die
Auswahl der nächsten Wortadresse stammen aus separat trainierten
Komponenten. Die Lernregel im großen Ring bleibt unverändert.

**Einschränkung.** Auf 32 verdeckt durchgesehenen natürlichen
Fragen waren fünf Entwürfe zugleich verständlich formuliert und
inhaltlich eindeutig passend. Bei zwei Angaben zu einem gemeinsamen
Ereignis in den kontrollierten Satzformen war die Ausgabe nach
Korrektur der Großschreibung wesentlich besser. Belege vor der
Verwendung am Original prüfen.

[Messungen](RESULTS.md) · [Wiederholung](REPRODUCE.md) ·
[Versuche zum fortlaufenden Lernen](../capability_lab/README.md)

## Ausprobieren

Die lokale CPU-Anwendung liegt unter `Messungen/Lernspeicher`.
Ohne weitere Argumente verarbeitet sie zwei erfundene Texte.

```bash
./Messungen/Lernspeicher/schreiben.sh --details
./Messungen/Lernspeicher/schreiben.sh \
  --frage "Von wem wurde die Wetterstation in Lindenau eröffnet?" \
  --frage "Wann wurde die Wetterstation in Lindenau eröffnet?" \
  --text "Die Wetterstation in Lindenau wurde von Amira Falk eröffnet." \
  --text "Die Wetterstation in Lindenau wurde 1996 eröffnet." \
  --beleg auskunft.html
./Messungen/Lernspeicher/schreiben.sh \
  --frage "Wer entwarf die Wetterstation am Steinweg?" \
  Messungen/Lernspeicher/SehPDFProbe-whFiGz7E/sample.pdf --json
```

Der integrierte Beispielaufruf ergab „Die Wetterstation in
Lindenau wurde 1996 von Amira Falk eröffnet.“ Beim PDF fand der
Leser Melina Ufer auf Seite zwei. Bei Beschränkung auf Seite eins
mit `--seite 1` verweigerte die Standardprüfung den Satz. Über
`--antwort` können in der Reihenfolge der Fragen bekannte Werte
vorgegeben werden. Die Auswahl der Quelle entfällt dann.
Textdateien, Markdown, einspaltige Bilder und PDFs verwenden
denselben [Leser](../binding_reader/README.md). Bild- und
PDF-Belege beziehen sich auf die erkannte Zeichenfolge.

* `--beleg` erstellt eine neue Datei mit farblich ausgezeichnetem
  Wortursprung, Ausschnitt und ursprünglicher Ausgabe. Eine
  vorhandene Datei wird nicht überschrieben.
* `--json --details` liefert die gewählten Adressen und die
  ungefilterten Vorschläge an denselben Schritten.
* `--pruefung standard` verlangt die Hälfte der alphabetischen
  Fragewörter mit mindestens fünf Zeichen ab dem zweiten Wort.
  Sind keine solchen Wörter da, greift diese Teilprüfung nicht.
  Ein aus dem Lernteil geschätztes Ziffernmuster kann den Beleg
  zusätzlich ablehnen. `wort` schaltet die Formprüfung ab.
  `streng` verlangt außerdem den hohen Abstand des Lesers zur
  leeren Antwort. `offen` ermöglicht die ursprüngliche Suche
  ohne Ablehnung. Bei zwei Fragen müssen beide Prüfungen gelingen.

Diese Filter erkennen weder beliebige falsche Zuordnungen noch
logische Widersprüche. Es findet keine selbstständige Überprüfung
an der Außenwelt statt.
