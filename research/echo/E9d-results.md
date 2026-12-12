# E9d · Mehr Zeit hilft bei der Vorführung

**Bei 1.200 µs folgten beide Netze zusammen allen 32 Vorführungen.
Beim nächsten Versuch ohne Beispiel behielten sie die Korrektur in
keinem dieser 32 Fälle bei.** Die beiden Rückmeldezeichen hatten
in den 448 Blindentscheidungen der Gäste keine erkennbare Wirkung
auf die Tastenwahl. In den Nachrechnungen blieb das Ergebnis nach
bis zu 512 freien Handlungen gleich.

[Festlegung](E9d.md) · [Aufnahme](delay.py) · [Kameraprüfung](delay_audit.py)
· [Nachlauf](delay_score.py) · [Gegenprüfung](delay_compare.py)
· [Auswertung](delay_summary.py) · [Motorwerte](delay_voltage.py)

## Wie oft wurde die Vorführung befolgt?

Das erste Bild enthielt eine Rückmeldung zur letzten eigenen Wahl oder
eine leere Eingabe. In E9c kam die nächste Aufgabe 300 µs später, in den
neuen Aufnahmen 1.200 µs später. In beiden Fällen folgte bei Bedarf
weitere 300 µs später die Vorführung. Die Angaben betreffen die
Modellzeit. Der Gastfilm hat seine eigene Uhr.

| Abstand in µs | N ohne Zeichen | P mit p nach Erfolg | Q mit q nach Erfolg | S feste Zeichenfolge | Messung |
|---:|---:|---:|---:|---:|---|
| 300 | 4/4 | 0/4 | 0/4 | 0/4 | E9c und Nachlauf |
| 700 | 4/4 | 4/4 | 4/4 | 4/4 | Nachlauf |
| 999 | 4/4 | 4/4 | 4/4 | 4/4 | Nachlauf |
| 1.000 | 4/4 | 4/4 | 2/4 | 2/4 | Nachlauf |
| 1.200 | 4/4 | 4/4 | 4/4 | 4/4 | E9d und Nachlauf |
| 3.000 | 4/4 | 4/4 | 4/4 | 4/4 | Nachlauf |

Die Tabelle gilt je Gast. Der Lernpartner zeigte ein Beispiel nur nach
einer Fehlwahl. Für beide Motorbelegungen änderten sich zwischen den
beiden Aufnahmen je zwölf von 320 Entscheidungen. Alle zwölf lagen
im zweiten Versuch einer Dreiergruppe und fielen auf eine Vorführung.
Bei gleicher Vorgeschichte wurde im Zweig N die komplette Messreihe
nach Ausrichtung der Impulszeiten reproduziert.

## Hauptvergleich ohne Vorführung

Die Zahlen gelten jeweils für P und für Q, zusammen über beide Gäste.
In jedem der beiden Zweige gab es je 16 dritte Versuche.

| Abstand | Passend wiederholt nach richtiger Wahl | Korrigiert nach falscher Wahl | Korrekt insgesamt |
|---:|---:|---:|---:|
| 300 µs | 8/8 | 0/8 | 8/16 |
| 1.200 µs | 8/16 | keine Gelegenheit | 8/16 |

Bei 1.200 µs war jede zweite Wahl richtig. Daher ließ sich für diesen
Abstand im dritten Versuch keine Reaktion auf einen vorangegangenen
Fehler messen. Nach allen 16 korrekten Vorführungen in P und Q über
beide Gäste wechselten die Netze zurück zu d. In N und S geschah das
ebenfalls. Beim dritten Versuch gaben alle Zweige stets d ein. Ein
unmittelbarer Tausch der Zeichen aus demselben Vorzustand änderte
in keinem der 384 dritten Versuche über alle sechs Abstände die Taste.

## Warum es auf eine Mikrosekunde ankommen kann

Beim ersten Auftreten eines Zeichens hatte das Netz in allen Zweigen
dieselbe Vorgeschichte. Als Aufgabe erschien x mit folgender Leerstelle,
als Beispiel a. Die Tabelle zeigt für Gast 7811 die Differenz der
Motorpotenziale für d und a. Positive Werte begünstigen d. Die beiden
letzten Spalten zählen tatsächlich feuernde Sensoren bei den
Anzeigen mit p bzw. q.

| Abstand in µs | Leer | p | q | Beim Aufgabenreiz p / q | Beim Beispiel p / q |
|---:|---:|---:|---:|---:|---:|
| 300 | −0,2935 | +15,1696 | +15,5885 | 69 / 69 | 24 / 17 |
| 700 | −0,2935 | −6,5289 | −9,2277 | 69 / 69 | 74 / 77 |
| 999 | −0,2935 | −7,0634 | −9,6375 | 69 / 69 | 74 / 77 |
| 1.000 | −0,2935 | +0,0284 | −0,0409 | 80 / 80 | 70 / 70 |
| 1.200 | −0,2935 | −0,1232 | −0,1572 | 80 / 80 | 70 / 70 |
| 3.000 | −0,2935 | −0,2828 | −0,2796 | 80 / 80 | 70 / 70 |

Bei 700 und 999 µs blockierte das Rückmeldezeichen noch einen Teil
des Aufgabenreizes. Beim Beispiel waren diese Sensoren wieder bereit.
Ab 1.000 µs konnten sie bereits auf den Reiz reagieren. Dadurch waren
einige beim Beispiel erneut blockiert. Die leere Kontrolle löste
bei Reiz und Beispiel stets 80 und 70 Sensorimpulse aus.

In 768 Vergleichen änderte p gegenüber q immer das Motorwertepaar.
Die acht Tastenwechsel lagen alle beim ersten Hinweis nach 1.000 µs.
Sie beruhen auf **zwei verschiedenen Vorzuständen**, je einem pro Gast,
jeweils viermal für die vier Zweige geprüft. Auch bei umgekehrter
Motorbelegung drückte die Schaltung mit p ein d und mit q ein a.
Die Potenzialdifferenzen betrugen dort +0,0406 und −0,0286.
Bereits vor Erfahrung mit diesen Zeichen reichten die unterschiedlichen
Bilder für den Wechsel aus. Im weiteren Verlauf misslang in Q und S
noch die Vorführung bei Gruppenindex 4, Schritt 2. Die einzelne
Vertauschung von p und q zu diesem späteren Zeitpunkt änderte keine
Wahl mehr. Die vorherige Folge hatte sich bereits unterschieden.

## Neuronale Messung und Lean

Die beiden E9d-Gäste starteten wie in [E9c](E9c-results.md) im
jeweiligen Zustand x0 mit 17.540 Neuronen. Je Gast feuerten 1.911
verschiedene Zusatzzellen. Von ihren 161.020 Impulsen lagen 87.220
vor oder bei der Wahl und 73.800 danach. Alle vier Zweige endeten
bei je 2.065 gelernten Kontakten, davon 439 direkte und 1.626 aus
der zusätzlichen Population.

Während der 96 Lernfenster je Gast traten vor der jeweiligen Wahl
2.655 erneute Impulse einer schon im Fenster aktiven Zelle auf.
Bei 4.985 Übertragungen über einzelne Kanten hatte die erste Ankunft
inzwischen eine ältere lokale Gewichtsänderung verbucht. 184
Übertragungen wurden stärker und 4.801 schwächer. Die aktuelle
Handlungskopie trat erst nach der Wahl auf.

Die [rechnerische Aufteilung](delay_voltage.py) verwendet dieselben
aufgezeichneten Impulsfolgen und addiert die Beiträge in beiden
Reihenfolgen. Bei allen 96 markierten Entscheidungen beider Gäste
änderten sowohl das Restpotenzial des Zeichens als auch die inzwischen
verbuchten Änderungen die Motorwerte. In keiner der vier Summen fiel
eine andere Wahl. Die zugehörigen Vergleiche mit leerer Eingabe
bestätigten die Ausgangssumme. Diese Rechnung verändert keinen
Simulatorzustand. Sie untersucht ausschließlich die jeweilige Wahl.

[CheckEchoDelay.lean](../../../NERVA_Math/research/validation/CheckEchoDelay.lean)
beweist die Zeitgrenzen für wiederholtes Feuern und lokale Bestätigung
im verwendeten Zeitmodell. Eine frühe Markierung kommt für die
Bestätigung durch die spätere Kopie auf dem direkten Weg nur bei
einem Abstand unter 380 µs infrage, über eine Zusatzzelle unter
390 µs. Auch eine dafür zu alte Markierung kann noch zur Spannung
am Motor beitragen. Die Beweise betreffen die Regeln, die Messung
liefert die konkreten Antworten.

## Übertragung, Erhalt und Grenzen

Die 48 Folgen aus zwei Gästen, sechs Abständen und vier Zweigen
lieferten direkt und nach 32, 128 sowie 512 freien Schritten insgesamt
192 Prüfungen. **Alle 192 Antwortfolgen stimmten auf sämtlichen
56 Bildern mit dem jeweiligen Ausgangszustand überein.** Die 16/28
Treffer auf den neuen Bildern ergaben sich vollständig aus der
konstanten Wahl d. Auf den früheren Anzeigen gelangen 6/24 und auf
den eigenen Tasteneffekten 2/2. Die zwei Leerzeichenproben blieben
unbewertet. Die Blindkopien erhielten weder Hinweise noch Beispiele.

Die Änderung der Anzeigezeit reichte aus, um die unmittelbare
Nachahmung zu ermöglichen. Eine dauerhafte Korrektur oder ein
Verständnis der Rückmeldung wurde in diesen zwei gezielt ausgewählten
Zuständen mit derselben Zusatzverdrahtung nicht beobachtet. Die
Zeitpunkte und Zweige sind voneinander abhängig. Die Nachrechnungen
sind keine weiteren Gastaufnahmen.

## Reproduktion

Die Gastaufnahmen entstanden ab `14014bb`. Die neue Binärdatei
`09/echo-delay` hat SHA-256
`a40cc9e5f065ccf141fdca40a496b9c84244e7a660306a9d4b60371c7eb6f299`.
Die privaten Filme umfassen 2.412 und 2.409 Kamerabilder. Die Prüfung
bestätigte alle 96 Markierungen in beiden Fassungen. Die
[Filmausgabe](cinema_delay.py) zeigt getrennte Zeitpunkte für die
Wahl im Unterricht und in der Blindprüfung.

Die Nachrechnung bestätigte 1.280 Entscheidungen beider Gastreihen,
alle 768 Vorzustände mit je drei Bildvarianten, 24.576 freie Fenster,
10.752 einzelne Blindentscheidungen und 204 gespeicherte Graphen.
Die Kontrolle von 16.492.112 Impulsen und 76.032 Motorwerten enthält
die erneut berechneten Gastentscheidungen.

Ab `NERVA_Modell/research` mit privatem Archiv. Für neue Aufnahmen
benötigt man einen [vorbereiteten Gast](E8-run.md) und einen freien
Zielpfad unter `09/delay`. Für die Kontrolle der vorhandenen Aufnahmen
werden nur die gespeicherten Vollbilder und Programme benötigt.

```bash
set -euo pipefail
umask 077
LAB=$(realpath ../../Messungen/Symbolerwerb)
OUT=$(mktemp -d "$LAB/delay-check-XXXXXXXX")
for name in 7811-normal 7813-reverse; do
  python3 -m echo.delay_audit "$LAB" "$name" > "$OUT/audit-$name.json"
done
python3 -m echo.delay_voltage "$LAB/09" > "$OUT/voltage.json"
python3 -m echo.delay_summary "$LAB/09" > "$OUT/summary.json"
python3 -m echo.delay_score "$LAB" "$OUT/results" --jobs 6
python3 -m echo.delay_compare "$LAB" "$OUT/results" "$OUT/comparison.json" --jobs 4
for file in voltage summary comparison; do
  cmp "$LAB/09/delay/$file.json" "$OUT/$file.json"
done
```

Zum Aufnehmen in einem frischen Archiv mit E9b und E9c für 7811
dienen die folgenden Befehle.

```bash
python3 -m echo.delay ../../VM/debian13/grounding-lab "$LAB" 7811-normal
python3 -m echo.cinema_delay "$LAB/09/delay/7811-normal"
```
