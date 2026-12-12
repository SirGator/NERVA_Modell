# E8g · Gegenbeispiele korrigieren die Reaktion auf x

Nach 24 zusätzlichen Vorführungen mit aufgefüllten Einzelzeichen
**gelangen beide Einzelpositionen und das doppelte x** bei gleicher
Schreibmarke. Die Kontrollgruppe antwortete bei identischer Breite
immer mit d. Für die neuen Buchstaben ging nach den Gegenbeispielen
die richtige Reaktion auf alle vier Doppelzeichen verloren.
Keine Gruppe bestand am vorab festgelegten Ende den Transfertest.

[Plan](E8g.md) · [Aufnahme](counter.py) · [Prüfung](counter_audit.py) ·
[Erhalt](cursor_score.py) · [Zwischenproben](counter_curve.py)

## Welcher Fehler sich veränderte

Beide Gruppen begannen mit den nach 24 Beispielen bei 450 µs
korrigierten Zuständen aus [E8e](E8e-results.md). Bei normaler
Darstellung waren die Antworten auf x und xx richtig.
[Der erste Vergleich mit Leerzeichen](E8f-results.md) zeigte, dass
die Position der Schreibmarke für alle Antworten als Erklärung genügte.

In der Kontrolle blieb das einzelne x eine Spalte breit. Bei den
Gegenbeispielen stand abwechselnd vor oder hinter dem einzelnen x ein
Leerzeichen. In der folgenden Tabelle steht · für einen getippten
Zwischenraum. Auf dem Bildschirm war die Stelle leer. Die Vorführung
von a folgte jeweils erst nach dem entsprechenden Reiz.
Die Blindprobe zeigte ausschließlich den Reiz.

| Blindanzeige | Soll | Kontrolle | Nach Gegenbeispielen |
|---|---|---|---|
| x | a | a | a |
| x· | a | d | a |
| ·x | a | d | a |
| xx | d | d | d |
| o, i, m, v oder u allein | a | a | a |
| Einer dieser Buchstaben mit einer Leerstelle | a | d | a |
| oo, ii, mm, vv oder uu | d | d | a |
| Eine oder zwei Leerstellen | ohne Bewertung | a oder d nach Breite | beide a |

Das Muster galt für beide Anfänge in beiden Gästen. In der Übung
trafen alle acht Zweige alle 24 vorgeführten Antworten. Im Gast
enthielten die Blindproben der Gegenbeispielgruppe unter den 26
Anzeigen nur noch eine einzige d-Antwort, bei xx. Der Nachlauf mit
32 freien Fenstern ließ sämtliche Antworten beider Gruppen unverändert.

## Warum die Trefferzahl allein täuscht

| Vier neue Formen i, m, v und u | Kontrolle | Gegenbeispiele |
|---|---:|---:|
| Unaufgefüllte Einzelzeichen | 4/4 | 4/4 |
| Aufgefüllte Einzelzeichen in beiden Positionen | 0/8 | 8/8 |
| Doppelzeichen | 4/4 | 0/4 |
| Gewöhnliche Paare | 8/8 | 4/8 |
| Gleiche Schreibmarke | 4/12 | 8/12 |
| Alle unterschiedlichen Anzeigen | 8/16 | 12/16 |

Die letzten drei Zeilen fassen die ersten drei unterschiedlich
zusammen. Die vier Doppelzeichen zählen bei beiden Paarvergleichen.
Für den vorab verlangten Transfer hätten beide Vergleiche vollständig
gelingen müssen. Bei gleicher Breite erzielt schon die konstante
Antwort a acht Treffer. CheckEchoCounter.lean prüft die Häufigkeiten
der sichtbaren Beispiele und zeigt, wie die Trefferzahl bei fester
Breite trotz Verlust der richtigen Doppelbelegung steigen kann.

## Verlauf nach jedem einzelnen Beispiel

Eine nachträgliche Auswertung prüfte nach jeder der 24 Vorführungen
eine eingefrorene Kopie auf allen 26 Anzeigen. Für jede Kopie wurde
außerdem vom zugehörigen plastischen Stand eine getrennte freie Phase
abgezweigt. Keine dieser Messungen beeinflusste den weiteren Unterricht.

Im Nachlauf erreichten die vier Zweige mit Gegenbeispielen jeweils
**genau einmal 24 von 24 Treffern**. Begann die Reihe mit dem einzelnen
x, war es Schritt 9. Begann sie mit xx, war es Schritt 10. Das war
jeweils das fünfte aufgefüllte Einzelzeichen. Bei diesem Stand waren
in allen vier Zweigen auch nach 32 freien Fenstern sämtliche Antworten
richtig. Die jeweils nächste Demonstration zeigte xx mit d. Danach
gelang nur noch eines von vier Doppelzeichen der neuen Formen.
Die letzte richtige Doppelbelegung dieser Formen verschwand in
Schritt 17 beziehungsweise 18. Die Kontrollreihen erreichten zu
keinem Zeitpunkt alle 24 Treffer.

Die 192 Zwischenstände ergaben je 26 Entscheidungen vor und nach
freier Übung. Die Antworten blieben innerhalb dieser 192 Vergleiche
unverändert. Alle Endstände und ihre abschließenden Blindproben
stimmten mit den Aufnahmen im Gast überein. Das Archiv enthält die
vollständigen Messwerte beider Nachläufe. Die Schritte 9 und 10
wurden erst nach Einsicht in den Verlauf identifiziert. Sie sind
keine unabhängig geprüfte Empfehlung für die Unterrichtsdauer. Auch
neue Versuche mit anderen Startwerten und gemischten Buchstaben
stehen aus.

## Neuronale und technische Prüfung

Die Verschiebung der Vorführung von a änderte die 80 aus dem
Bildunterschied berechneten Kanäle für a nicht. Bei normalem x
hatten davon 52 schon auf den Reiz gefeuert. Bei beiden aufgefüllten
Varianten waren es zehn. Dadurch gab es 70 statt 28 neue späte
Impulse. Bei xx mit d waren es unverändert 61. Die Kontrolle endete
mit 338 plastischen Verbindungen, die Gegenbeispiele mit 385.
Die Unterschiede betreffen gleichzeitig die frühere Reizdarstellung
und die Wirkung des nachfolgenden Beispiels.

Die zwei Filme enthalten zusammen 3.573 Kamerabilder. Geprüft wurden
4.176 Geräteereignisse, 400 Entscheidungen und 800 Motorpotenziale.
Die ersten zwölf Vorführungen jedes Kontrollzweigs reproduzierten die
Fortsetzung aus E8e samt gespeichertem Endzustand. Alle acht Zweige
erreichten mit und ohne Neustart in der Mitte denselben Endzustand.
Nur zwei unabhängige Ausgangsverläufe stehen zur Verfügung.

## Reproduktion mit dem privaten Archiv

Ab `NERVA_Modell/research`. Die Zwischenproben und die freie Phase
verwenden aufgezeichnete Bildwirkungen der jeweils selbst gewählten
Taste. Der Film enthält die zusätzlichen 24 Übungen je Zweig und die
darauffolgenden unabhängigen 26 Blindproben im jeweiligen Gast.

```bash
set -euo pipefail
umask 077
LAB=../../Messungen/Symbolerwerb/08
OUT=$(mktemp -d "$LAB/counter-check-XXXXXXXX")
for name in 7811-normal 7813-reverse; do
  python3 -m echo.counter_audit "$LAB" "$name" > "$OUT/audit-$name.json"
done
python3 -m echo.cursor_score "$LAB" "$OUT/retention" --continue-study
python3 -m echo.counter_curve "$LAB" "$OUT/trajectory"
python3 -m unittest echo.counter_test echo.counter_audit_test echo.cursor_score_test
```

Für den [vorbereiteten Gast](E8-run.md) mit einem neuen Archiv, das
bereits die vorangegangenen Versuche bis E8f enthält.

```bash
python3 -m echo.counter ../../VM/debian13/grounding-lab "$LAB" 7811-normal
python3 -m echo.cinema_counter "$LAB/counter/7811-normal"
```
