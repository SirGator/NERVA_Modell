# E9b · Mehr Bildkombinationen helfen am Ende nur teilweise

Mit 4.096 oder 16.384 zusätzlichen Neuronen gelangen am Ende im
Mittel **15,33 von 28 neuen Aufgaben**. Ohne Zusatz waren es 12.
Beide Größen übertrafen die zugehörige Kontrolle in allen zwölf
Verläufen. Trotzdem verschlechterte sich jeder Verlauf beim Fortsetzen
des Unterrichts vom fünften bis zum zwölften aufgefüllten Einzelzeichen.
Keine Schaltung löste alle 28 Aufgaben, auch nach freier Übung.

[Vorabfestlegung](E9b.md) · [Frühere Messung](E9a-results.md) ·
[Gastaufnahme](field.py) · [Prüfung](field_audit.py) ·
[Nachlauf](field_score.py) · [Vergleich](field_compare.py) ·
[Verdrahtung](field_projection.py)

## Was als Treffer zählt

Ein sichtbarer Buchstabe verlangt die Taste a, zwei verlangen d.
Das gilt auch bei einer Leerstelle vor oder nach einem Einzelzeichen.
Die 28 neuen Aufgaben bestehen aus zwölf Einzelpositionen für b, e, k
und w, vier Verdopplungen und allen zwölf geordneten Paaren
verschiedener Buchstaben. Dazu kommen 24 frühere Anzeigen, die beiden
eigenen Tastenwirkungen a und d und zwei unbewertete Leerzeichenproben.
Eine ausgebliebene Antwort wäre ein Fehler. In den Blindproben gab es
keine Stille.

Pro Größe mit Zusatz untersuchten wir zwei Gäste mit entgegengesetzter
Motorbelegung, je drei Verdrahtungen und zwei Unterrichtsanfänge. Das
ergibt zwölf Verläufe. Ohne Zusatz gibt es vier. Für den Vergleich
zählt jeweils die Kontrolle desselben Gasts und Anfangs. Der Mittelwert
gibt Treffer pro Verlauf an. Die Summen zählen jede geprüfte Anzeige
in jedem Verlauf einmal.

## Hauptvergleich nach zwölf aufgefüllten Einzelzeichen

| Zusatzzellen | Treffer | Mittel von 28 | Spanne | Änderung zur Kontrolle | Besser / gleich / schlechter |
|---:|---:|---:|---:|---:|---:|
| 0 | 48/112 | 12,00 | 12–12 | — | — |
| 256 | 154/336 | 12,83 | 11–15 | +0,83 | 4 / 6 / 2 |
| 1.024 | 160/336 | 13,33 | 12–16 | +1,33 | 4 / 8 / 0 |
| 4.096 | 184/336 | 15,33 | 14–17 | +3,33 | 12 / 0 / 0 |
| 16.384 | 184/336 | 15,33 | 14–17 | +3,33 | 12 / 0 / 0 |

Eine einfache Einordnung der Punktzahl ergibt sich aus der Verteilung
der Aufgaben. Wer immer d drückt, trifft 16 von 28. Auch die beiden
höchsten Mittel liegen darunter. Die Aufschlüsselung zeigt, welche
Unterscheidungen die Schaltungen dennoch trafen.

| Zusatzzellen | Zeitpunkt | Einzelne / 12 | Doppelte / 4 | Mischpaare / 12 | Frühere / 24 |
|---:|:---|---:|---:|---:|---:|
| 0 | früh | 10,00 | 3,00 | 10,00 | 24,00 |
| 0 | spät | 12,00 | 0,00 | 0,00 | 19,00 |
| 256 | früh | 10,00 | 3,00 | 10,67 | 24,00 |
| 256 | spät | 11,83 | 0,00 | 1,00 | 19,00 |
| 1.024 | früh | 10,33 | 3,33 | 10,00 | 24,00 |
| 1.024 | spät | 12,00 | 0,67 | 0,67 | 19,00 |
| 4.096 | früh | 9,67 | 3,67 | 11,00 | 22,67 |
| 4.096 | spät | 12,00 | 1,33 | 2,00 | 19,00 |
| 16.384 | früh | 7,33 | 4,00 | 11,67 | 19,33 |
| 16.384 | spät | 10,67 | 1,67 | 3,00 | 18,33 |

Mittelwerte unmittelbar nach fünf bzw. zwölf aufgefüllten Einzelzeichen.
Die beiden eigenen Wirkungen gelangen durchgehend mit 2/2. Spät traf
die größte Population über zwölf Verläufe 16 zusätzliche Antworten auf
Paare gegenüber 4.096 Zellen. Genau 16 Treffer bei Einzelzeichen gingen
dafür verloren. Die gleiche Gesamtzahl verdeckt diesen Unterschied.

## Vorgeschichte und Verdrahtung

Nach 32 freien Fenstern beantworteten alle 26 Schaltungen schon x mit a
und xx mit d. Zwölf vertauschte Vorführungen mit 300 µs Abstand zum Reiz
kehrten beide Antworten in allen Schaltungen um. Ab hier begannen zwei
Folgen von je 24 richtigen Beispielen mit 450 µs Abstand, einmal mit x,
einmal mit xx. Anschließend stimmten beide Antworten in 48 der 52
Verläufe. Alle vier Ausnahmen entfielen auf die Schaltungen mit
16.384 Zusatzzellen und Verdrahtung 91. Bei x blieb die Antwort d.

| Zusatzzellen | Nach freier Phase | Nach Vertauschung | Nach Korrektur | Früh 91 / 92 / 93 | Spät 91 / 92 / 93 |
|---:|---:|---:|---:|:---|:---|
| 0 | 19,50 | 9,50 | 19,00 | 23 | 12 |
| 256 | 19,17 | 8,83 | 18,67 | 24 / 24 / 23 | 15 / 11–12 / 12 |
| 1.024 | 18,17 | 8,83 | 19,00 | 26 / 22 / 23 | 16 / 12 / 12 |
| 4.096 | 18,00 | 9,00 | 18,00 | 25 / 23 / 25 | 15 / 14 / 17 |
| 16.384 | 19,33 | 8,83 | 17,67 | 19 / 25 / 25 | 15 / 14 / 17 |

Die ersten drei Spalten nach der Größe zeigen Mittel von 28. Vor der
Aufteilung zählen je Größe sechs Schaltungen bzw. zwei Kontrollen.
Nach der Korrektur folgten je 24 Vorführungen mit abwechselnd
aufgefülltem x und xx. Der frühe Test lag nach neun Vorführungen bei
Beginn mit dem Einzelzeichen und nach zehn bei Beginn mit xx.
Die letzten beiden Spalten zeigen die einzelnen
Trefferzahlen je Verdrahtung. Sie galten für beide Gäste und Anfänge
mit einer Ausnahme. Bei 256 Zellen und Verdrahtung 92 gelangen spät
11 Treffer bei Beginn mit dem Einzelzeichen und 12 bei Beginn mit xx.

## Was in den Gästen gelang

Für die Schaltung mit 16.384 Zusatzzellen und Verdrahtung 91 gab es
zwei neue Aufnahmen in Debian-Gästen. Während der ersten Korrektur
folgte das Netz in beiden Reihenfolgen jeweils nur 13 der 24
richtigen Beispiele. Bei den anschließenden
aufgefüllten Einzelzeichen im Wechsel mit xx folgte es allen 24.
Die Blindprobe ohne Vorführung ergab viermal dieselben Werte.

| Zeitpunkt | Neue gesamt | Einzelne | Doppelte | Mischpaare | Frühere | Eigene |
|:---|---:|---:|---:|---:|---:|---:|
| Früh | 19/28 | 3/12 | 4/4 | 12/12 | 13/24 | 2/2 |
| Spät | 15/28 | 8/12 | 3/4 | 4/12 | 16/24 | 2/2 |

Spät gelangen alle acht Einzelzeichen mit einer Leerstelle. Bei b, e,
k und w allein antwortete das Netz durchweg d. Auch das geübte x
blieb ohne Leerstelle falsch. Die Position des Zeichens und die
sichtbare Wirkung der Schreibmarke kommen als Einfluss weiterhin infrage.

Der Nachlauf startete jede Schaltung vor der ersten Erfahrung. Er
verwendete archivierte Vollbilder aus E8 und E9a. Auf eine eigene Wahl
folgte das aufgezeichnete Bild der jeweils gewählten Taste. Im Abgleich
mit beiden neuen Aufnahmen stimmten alle 728 Fenster mit ihren
Entscheidungen und neuronalen Daten sowie die 16 Speicherstände überein.
Darin enthalten sind 64 freie Fenster, 216 Vorführungen und 448
Blindproben. Die Gastprüfung umfasste 1.456 Motorpotenziale,
7.000 Geräteereignisse und 5.806 Kamerabilder. Die privaten Filme
zeigen je Gast alle 2.903 Bilder der Aufnahme mit 10 Bildern pro
Sekunde in der Langfassung und 15 in der kürzeren Fassung.

## Erhalt nach freier Übung

Jeder Prüfstand erhielt einen eigenen freien Nachlauf ohne Lehrer.
Die Fensterzahlen sind kumuliert. Nach 32 Fenstern kamen 96 und
danach 384 hinzu. Blindproben liefen in eingefrorenen Kopien.
Die freien Nachläufe veränderten den weiteren Unterricht nicht.

| Zusatzzellen | Stand | Sofort | +32 | +128 | +512 | An allen vier Messpunkten richtig |
|---:|:---|---:|---:|---:|---:|---:|
| 0 | früh | 23,00 | 23,00 | 24,00 | 24,00 | 92/92 |
| 0 | spät | 12,00 | 12,00 | 12,00 | 13,50 | 48/48 |
| 256 | früh | 23,67 | 24,17 | 24,33 | 24,67 | 282/284 |
| 256 | spät | 12,83 | 13,00 | 13,42 | 14,50 | 153/154 |
| 1.024 | früh | 23,67 | 24,00 | 24,33 | 24,50 | 282/284 |
| 1.024 | spät | 13,33 | 13,33 | 13,33 | 13,50 | 160/160 |
| 4.096 | früh | 24,33 | 24,33 | 24,33 | 24,42 | 287/292 |
| 4.096 | spät | 15,33 | 15,17 | 16,00 | 16,17 | 180/184 |
| 16.384 | früh | 23,00 | 23,00 | 23,00 | 23,50 | 276/276 |
| 16.384 | spät | 15,33 | 15,50 | 15,67 | 15,67 | 183/184 |

Die vier Zeitspalten zeigen Mittel von 28. Die letzte Spalte zählt
ergänzend, wie viele sofort richtige Antworten auf dieselbe Anzeige
im selben Verlauf auch an allen drei späteren Messpunkten stimmten.
Am späten Stand waren nach 512 Fenstern sämtliche ursprünglichen
Treffer wieder vorhanden, einige waren zwischenzeitlich ausgefallen.
Am frühen Stand erreichte Gast 7813 mit 16.384 Zellen und Verdrahtung
92 nach 512 Fenstern in beiden Anfängen 27/28. Nur k mit folgender
Leerstelle misslang. Damit verfehlte auch dieser Verlauf das Ziel von 28/28.
Das Stabilitätskriterium verlangte alle Treffer in jedem Verlauf
einer Größe an sämtlichen freien Prüfpunkten.

## Wie viele Zusatzneuronen reagierten

Alle Größen besitzen 1.152 Bildsensoren, zwei Kopiezellen für eigene
Handlungen und zwei Motorneuronen. Jede Zusatzzelle erhält drei
verschiedene feste Sensoreingänge der Stärke 0,55. Verbindungen von
dort zu den Motoren entstehen durch dieselbe lokale Lernregel wie
bei den Bildsensoren. Bei gleichem Startwert behält die größere
Schaltung alle Eingangstripel der kleineren.

Bei 80 gleichzeitig aktiven Sensoren enthalten 3.469.680 von
254.140.800 möglichen ungeordneten Tripeln mindestens zwei aktive
Eingänge. Aus dem Ruhezustand reichen diese für Schwelle 1. Gleichmäßig
gezogene Tripel liefern daher den Referenzanteil 1,3653 %. Bei je einem
Impuls im Abstand von 300 oder 450 µs bleibt die Summe im idealen
Modell unter der Schwelle. Diese Rechnungen in
`NERVA_Math/research/validation/CheckEchoField.lean` beschreiben ein
Modell mit reellen Gewichten. Für die tatsächlichen Verdrahtungen
zählten wir die frühen Impulse gesondert nach.

| Zusatz | Neuronen gesamt | Erwartet | Gemessen 91 | 92 | 93 | Spanne je Bild |
|---:|---:|---:|---:|---:|---:|---:|
| 0 | 1.156 | 0 | — | — | — | 0 |
| 256 | 1.412 | 3,495 | 3,536 | 4,125 | 4,232 | 0–9 |
| 1.024 | 2.180 | 13,980 | 14,732 | 13,589 | 15,679 | 7–23 |
| 4.096 | 5.252 | 55,921 | 57,875 | 55,482 | 59,482 | 42–71 |
| 16.384 | 17.540 | 223,684 | 230,839 | 221,107 | 232,375 | 200–265 |

Jeder Messwert ist das Mittel über die 56 Blindbilder nach der freien
Anfangsphase. Beide Gäste ergaben dieselben Zahlen. Die Spanne umfasst
alle Bilder und Verdrahtungen der Zeile. Das Maximum von 265 entstand
bei einem einzelnen Leerzeichen. Eine starke Reaktion allein belegt
also keine Erkennung von Buchstaben.

Bei den Gastaufnahmen feuerten jeweils 1.847 verschiedene Zusatzzellen
mindestens einmal. Je Gast traten 88.350 ihrer Impulse bis zur Wahl
auf. Auf die späteren Bildwirkungen entfielen 83.238 in 7811 und
83.268 in 7813. Zu 49.152 festen Sensorkontakten und zwei festen
Kopieverbindungen kamen nach der Kalibrierung 616 plastische
Motorverbindungen. Nach dem Unterricht waren es 1.769, davon 1.377
aus Zusatzzellen und davon wiederum 1.264 mit positivem Gewicht.

## Technische Kontrolle und Grenzen

Im Unterricht trifft das Beispiel bei 600 µs ein. Sein Signal kann
über eine gelernte direkte Verbindung bei 610 µs am Motor ankommen,
über eine Zusatzzelle bei 620 µs. Im Unterricht und in den
Blindproben verwendet die Wahl in allen Gruppen das
eindeutig höchste Potenzial über 0,25 bei 620 µs. Die hohe
Motorschwelle 65.536 vermeidet ein Zurücksetzen durch einen eigenen
Motorimpuls. Die Kopie der Wahl folgt bei 720 µs und erreicht den
Motor bei 730 µs. Für die Kontrolle ohne Zusatz ergab die Umstellung
gegenüber E9a mit Auslesung bei 610 µs keine Abweichung in den
1.792 vergleichbaren Blindantworten.

Die Prüfung im Nachlauf umfasste 54.080 freie Fenster, 2.808
Vorführungen und 29.120 Blindproben. Bei jeder Blindprobe passten
die frühen Zusatzimpulse bei 310 µs zu den aus dem Vollbild
rekonstruierten Sensorimpulsen bei 300 µs und den festen Tripeln.
Für jede Schaltung wurden die Verbindungen und Gewichte nach der
freien Phase und am Ende beider Unterrichtsfolgen geprüft, insgesamt
78 Speicherstände. Nur bei 16.384 Zellen und Verdrahtung 93 kam ein
ungeordnetes Tripel doppelt vor.

Die Größen teilen sich Bilder, Teile der Lerngeschichte, freie
Hintergrundimpulse und je Verdrahtung viele Eingänge. Auch die beiden
Unterrichtsanfänge teilen ihren Zustand nach der Fehlinformation.
Die Verläufe sind daher abhängig. Mit der Zahl der Neuronen wächst
auch die Zahl möglicher Motorverbindungen. Der Vergleich untersucht
diese konkrete Erweiterung. Eine optimale Netzgröße oder ein
allgemeines Verständnis von Mengen lässt sich daraus nicht ableiten.

## Reproduktion mit dem privaten Archiv

Ab `NERVA_Modell/research`. Beide Gäste verwendeten den Modellstand
`06af9d6` und das archivierte Programm `09/echo-field` mit SHA-256
`a0ca9985cec78b9c548d5bdbd7e1ee7bfcf3448c23a132ca11427f9ff5988a12`.
Die Dateien `09/field/<Gast>/cinema/Provenance.json` enthalten die
Prüfsummen für Aufnahmen, Journale, Quelltexte und Filme.

```bash
set -euo pipefail
umask 077
LAB=$(realpath ../../Messungen/Symbolerwerb)
OUT=$(mktemp -d "$LAB/field-check-XXXXXXXX")
for name in 7811-normal 7813-reverse; do
  python3 -m echo.field_audit "$LAB" "$name" > "$OUT/audit-$name.json"
done
python3 -m echo.field_compare "$LAB/09" "$OUT/comparison.json"
python3 -m echo.field_projection "$LAB/09" > "$OUT/projection.json"
python3 -m unittest echo.field_test echo.field_audit_test \
  echo.field_compare_test echo.field_projection_test
```

Der folgende Nachlauf erzeugt die 26 Schaltungen neu. Die Verweise im
frischen Zielordner liefern die Vergleichsbilder, die Gastaufnahmen
und den freien Nachlauf aus E9a.

```bash
mkdir "$OUT/09"
ln -s "$LAB/08" "$OUT/08"
for path in echo-field field retention 7811-normal 7813-reverse; do
  ln -s "$LAB/09/$path" "$OUT/09/$path"
done
python3 -m echo.field_score "$LAB" "$OUT/09/scale" --jobs 4
python3 -m echo.field_compare "$OUT/09" "$OUT/new-comparison.json"
python3 -m echo.field_projection "$OUT/09" > "$OUT/new-projection.json"
cmp "$OUT/comparison.json" "$OUT/new-comparison.json"
```

Eine neue Aufnahme benötigt einen [vorbereiteten Gast](E8-run.md)
und einen freien Zielpfad unter `09/field`. Die Befehle für 7811 starten
die Aufnahme und anschließend den [lokalen Filmexport](cinema_field.py).

```bash
python3 -m echo.field ../../VM/debian13/grounding-lab "$LAB" 7811-normal
python3 -m echo.cinema_field "$LAB/09/field/7811-normal"
```
