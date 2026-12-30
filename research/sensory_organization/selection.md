# Wenn ein Zeichen fehlt

**Einzelne Bilder lösen je nach erlernter Frage eine Handlung oder
vollständiges Schweigen aus. Zwei Zeichen richtig auseinanderzuhalten
bleibt schwieriger.** Auf keinem zurückgehaltenen Paar gelangen alle
acht Antworten. Das gilt für alle 50 Varianten dieser offenen Suche.

[Aufgabe mit zwei Zeichen](position.md) · [Lernfolgen](selection.py) ·
[Varianten](selection_search.py) · [Antworten](results/selection.json.gz) ·
[Unabhängige Auszählung](audit_selection.py)

## Wie lässt sich eine unvollständige Frage prüfen?

Die erste Aufnahme zeigt wie im [Zeitversuch](lead_time.md) `w` oder
`g`. 2,4 und 3,6 ms später liegen zwei mögliche Zeitpunkte für die
Zeichen. Bei der Einzelprobe erscheint nur an einem der beiden
Zeitpunkte eines von vier Zeichen. Ein zweites Netz erhält dieselben
Bilder und lernt die umgekehrte Bedeutung der Fragen.

* In der einen Belegung ist das vorhandene Zeichen gefragt. Genau seine
  motorische Gruppe muss die meisten aktiven Zellen haben.
* In der anderen Belegung ist der leere Platz gefragt. Alle 32
  motorischen Zellen müssen stumm bleiben. Ein Gleichstand mit
  Aktivität zählt als Fehler.
* Ein Wechsel verlangt beides bei exakt derselben Eingabe.
  Eine vollständige Gruppe verlangt die vier Wechsel für beide Fragen
  und beide Zeitpunkte eines Zeichens in derselben Ansicht.

Das [native Lernfenster][engine] erhält bei einem leeren Ziel nur den
gemeinsamen Vorimpuls aller motorischen Zellen. Die üblichen
zielgerichteten Impulse entfallen. Bei der Prüfung entfallen alle
äußeren motorischen Impulse. Ein fehlendes Bild löst keinen
Ersatzreiz aus.

## Welche Übung ermöglicht den Wechsel?

Jeder Durchgang hat zwei Blöcke mit je 48 Übungen. **F** übt
vollständige Bildpaare. **S** übt die Einzelbilder mit
frageabhängigem Ziel. **P** übt dieselben Einzelbilder und regt
die richtige Gruppe für das vorhandene Zeichen bei jeder Frage an.
**R** zeigt das gleiche Zeichen an beiden Positionen. **Y** ersetzt
die Lücke durch ein Bild von `y`. Die Zahl hinter dem Kürzel ist das
Verhältnis von Abschwächung zu Verstärkung in Prozent. Alle hier
gezeigten Varianten verwenden zwei Hauptregionen und zwei weitere
Regionen mit unterschiedlichen Laufzeiten. Die Rate beträgt 0,04.

| Übung | Wechsel auf Übungsansichten | Handlung auf neuen Ansichten | Schweigen auf neuen Ansichten | Wechsel auf neuen Ansichten |
|---|---:|---:|---:|---:|
| FF-22 | 6,9 % | 36,5 % | 14,9 % | 2,8 % |
| PP-22 | 0 % | 40,3 % | 24,7 % | 0 % |
| RR-22 | 0 % | 42,4 % | 11,5 % | 0 % |
| YY-22 | 2,1 % | 0 % | 100 % | 0 % |
| SS-22 | 21,2 % | 3,5 % | 99,0 % | 2,8 % |
| SS-16 | 31,9 % | 15,3 % | 96,5 % | 13,5 % |
| SF-22 | 27,8 % | 24,7 % | 69,4 % | 11,5 % |
| FS-22 | 29,5 % | 24,3 % | 75,3 % | 13,5 % |

Je Zeile und Ansichtstyp gibt es 288 Wechsel aus sechs Starts,
drei Ansichten, vier Zeichen, zwei Positionen und zwei Fragen.
Bei SS-16 sind auf Übungsansichten 92 Wechsel richtig, auf neuen
39. Nur 2/72 bzw. 0/72 Gruppen erreichen alle vier Wechsel.
Die 100 % Schweigen bei YY-22 illustrieren, warum eine einzelne
Teilquote täuschen kann. PP und RR halten beide Belegungen
während des Lernens identisch. Dort muss der Wechsel ausbleiben.

Bei vollständigen Eingaben erreicht SS-16 auf neuen Paaren und neuen
Ansichten nur 13,2 % richtige Einzelantworten. Auch FS-22 erreicht
dort nur 19,8 %. Der Einzelwechsel belegt daher noch keine
zuverlässige Auswahl zwischen zwei gleichzeitig konkurrierenden
Antworten. Die Reihenfolge und die Menge der Zielimpulse unterscheiden
sich zwischen den Programmen. Um den Effekt der Frage isoliert zu
prüfen, kann man in genau einem Block die Zielzuordnung vertauschen.
Das erhält die Bilder und die Zahl der Impulse je Gruppe.

## Nachvollziehen

Aus dem Verzeichnis `research` mit [Version bc67eaa][engine].
600 Simulationen aus 50 Varianten × 6 Starts × 2 Belegungen.
Für den ersten Lauf wurden bei fünf Arbeitern rund 457 s verstrichene
Zeit und 2.237 CPU-Sekunden gemessen. Der unabhängige Prüfer wertet
28.800 Einzelwechsel und 10.800 Gruppen von Zweierfragen aus.

~~~sh
python3 -B -m sensory_organization.selection_search \
  sensory_organization/results/selection.json.gz > /tmp/selection.log
python3 -B -m sensory_organization.audit_selection \
  sensory_organization/results/selection.json.gz /tmp/selection.log
~~~

Für eine eigene Aufnahme beim ersten Befehl eine neue Ausgabedatei
und zusätzlich `--binary target/release/examples/sensory_organization
--folder /tmp/nerva-selection --jobs 5` verwenden.

[engine]: https://github.com/SirGator/NERVA_Modell/tree/bc67eaa1416ee45ca902b214cfc39278e902fc31/research/examples/sensory_organization
