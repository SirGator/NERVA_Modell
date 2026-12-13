# Welche Wortgruppen kann NERVA selbst lernen?

[Ergebnisse](RESULTS.md) · [Wiederholen](REPRODUCE.md) ·
[Ausgangspunkt](QUESTION.md) · [Versuchsplan](PLAN.md)

Im deutschen MASSIVE-Training taucht „Freitag“ 94-mal auf. Die erste
Stufe kennt weder Wochentage noch die Rolle „Datum“. Trotzdem legt
sie „Freitag“ in einer ihrer Gruppen mit „Dienstag“, „Montag“,
„Samstag“ und „Mittwoch“ zusammen. Die Gruppe von „Berlin“ enthält
„Hamburg“ und „Köln“, aber auch „Dollar“ und „hier“. Die Gruppen
erfassen ähnliche sprachliche Umgebungen. Ob die Ähnlichkeit für
einen konkreten Auftrag reicht, lässt sich an der Ausgabe messen.

## Ausprobieren

Nach dem [lokalen Aufbau](REPRODUCE.md) in `NERVA_Modell/research`.

```bash
./category_memory/ask.sh --massive --sicht gruppen --erklaeren 'Wie wird das Wetter am Freitag in Berlin?'
./category_memory/ask.sh --massive --sicht situation --erklaeren 'Wie wird das Wetter morgen in Zwicklingen?'
./category_memory/ask.sh --sicht situation --json 'Erinnere mich daran, Oma morgen anzurufen'
```

Der zweite Satz ergibt die Absicht „Wetter abfragen“, das Datum
„morgen“ und den Ort „Zwicklingen“. Für dieses Wort gibt es keinen
gespeicherten Eintrag. Der Kontext liefert vorübergehend die Gruppen
9 und 127. Auch der [bisherige Leser](../segment_memory/README.md)
erkennt die Angaben. Der Satz veranschaulicht, wie der Abruf funktioniert.
Das Programm führt keine Aufträge aus und lernt bei der Abfrage keine
dauerhaften Einträge.

| `--sicht` | Wirkung |
|---|---|
| `auswahl` | Standard nach der Wahl auf Entwicklung. MTOP nutzt das erweiterte Wortumfeld, MASSIVE zusätzlich die Gruppen. |
| `bisher` | Unveränderter Leser für äußere Angaben und Teilaufträge |
| `woerter` | Ergänzt das größere Wortumfeld, Zeichenform und Häufigkeiten |
| `gruppen` | Wie `woerter`, zusätzlich die beiden festen Gruppennummern und ihre Nachbarn |
| `situation` | Verwendet die auf Entwicklung gewählte Gewichtung des Gruppenlesers und ergänzt unbekannte Wörter aus ihrem aktuellen Satz |

`woerter` und `gruppen` verwenden dieselbe Gewichtung. Der
[Situationsvergleich](CONTEXT.md) hat eine eigene Bezugsbedingung.
`--erklaeren` zeigt zu jedem Wort die Häufigkeit im Training,
den gespeicherten Eintrag, den Vorschlag aus dem aktuellen Satz und
die tatsächlich an den Leser übergebene Gruppe. Die Beispiele stammen
aus der feineren der beiden Populationen. Sie sind keine Synonyme.
Ein übergebener Eingang kann im begrenzten Verzeichnis fehlen oder
wirkungslos bleiben.

`--json` liefert die [Struktur des Teilauftrags](../segment_memory/README.md)
einschließlich der Positionen im NFC-Text und zusammen mit
`--erklaeren` die Gruppendaten unter `decision.groups`.
`--tokenisiert` trennt MTOP-Wörter und Satzzeichen am Leerraum.
`--massive` wechselt zu einem eigenen flachen Aufgabenkatalog.
Eine Eingabe darf höchstens 4 096 Zeichen und 256 Wörter samt
Satzzeichen umfassen. Für eine unbekannte Aufgabe kann eine unpassende
bekannte Absicht erscheinen.

## Was organisiert sich selbst?

1. [Profile](learn.py) entstehen allein aus den normalisierten
   Trainingswörtern. Pro Wort zählen die nächsten zwei Stellen links
   und rechts und das Paar um die Lücke. Ein Satzende ist ein eigener
   Hinweis. Stufen ab 1, 2, 4, 8, 16 und 32 Beobachtungen ergeben
   binäre Eingänge. Pro Stufe sind mindestens zwei verschiedene
   Worttypen erforderlich. Je Wort bleiben höchstens 128 Eingänge.
2. Zwei getrennte Populationen umfassen 32 und 128 Zellen.
   Ein Wort mit d Eingängen trägt pro aktivem Kontakt die ganzzahlige
   Masse `max(1, round(10 / sqrt(d)))` bei. NERVA summiert die
   Kontaktströme. Python vergleicht die Antworten nach Normierung
   auf die Länge des jeweiligen Kontaktvektors. Der bisherige
   Sieger behält sein Wort bei Gleichstand. Alle neuen Zuordnungen
   entstehen aus demselben alten Stand. Danach werden die Kontakte
   aus allen Beiträgen neu aufgebaut. Die beiden Populationen
   arbeiten unabhängig. Eine Unterordnung der Gruppen ist nicht
   vorgegeben oder nachgewiesen.
3. Der [zusätzliche Rollenleser](train.py) lernt aus den
   vorgegebenen äußeren Markierungen und den aus getrennten Faltungen
   vorhergesagten Absichten. Die Auswahl der Kanäle, die Korrektur
   ganzer Pfade und die Kombination mit beiden bisherigen Leserichtungen
   sind programmiert. Die [gemeinsame Suche](currents.py) lässt die
   Hauptabsicht unverändert. Die Zuordnung von Teilaufträgen übernimmt
   die [vorige Anwendung](../segment_memory/README.md).
4. Für unbekannte Wörter kann der [Abruf](context.py) dieselben
   Kontakte mit den verfügbaren Hinweisen dieses einen Vorkommens
   abfragen. Die Gruppen und die Gewichtung bleiben während der
   Anfrage fest. Es gibt keinen externen Belohnungswert.

Die erste Stufe verwendet eine Variante von
[sphärischem k-Means](https://www.cs.utexas.edu/~inderjit/public_papers/concept_mlj.pdf).
Der Blick auf die Lücke zwischen Nachbarn knüpft an
[Mintz](https://pubmed.ncbi.nlm.nih.gov/14597271/) an.
[Stumper und Kollegen](https://pubmed.ncbi.nlm.nih.gov/21790746/)
beschreiben Grenzen dieses Hinweises in an Kinder gerichteter
deutscher Sprache. Die Verbindung von Umgebung mit Wortform und
die Prüfung zusätzlicher Wortrepräsentationen in einer Folgeaufgabe
greifen Fragen von [Clark](https://aclanthology.org/E03-1009/) und
[Turian und Kollegen](https://aclanthology.org/P10-1040/) auf.
Hier untersuchen wir deutsche Aufträge mit eigenen Kontrollen.

## Formale Reichweite

Im Schwesterprojekt `NERVA_Math` stehen die Beweise unter
`research/lean/Research/Model/CategoryMemory.lean` und die Herleitung
unter `research/investigations/CategoryMemory.md` (KM-770 bis KM-799).
Bei festen Profilen verbessert jeder Wechsel den internen Zielwert
streng. Endlich viele Zuordnungen erzwingen Stillstand. Schon zwei
Wörter mit identischem Profil können dabei verschiedene Rollen
verlangen. Die [Diagnose](BOUND.md) misst den damit verbundenen
Informationsverlust. Diese Konvergenz gilt bei unveränderten Daten.
Sie sagt nichts über den Erhalt alter Fähigkeiten nach neuem Unterricht.
