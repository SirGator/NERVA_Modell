# E14 · Was bleibt, wenn das Beispiel verschwindet?

**Die gezielte Korrektur gelang mit sichtbarer Hilfe bei 122 von
132 vorherigen Fehlern. Ohne Hilfe blieb keine dieser Korrekturen
erhalten.** Beim nächsten unbegleiteten Test waren alle 132
Antworten erneut falsch. Nach 60 freien Aktionen mit sichtbarer
Wirkung ergab sich derselbe Befund.

Eine vollständige Vorführung nach jeder Aufgabe ergab ein anderes
Bild. Nach 24 Beispielen waren mehr neue Antworten richtig als nach
24 Übungen ohne Hilfe. Gegenüber dem Ausgangszustand gingen jedoch
mehr richtige Antworten verloren als hinzukamen. Der [Zusatzversuch
E14a](E14a-results.md) untersucht einen kurzen Anstieg nach nur
fünf Vorführungen.

[Plan vor der Aufnahme](E14.md) · [Externer Partner](span.py) ·
[Aufnahmeprüfung](span_audit.py) · [Nachlauf](span_score.py) ·
[Vergleich](span_compare.py) · [Filme](cinema_span.py)

## Welche Information erreichte das Netz?

Jede Schaltung begann mit 32 spontanen Aktionen im Debian-Terminal.
Die Belegung war bei Gast 7811 normal und bei 7813 umgekehrt. Das
Netz sah die Wirkung der selbst gewählten Taste. Anders als bei
[E13](E13-results.md) gab es keine vorausgehende Unterrichtsreihe.
Von E13 dienten nur Bildreferenzen zur Kontrolle des fertigen
Bildschirmaufbaus.

Der regelbasierte Partner H zeigte zwölf Übungen zweimal. Beim
zweiten Durchgang fügte er genau dort ein sichtbares a oder d
hinzu, wo die beobachtete erste Antwort falsch war oder ausblieb.
Er erhielt keine Motorwerte und keine Daten aus Testläufen. An das
Netz gingen nur die regulären Bildschirmbilder. Alle Beispiele
stammten aus dem Übungsvorrat mit g und l. Jedes Netz wählte selbst.
Im Blindtest liefen weder Unterricht noch Plastizität. Der Testprozess
speicherte keinen Folgezustand.

H und N hatten vor dem ersten Eingriff denselben Verlauf. In beiden
gelangen zunächst 156 von 288 Antworten. Im zweiten Durchgang waren
es bei H 266, bei N 144. Die Korrekturen hatten auch messbare
neuronale Folgen. Über die 24 Vergleiche der entstandenen
Schaltungen kamen 53.862 gelernte Verbindungen nur auf einer der
beiden Seiten vor. 71.798 gemeinsame Verbindungen unterschieden sich
im Gewicht. Bei allen 1.920 anschließenden Blindproben unterschieden
sich die Motorwerte und bei keiner die Taste. Das blieb nach 60 freien
Aktionen so. Eine bloße Zählung neuer Verbindungen hätte die spätere
Leistung falsch eingeschätzt.

## Neue Zeichen und beide Paararten

Alle Schaltungen sahen dieselben 36 neuen Anzeigen. Je zwölf
enthielten ein Einzelzeichen, zwei gleiche oder zwei ungleiche
Buchstaben aus e, i, m, w. Die drei Spalten und die Cursorposition
waren immer gleich. Für jede Paarart vergleichen wir zwölf Einzel-
mit zwölf Paarbildern. Die Summe beider Vergleiche zählt die
Einzelbilder zweimal. Eine konstante Taste erreicht 24 von 48
Punkten je Schaltung, insgesamt 576 von 1.152. Die 864 einzelnen
Antworten bleiben für die Analyse der Wechsel getrennt.

| Lernbedingung | Einzel / 288 | Gleich / 288 | Ungleich / 288 | Treffer / 864 | Punkte / 1.152 | Punkte nach 60 freien Aktionen |
|---|---:|---:|---:|---:|---:|---:|
| B · vor Unterricht | 288 | 124 | 99 | 511 | 799 | – |
| D · jedes Beispiel, 300 µs | 288 | 70 | 86 | 444 | 732 | 732 |
| L · jedes Beispiel, 600 µs | 288 | 70 | 86 | 444 | 732 | 732 |
| H · nach sichtbarem Fehler | 288 | 0 | 0 | 288 | 576 | 576 |
| N · dieselben Übungen allein | 288 | 0 | 0 | 288 | 576 | 576 |
| F · freie Exploration | 288 | 124 | 99 | 511 | 799 | 807 |

**Hauptvergleich L gegen D.** Der größere Abstand änderte während
der 576 Übungen jedes Motorwertepaar. Die beteiligten Zellen
verschoben ihre Impulszeiten, die Menge der feuernden Zellen und
die Tasten blieben gleich. Am Ende stimmten alle gelernten
Verbindungen und ihre Gewichte exakt überein. In den anschließenden
1.920 Blindproben, 1.440 freien Fenstern und nochmals 1.920 Blindproben
waren auch alle Motorwerte gleich. Die beiden Zeitabstände lagen
innerhalb desselben Fensters für die lokale Plastizität. Aus dem
Vergleich folgt keine Aussage über Abstände außerhalb dieses Bereichs.

**Die Wahl der Kontrolle ändert die Aussage.** D gewann gegenüber N
156 Treffer ohne Verlust. Gegenüber B gewann D 106 Treffer und verlor
173. Vier Schaltungen verbesserten sich, drei blieben gleich und 17
verschlechterten sich. Gegenüber F ergab sich unmittelbar dieselbe
Bilanz. Zwischen B und F verbargen sich hinter der identischen Summe
sieben Gewinne und sieben Verluste. Auf dem zweiten Satz mit b, k,
u und v erreichte D dagegen 356 von 576 Treffern, B und F jeweils 333.
Die Ergebnisse hängen also auch vom verwendeten Zeichensatz ab.

## Reichen zwei der drei Spalten?

Nach D oder L gelangen 156 von 192 Paaren mit Lücke und **kein
einziges der 384 benachbarten Paare**. Für jede der 24 Schaltungen
konnte eine feste Tabelle der beiden Randzeichen alle 36 gewählten
Tasten wiedergeben. Die Belegung allein genügte dafür nicht. Bei den
gefilmten Schaltungen ergab jedes Paar mit Lücke ein d, außer bei
zwei i. Vor dem Unterricht passte bei keiner Schaltung eine Tabelle
aus nur zwei beliebigen festen Spalten.

Die [Spaltenprüfung](span_columns.py) betrachtet zu jedem Paar die
beiden Einzelbilder, die durch Löschen eines Buchstabens entstehen.
In 514 von 576 Vergleichen bei gleichen und 524 von 576 bei ungleichen
Buchstaben erhöhte das Paar nach D den Motorwert von d relativ zu a.
Die richtige Kombination aus a für das Einzelbild und d für das
Paar trat nur 140 bzw. 172 Mal auf. Es handelt sich um Vergleiche
separater Anzeigen. Beide Einzelbilder desselben Paares werden
gezählt. Eine mit den Tasten vereinbare Regel beschreibt das
beobachtete Verhalten. Sie identifiziert keinen internen Algorithmus.

Die formale Prüfung [CheckEchoSpan.lean](https://github.com/SirGator/NERVA_Math/blob/d0e45e52d1b626f52f81a6f0999ba98f4849d7e6/research/validation/CheckEchoSpan.lean)
belegt unter anderem, dass beide Teilwerte genau dann über der
konstanten Wahl liegen, wenn die Punkte größer sind als 24 plus
der absolute Trefferunterschied beider Paararten. Schon eine
Regel für die erste Spalte schafft 32 Punkte. Die zusätzliche
Berechnung über alle Projektionen zeigt für die vorliegenden 36
Bilder dieselbe Obergrenze für jede feste Auswahl von zwei Spalten.
Alle 24 Schaltungen bestanden nach D und L beide Teilvergleiche,
aber keine überschritt 32 Punkte. Vor dem Unterricht lagen 16 darüber.

## Netzgröße

In jeder Zeile stehen die Summen dreier Verdrahtungen je Gast.
Ein Wert gilt für höchstens 144 Punkte. Die Felder sind ineinander
enthalten. Die größere Variante behält die Eingänge aller kleineren
Zellen derselben Verdrahtung. Ableseschwelle und Lernregel sind
unverändert.

| Neuronen insgesamt | Gast | B | D und L je | H und N je | F | F nach 60 |
|---:|---|---:|---:|---:|---:|---:|
| 5.252 | 7811 | 107 | 89 | 72 | 102 | 107 |
| 5.252 | 7813 | 102 | 89 | 72 | 107 | 107 |
| 33.924 | 7811 | 96 | 92 | 72 | 96 | 96 |
| 33.924 | 7813 | 96 | 92 | 72 | 96 | 96 |
| 66.692 | 7811 | 102 | 92 | 72 | 102 | 102 |
| 66.692 | 7813 | 102 | 92 | 72 | 102 | 102 |
| 132.228 | 7811 | 98 | 93 | 72 | 96 | 98 |
| 132.228 | 7813 | 96 | 93 | 72 | 98 | 99 |

Das größte Feld lag nach D acht Punkte über dem kleinsten,
zusammengerechnet über beide Gäste. In jeder Größe blieb D unter B.
Die Größe allein erklärt kein verallgemeinertes Mengenverständnis.
Die Startwerte sind mit der Belegung gekoppelt und die Schaltungen
teilen Eingänge und Bilder. Es sind keine 24 unabhängigen Stichproben.
Die fünf Zweige prüfen hier Zeitpunkt und Umfang der Vorführung.
Den Vergleich mit menschlichen und KI-Textantworten dokumentiert
[E8](E8-results.md) getrennt.

## Aufnahmen und Reproduktion

Beide gefilmten Schaltungen hatten 66.692 Neuronen und Verdrahtung
101. Sie sind in den 24 Fällen enthalten. Die beiden Prüfungen
bestätigten 93 verschiedene Vollbilder je Gast, alle 1.264 realen
Entscheidungen und zwölf gespeicherte Zustände. Die Kamera erfasste
5.910 und 6.053 Bilder ohne Wiederholungen. Die früheste Eingabe
ist das vor der Entscheidung tatsächlich erfasste Sensorbild.
Die sichtbare eigene Tastenwirkung folgt später. Der Kameratakt
von 100 ms ist ein separater Nachweis. Die [lokale Zeitleiste](span_timeline.py)
springt zum ersten Kontrollbild ab Übergabe an das Netz und vor
dessen Tastenwahl. Sie zeigt die getrennt berechneten Antworten
der Testkopien neben dem ursprünglichen Film.

Die unabhängige Rechnung prüfte 31.968 Fenster, 63.936 Motorwerte,
48.930.703 Impulse und 264 vollständige Netzwerkstände. Davon
entfielen 44.383.945 Impulse auf die zusätzlichen Feldzellen.
Eine Unterbrechung durch SIGTERM betraf die Nachläufe. 13 vollständige
Konfigurationen blieben erhalten. Elf wurden ab Geburt wiederholt.
Alle 44 bereits geschriebenen Teildateien waren bytegleich. Die
Gäste und die zugehörigen Originalaufnahmen waren zu diesem
Zeitpunkt bereits abgeschlossen.

Aufnahmestand `5a9944d`, Kern `73c3e57`, Modellprogramm `14/echo-span`,
SHA-256 `5dd1936e71b066b9f2419826f68007741e2a49b09ac68310dd6f1d76ccde9d88`.
Die folgenden Befehle ab `NERVA_Modell/research` verwenden das private
Archiv mit den E13-Bildreferenzen, der freien E9f-Kontrolle und den
abgeschlossenen E14-Gastläufen.

```bash
set -euo pipefail
umask 077
LAB=$(realpath ../../Messungen/Symbolerwerb)
OUT=$(mktemp -d "$LAB/e14-check-XXXXXXXX")
for name in 7811-normal 7813-reverse; do
  python3 -m echo.span_audit "$LAB" "$name" > "$OUT/audit-${name:0:4}.json"
  cmp "$LAB/14/audit-${name:0:4}.json" "$OUT/audit-${name:0:4}.json"
done
python3 -m echo.span_compare "$LAB" "$LAB/14/scale" "$OUT/comparison.json" --jobs 2
python3 -m echo.span_columns "$LAB" > "$OUT/columns.json"
for file in comparison columns; do
  cmp "$LAB/14/$file.json" "$OUT/$file.json"
done
```

Um die Zustände und Impulse von Geburt an neu zu erzeugen,
kann der Nachlauf auch in ein neues Verzeichnis schreiben.

```bash
python3 -m echo.span_score "$LAB" "$OUT/scale" --jobs 4
python3 -m echo.span_compare "$LAB" "$OUT/scale" "$OUT/repeat.json" --jobs 2
cmp "$LAB/14/comparison.json" "$OUT/repeat.json"
```
