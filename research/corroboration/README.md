# Rückfragen und Lernkapazität

Wann sollte eine neue Erfahrung eine alte Antwort verändern?
Wie viel kann ein Netz anschließend noch lernen? Die Versuchsreihe
erweitert das [Lernlabor](../capability_lab/README.md) um den Abruf
zusätzlicher Meldungen, eine Berichtigung im Netz und anschließenden
Unterricht an 128 neuen Kombinationen.

[Messungen und Grenzen](RESULTS.md) · [Nachrechnen](REPRODUCE.md) ·
[Versuchsplan zum weiteren Unterricht](PRESSURE.md) ·
[Mathematische Kontrolle](CEILING.md)

## Drei Ergebnisse

* **Berichtigung.** Vorher war auf 512 von 1 024 strittigen Fällen
  die Motorwahl richtig. Nach gezieltem Nachlernen und Abschalten
  der Beobachter waren es 965. Im späteren Unterricht blieben
  alle alten Entscheidungen erhalten, einschließlich der 59 Fehler.
* **Kapazität.** Bei 256 physisch vorhandenen Zellen in der späten
  Stufe steigt der Abruf neuer Kombinationen von 2 686 auf 4 096
  richtige Antworten, wenn alle statt nur der ersten 128 für neue
  Zuordnungen freigegeben sind. Das Ergebnis gilt nach Unterricht
  an sämtlichen neuen Kombinationen. Zur Halbzeit liegen alle
  Varianten bei 49,02 Prozent auf den noch ungelernten Fällen.
* **Text.** Ohne Stimmen neuer Personen erzielte die Kombination
  aus festem Sprachleser und lokal gelernten Textsignalen
  476 von 800 Treffern. Der Leser allein erreichte 609, die lokale
  Qwen-Referenz 698. Aussagen über die Sprachleistung müssen die
  verwendeten vortrainierten Modelle und zusätzliche Auskünfte
  getrennt ausweisen.

## Was jeweils entscheidet

[Die Rust-Schaltung](../examples/fast_memory/corroboration.rs)
lernt aus der zeitlichen Reihenfolge von Meldungen und späteren
Bestätigungen. Zwei Kontakte pro Quellensignal ändern sich durch
lokale Vorschläge der Paarregel. Die Zählvariante schätzt daraus
eine geglättete Häufigkeit. Eine Schaltung aus sechs Zellen löst
bei zwei entgegengesetzten eindeutigen Vorschlägen eine Rückfrage
aus. Die Versuchsumgebung wählt die Quellen nach gelerntem
Gewichtsunterschied, richtet die gemeldeten Bits aus und leitet
Lehrimpulse weiter. Die Entscheidung, welches Signal eine
Bestätigung ist, bleibt Teil der Umgebung.

[Die zweistufige Schaltung](../examples/fast_memory/hierarchy.rs)
bildet aus gleichzeitig eintreffenden Impulsen zuerst Paare,
dann Kombinationen zweier Paare. Separate Ausgänge lesen die
frühe und die späte Aktivität ab. Ein [hemmender Schaltkreis](../examples/fast_memory/relay.rs)
kann den frühen Beitrag unterdrücken. Bei gefrorener Ablesung
sind Stille und uneindeutige Motorwahl Fehler. Die Rollen der
Stufen, Zeitfenster und Lernwege sind entworfen. Die Zuordnungen
zu einzelnen Reizen entstehen während des Unterrichts.

Die Lean-Datei `Research.Model.Corroboration` im Schwesterprojekt
NERVA_Math enthält 25 öffentliche Sätze. Die Einträge KM-610 bis
KM-629 ordnen sie im mathematischen Forschungsprogramm ein.
Die formalen Sätze behandeln idealisierte Ablesungen. In den
Versuchen werden die tatsächlichen Impulse und Spannungen geprüft.

## Zwei lokale Einstiege

Im gemeinsamen Arbeitsverzeichnis sind zwei Startdateien mit
geprüften lokalen Modellständen eingerichtet.

```bash
Messungen/Lernspeicher/nachlernen.sh --reiz 4
Messungen/Lernspeicher/nachlernen.sh --reiz 4 --welt 1 --ohne-satz
Messungen/Lernspeicher/nachlernen.sh --reiz 4 --lernen kopie --json
Messungen/Lernspeicher/aussage.sh
Messungen/Lernspeicher/aussage.sh --aussage 'Die Brücke wurde 1967 eröffnet.' \
  --quelle Archiv 'Die Brücke wurde 1967 eröffnet.' \
  --quelle Notiz 'Die Brücke wurde erst 2022 eröffnet.' \
  --quelle Chronik 'Im Jahr 1967 fand die Eröffnung der Brücke statt.'
```

[Nachlernen](demo.py) führt den künstlichen Versuch jedes Mal neu
aus. Die Zuordnung von zwei Motorentscheidungen zu Person und Jahr
ist vorgegeben. Die deutsche Formulierung liefert der gesonderte
[Satzschreiber](../answer_memory/README.md). Mit `--ohne-satz`
entfällt er. Die fiktiven Orte und Ereignisse sind keine Tatsachen.

[Die Textprüfung](judge.py) liest selbst angegebene Texte in
Eingabereihenfolge. Der fest vortrainierte mehrsprachige Leser
und die an englischen Stimmen kalibrierten NERVA-Kontakte müssen
sich über die Unterstützung einig sein. Nur eine explizite
Widerspruchsmeldung mit passendem Kontaktsignal zählt dagegen.
Alle anderen Fälle enthalten sich. Bei zwei entgegengesetzten
Stimmen löst der Konfliktimpuls die Suche nach einer dritten aus.
Weniger als zwei gleichgerichtete Antworten ergeben „offen“.
Es zählen höchstens drei eindeutige Stimmen. Weitere Quellen
können ungelesen bleiben. Die Reihenfolge kann das Urteil ändern.

Identische Texte nach NFC- und Leerraumnormalisierung zählen
einmal. Verschiedene Texte für denselben Herkunftsnamen sind
unzulässig. Paraphrasen oder verborgene Abhängigkeiten können
weiterhin mehrfach zählen. Die Herkunftsnamen werden hier weder
als unabhängig noch als verlässlich geprüft. Alle Texte teilen
denselben Leser. Das Werkzeug prüft Textbezug, ermittelt keine
Wahrheit und führt keine Websuche durch. Es trainiert beim Aufruf
keine dauerhaften Gewichte. Die zwei Einstiege sind getrennte
Versuche. Eine freie deutsche Aussage löst keine Änderung am
großen Modell aus.
