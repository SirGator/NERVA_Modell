# H135 · Eine gelernte Tastenverbindung erzeugt auch Wiederholungen

**Das zusätzliche Sehfeld verband sichtbare Änderungen mit eigenen
Tasten.** In den 40 Fenstern nach vorgeführten Buchstaben erhöhte
das Zuschalten dieser Verbindung die Zahl passender interner
Motorwahlen um 14. Während dieser Messungen war die Tastatur für
das Labor reserviert. Beim freien Tippen verstärkten die neuen
Kontakte vor allem die Wiederholung der letzten eigenen Taste.
Keine der 16 Übungen und keine der 16 Prüfungen gelang.

[Plan](H135.md) · [Lokale Regel](H134-results.md) ·
[Erhebung](local_study.py) · [Auswertung](local_score.py)

## Ein Beispiel aus der Debian-VM

Im gekoppelten Verlauf drückte das Netz in Übung 41 selbst W.
Als das Labor in Übung 42 den zweiten Buchstaben von `pwd`
zeigte, feuerte die neu hinzugekommene Zelle für W. Acht
verzögerte Impulse erreichten die Motorzelle. In Fenster 18
des Übungsjournals war die interne Wahl W. Ohne die zusätzlichen
Ankünfte wäre sie P gewesen. Der zu diesem Zeitpunkt tatsächlich
sichtbare **nächste** Anschlag D kam vom Labor. Das Netz erhielt
für keinen der vorgeführten Anschläge eine Tastenkopie.

## Wie viel die Verbindung bei der Vorführung bewirkte

Bei der Aufnahme übte je ein Verlauf mit gekoppeltem und mit
stummem Zusatzweg. In beiden änderten sich die Kontakte nur aus
der eigenen Erfahrung. In der [getrennten Motorrechnung](local_motor.py)
startet jedes Fenster erneut aus dem echten vorherigen Zustand
aller 29 Motorzellen. Für genau dieses Fenster schalten wir die
zusätzlichen Kontakte an oder aus. Alle anderen Ankünfte und
die laufende lokale Regulation bleiben erhalten. Die Gegenprobe
erzeugt keine Tastendrücke und läuft nie in das nächste Fenster
weiter.

| Aufgezeichneter Verlauf | Vorlagen | Eigene Taste zuvor erlebt | Genau passende Zelle | Motorwahl passend mit Zusatzweg | Ohne Zusatzweg |
|---|---:|---:|---:|---:|---:|
| Gekoppelt | 20 | 8 | 6 | 7 | 1 |
| Stumm | 20 | 10 | 9 | 11 | 3 |

Die tatsächlichen Motorwahlen sind sieben im gekoppelten und drei
im stummen Verlauf. Die Zuordnung zum richtigen Ausgang gelang
der neuen Zellgruppe bei 15 von 18 bereits selbst erlebten
Vorlagen. Bei 22 Vorlagen ohne frühere eigene Rückmeldung blieb
die passende Zelle still. Die sechs passenden Einzelreaktionen
im gekoppelten Verlauf betreffen viermal W sowie je einmal L
und P. Im stummen Verlauf waren es viermal W, dreimal L und
je einmal P und S. Ein S wäre auch ohne Zusatzweg gewählt worden.
Beim Zuschalten entstanden 14 zusätzliche passende Wahlen, keine
passende Wahl ging verloren. Wiederholte Buchstaben und die
gemeinsame Vorgeschichte begrenzen die Aussagekraft.

## Die eigene Ausgabe wirkt als neuer Reiz

Die folgende Tabelle zählt nur freie Fenster unmittelbar nach
einer eigenen Taste. Die beiden rechten Spalten stammen aus
denselben paarweisen Gegenproben wie oben. Bei gekoppelter
Geschichte trat die linke der beiden Wiederholungszahlen auf,
bei stummer die rechte.

| Verlauf | Fenster mit eigener Rückmeldung | Lokale Reaktion | Wiederholung mit Zusatzweg | Ohne Zusatzweg |
|---|---:|---:|---:|---:|
| Übung gekoppelt | 63 | 45 | 44 | 0 |
| Übung stumm | 59 | 29 | 30 | 2 |
| Prüfung gekoppelt nach 44 Übungen | 60 | 35 | 38 | 3 |
| Prüfung gekoppelt nach 48 Übungen | 60 | 54 | 54 | 4 |
| Prüfung stumm nach 44 Übungen | 59 | 13 | 19 | 6 |
| Prüfung stumm nach 48 Übungen | 60 | 49 | 49 | 10 |

Alle 72 geänderten freien Wahlen beim Üben und alle 137 in den
Prüfungen wechselten beim Zuschalten zur unmittelbar vorherigen
Taste. Der Einfluss auf die Motorzelle war nicht zwingend.
In Übungsfenster 28 reagierte die B-Zelle. Mit und ohne
zusätzliche Ankünfte blieb die Wahl Rücktaste.

Bei der Report-Frage zum Ordnerinhalt nach 48 Übungen drückte
der gekoppelte Verlauf erst Enter auf der leeren Zeile, dann D
und vierzehnmal N. Bei der Pfadfrage folgten auf Enter ein A
und vierzehn W. Die Beobachtung passt zu einer Schleife, in der
die Wirkung eines eigenen Anschlags die nächste gleiche Handlung
auslöst. [H136](H136.md) prüft deshalb eine zusätzliche lokale
Hemmung durch die Tastenrückmeldung.

## Aufgaben und Messwerte

Das Labor hatte Aufgabe.txt und Terminal vorab in Debian 13
geöffnet. Beide Verläufe begannen bei Takt 20.528 nach 40
Übungen aus H131 Poisson. Die 29 neuen Zellen und ihre Kontakte
begannen untrainiert. Aus H134 wurden keine Muster oder
Kontaktstärken übernommen. Das Netz erhält nur den abgedunkelten
Desktop und die Kopie der letzten eigenen Taste. Der räumlich
einheitliche 3 × 3 Filter und die Verkabelung je Rückmeldeport
sind konstruiert. Die visuelle Belegung der Kontakte entsteht
lokal. Der externe Decoder lässt je 320 ms höchstens eine der
29 Tasten zu. Kein Chat, keine Erfolgsrückgabe, keine Korrektur
der Motorentscheidung.

Die acht Übungen je Verlauf enthalten je sechs Fenster mit
Laborvorführung und anschließend zehn freie Fenster am wieder
leeren Prompt. Nach vier und acht Übungen luden wir den jeweiligen
Speicherstand getrennt für zwei Show- und zwei Report-Aufträge.
Sie stammen aus H131. Auf die Vorschau folgten je 16 freie
Entscheidungen ohne Vorführung und ohne Änderungen der Gewichte
oder Motorströme. Bei allen acht Paaren änderte „contents“ gegen
„location“ die erste oder zweite freie Entscheidung. Bis dahin
unterschieden sich je Bild nur 2.000 Sensorpixel im Wort.
Nur eine der 16 Prüfungen begann mit dem passenden Buchstaben.
Die 23 abgeschickten Zeilen zeigten 16 unbekannte Befehle
und sieben leere Eingaben. Bei den Übungen gab es drei
unbekannte Befehle im stummen Verlauf.

| Übung | Gekoppelt | Stumm |
|---|---:|---:|
| Anschläge aus 80 freien Fenstern | 71 | 67 |
| Verschiedene Tasten | 15 | 26 |
| Kernimpulse einschließlich Beobachtung | 223.311.960 | 225.855.876 |
| Übertragungen zwischen Regionen | 385.772.250 | 390.177.649 |
| Erhöhungen rekurrenter Gewichte | 270.526.313 | 275.080.855 |
| Absenkungen rekurrenter Gewichte | 256.321.358 | 261.289.155 |
| Verstärkungen der neuen Kontakte | 4.917 | 7.572 |
| Abschwächungen der neuen Kontakte | 523 | 726 |
| Übergänge zu leitend / still | 2.534 / 370 | 3.832 / 543 |
| Am Ende leitend | 2.164 | 3.289 |

Die Topologie ist fest. Ein Kontakt kann mehrfach umschalten.
Die 1.012.375 Neuronen enthalten eine Million verbundene
Kernzellen in acht Regionen. Die 52.044.805 Modellkontakte
schließen die 29.957 neuen Kontakte und auch stumme Verbindungen
ein. Die höchste Prozessspitze des Modells lag bei 94,77 MB
ohne Kamera und VM.

## Kontrollen und Reproduktion

Der [Bau](local_build.py) prüfte die Fortsetzung gegen den
H131-Stand und jeden Neustart. Der [vollständige Nachlauf](local_audit.py)
bestätigte alle 528 Fenster und 20 Endzustände bytegenau.
Die [separate Sensorrechnung](local_check.py) prüfte die alten
Kanäle und den neuen Reizweg einschließlich aller Kontaktstärken.
Die [Motorprüfung](../examples/reentry_motor.rs) bestätigte alle
16.896 Takte und die Endzustände. Die beiden lokalen Filme
enthalten die vollständigen 3.286 Bilder in 5 Minuten und
28,6 Sekunden beziehungsweise vier vollständige Versuche in
39,4 Sekunden. Die erste Prüfung beginnt bei 02:43,4.

Aus `NERVA_Modell/research` mit DATA neben dem abgeschlossenen
H131-Archiv, einer eigenen offline betriebenen Kopie des
H131-Gasts und einem privaten Prüfverzeichnis MOTORS.
Modellprozesse liefen mit 8 GiB Grenze ohne Swap, der separate
Motorprüfer mit 4 GiB.

```bash
umask 077
export OPENBLAS_NUM_THREADS=1
python3 -B -m intrinsic.local_build "$DATA"
python3 -B -m intrinsic.local_motor "$DATA" "$MOTORS" build
for phase in train tests
do
  python3 -B -m intrinsic.local_study "$GUEST" "$DATA" "$phase"
  python3 -B -m intrinsic.local_audit "$DATA" "$phase" --quick
  python3 -B -m intrinsic.local_check "$DATA" "$phase"
  python3 -B -m intrinsic.local_motor "$DATA" "$MOTORS" "$phase"
  python3 -B -m intrinsic.local_audit "$DATA" "$phase"
done
python3 -B -m intrinsic.local_score "$DATA" "$MOTORS"
```
