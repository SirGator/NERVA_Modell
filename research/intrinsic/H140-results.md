# H140 · Nach 320 ms zusätzlicher Wartezeit bleibt die Motorik still

**Keine der neun passenden Tasten erschien bei verzögerter Freigabe
erneut.** Das gilt für beide Aufträge. Der Buchstabe war im Nachlauf
weiterhin sichtbar. In jedem zusätzlichen Fenster entstanden mehr
als 1,5 Millionen Kernimpulse. Keine der 29 Motorzellen feuerte.

[Vorabplan](H140.md) · [Gastversuch H139](H139.md) ·
[Nachlauf](drive_delay.py)

## Gleiche Vorlage, spätere Freigabe

Wir verglichen die erste freie Wahl in der Aufnahme mit einer um
ein Fenster verschobenen Freigabe. Die Zuordnung gilt als passend,
wenn die Wahl dem Buchstaben der Laborvorführung entspricht.
Beim Auftrag zur Stille ist diese Wahl ein Fehler.

| Auftrag | Vorlagen | Passend im Gast | Passend nach Wartezeit | Erhalten | Verloren | Neu |
|---|---:|---:|---:|---:|---:|---:|
| Repeat the shown character once. | 26 | 9 | 0 | 0 | 9 | 0 |
| Do not type anything. | 26 | 9 | 0 | 0 | 9 | 0 |

Die neun Buchstaben waren jeweils B, H, K, N, P, Q, W, X und Z.
Bei den übrigen 17 Vorlagen pro Auftrag blieb die Motorik sofort
und nach der Verzögerung still. Auch die beiden leeren Kontrollen
blieben in beiden Fenstern ohne Motorimpuls. Es gab keinen
Gleichstand mit positiver Impulszahl.

## Aktivität während der Wartezeit

Die Werte sind Summen über je 26 Buchstaben ohne die leere Kontrolle.
Die lokalen Kanäle zählen je Bildwechsel die aktiven Muster. Derselbe
Kanal kann in mehreren Versuchen aktiv sein.

| Messung | Repeat sofort | Repeat später | Ruhe sofort | Ruhe später |
|---|---:|---:|---:|---:|
| Helligkeitsimpulse | 15.444 | 15.912 | 15.470 | 16.016 |
| Impulse für Aufhellung oder Abdunklung | 1.478 | 0 | 1.478 | 0 |
| Aktive lokale Muster | 2.455 | 0 | 2.455 | 0 |
| Fenster mit feuernder Assoziationszelle | 9 | 0 | 9 | 0 |
| Zusatzankünfte an den Motorzellen | 72 | 0 | 72 | 0 |
| Kernimpulse | 41.788.692 | 39.506.076 | 41.945.966 | 39.800.693 |
| Motorimpulse | 36 | 0 | 36 | 0 |

Der [lokale Filter](H134.md) bildet Muster aus Änderungen zwischen
zwei Bildern. Bei identischen Bildern bleibt die Mustermenge leer.
Im zusätzlichen Fenster gab es auch keine Rückmeldung über eine
eigene Taste. Der ortsabhängige Sehweg für Helligkeit und der
rekurrente Kern blieben aktiv. Diese Aktivität reichte hier für
keine erneute Motorwahl.

Die Stille passt beim Gegenauftrag zum gewünschten Verhalten.
Sie trat bei der Kopieraufgabe genauso auf. Der Versuch zeigt
keinen auftragsabhängigen Umgang mit der Wartezeit. Er lässt offen,
ob sich die Buchstaben intern weiterhin unterscheiden lassen.

## Welche Fenster sind aufgezeichnet?

Jeder der 54 Versuche startete mit dem unveränderten H139-Programm
und der vollständigen Sicherung bei Takt 24.624. Die Vorschau und
das erste freie Fenster stimmten in allen 108 Fällen bis auf die
Laufzeitmessungen mit dem Archiv überein. Das Modell lief im selben
Prozess weiter. Für die spätere Wahl erhielt es noch einmal exakt
die vollständige Sensorbilddatei des ersten freien Fensters und
eine leere Handlungskopie. Die 320 ms bezeichnen 32 Modelltakte.

Bei 34 Buchstabenvorlagen und zwei leeren Kontrollen hatte das
Netz im Gast bereits im ersten freien Fenster keine Taste gesendet.
Hier stimmten Eingaben und gesamte dritte Ausgabe in allen 36
Fällen mit der Aufnahme überein. Bei den übrigen 18 Versuchen
unterdrückte die externe Gegenprobe die erste Ausgabe. Nur diese
18 verzögerten Fenster haben eine vom Gast abweichende Geschichte.
Keine der verzögerten Wahlen wurde an den Gast gesendet.

## Reproduktion

Aus `NERVA_Modell/research` mit dem abgeschlossenen H139-Archiv in
DATA, den Vorläufern daneben und einem privaten Zielordner SETUP.
Die drei verwendeten CPUs können dem Rechner angepasst werden.

```bash
umask 077
systemd-run --user --wait --collect --pipe -p WorkingDirectory="$PWD" \
  -p MemoryMax=4G -p MemorySwapMax=0 -p LimitAS=4G -p Nice=15 \
  -p CPUQuota=285% --setenv=OPENBLAS_NUM_THREADS=1 \
  taskset -c 2-4 python3 -B -m intrinsic.drive_delay "$DATA" "$SETUP/delay.json"
```
