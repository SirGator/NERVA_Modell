# H142 · Der letzte Kerntakt unterscheidet keine Buchstaben

**Für jeden Auftrag war das letzte Impulsmuster bei allen 26
Buchstaben und der leeren Kontrolle identisch.** Wir haben für jede
der eine Million Kernzellen einzeln geprüft, ob sie in Takt 24.816
feuerte. Das ist der letzte 10-ms-Takt des vierten freien Fensters,
1,28 Sekunden Modellzeit nach dem ersten Bild der wieder leeren
Zeile.

[Vorabplan](H142.md) · [Versuch in Debian](H141.md) ·
[Passive Auswertung](trace_core.py)

## Hauptvergleich mit allen 26 Vorlagen

| Auftrag | Feuernde Kernzellen | Verschiedene Muster | Abstand zur eigenen leeren Kontrolle |
|---|---:|---:|---:|
| Repeat the shown character once. | 47.067 | 1 | 0 für alle 26 |
| Do not type anything. | 47.053 | 1 | 0 für alle 26 |

Alle 676 Vergleiche zwischen den beiden Aufträgen ergaben denselben
Hamming-Abstand von 138 Bits. 46.991 Kernzellen feuerten bei beiden
Aufträgen. Weitere 76 feuerten nur beim Kopierauftrag, 62 nur beim
Gegenauftrag. Die Aufgabe blieb die ganze Zeit auf dem Bildschirm.

Für jede Anfrage waren alle 26 Vergleichsbuchstaben gleich weit
entfernt. Die externe Auswertung enthielt sich bei jedem Gleichstand.
Die leere Kontrolle gehörte nie zu den Kandidaten.

| Anfrage → Kandidaten | Treffer | Eindeutig falsch | Gleichstand | Erwartete Treffer bei Umbenennung |
|---|---:|---:|---:|---:|
| Kopieren → Ruhe | 0 | 0 | 26 | 0/26 = 0 |
| Ruhe → Kopieren | 0 | 0 | 26 | 0/26 = 0 |

Für die Referenz werden die Buchstabennamen einer Seite gleichmäßig
vertauscht. Jede eindeutige Wahl träfe dabei mit Wahrscheinlichkeit
1/26. Hier gab es keine eindeutige Wahl. Auch mit anderer Zuordnung
der Namen könnten wir keinen einzelnen Buchstaben auswählen.

## Bilder und Impulse nach dem Löschen

Innerhalb jedes Auftrags stimmten ab Fenster 2 alle ursprünglichen
Vollbilder und alle abgedunkelten Sensorbilder mit dem Bild vor der
Vorführung überein. Das Labor hatte den vorgeführten Buchstaben mit
der Rücktaste entfernt. Beim Leerfall gab es keine Labortaste.

Im ersten leeren Bild reagierten die Änderungskanäle noch auf den
Übergang vom sichtbaren zum gelöschten Zeichen. Die Tabelle zählt
verschiedene Folgen unter den 26 Vorlagen je Auftrag. Die Zahlen
gelten für beide Aufträge einzeln.

| Fenster | Sensorbilder | Helligkeit | Aufhellung | Abdunklung | Alle Rezeptoren | Lokale Mustermengen |
|---|---:|---:|---:|---:|---:|---:|
| 1, Buchstabe sichtbar | 26 | 1 | 26 | 2 | 26 | 26 |
| 2, gerade gelöscht | 1 | 1 | 2 | 26 | 26 | 26 |
| 3, 4 und 5, jeweils | 1 | 1 | 1 | 1 | 1 | 1 |

Eine Rezeptorfolge enthält die registrierten Impulszahlen je Kanal
und 10-ms-Takt nach der Sperrzeit der Eingangszellen. Ab Fenster 3
war diese Folge je Fenster innerhalb des Auftrags auch bei der leeren
Kontrolle gleich. Die Tabelle vergleicht Vorlagen im selben Fenster.
Sie trifft keine Aussage über feinere Impulszeiten innerhalb eines
Takts oder die Gleichheit aufeinanderfolgender Fenster.

## Nachträgliche Kontrolle ohne eigene Anschläge

Nach H drückte das Netz in Fenster 2 bei beiden Aufträgen selbst
die Rücktaste. Die Zeile war schon leer. Das Bild blieb gleich,
die eigene Handlungskopie erreichte das Netz in Fenster 3.
Alle anderen Vorlagen und beide leeren Kontrollen blieben ohne
eigene Tastendrücke.

Deshalb schlossen wir zusätzlich alle Buchstaben aus, die bei
mindestens einem Auftrag zu einer eigenen Taste geführt hatten.
Das entfernte nur H aus Anfragen und Kandidaten. Bei den übrigen
25 Buchstaben blieben alle Abstände zur eigenen leeren Kontrolle
null. In beiden Richtungen ergaben sich je 25 Gleichstände, keine
Treffer, keine eindeutig falschen Wahlen und eine Erwartung von
0/25 = 0 Treffern. Diese Teilgruppe wurde erst nach Beobachtung
der Rücktaste festgelegt.

## Was offen bleibt

Der Vergleich betrifft einen einzigen Takt bei einem Lernstand.
Die Messung erfasst weder Spannungen und Aktivitätsspuren noch
die vollständigen vorherigen Impulsfolgen im Kern. Ein anderer
Zustandswert könnte noch Information über das Zeichen enthalten.
Auch die unterschiedlichen Muster zwischen den sichtbaren
Aufträgen genügen nicht als Nachweis von Sprachverständnis.

## Reproduktion

Der Prüfer kontrolliert das abgeschlossene H141-Archiv mit seinen
324 Fenstern, den Aktionen, Rückmeldungen und allen 54 gesicherten
Endzuständen. Er liest das fünfte 32-Bit-Wort jedes 44-Byte-Eintrags
als letzten Impulstakt. Die Summen der feuernden Zellen je Region
müssen mit den protokollierten Zahlen übereinstimmen. Das Netz
erhält keine Ergebnisse aus dieser Prüfung.

Aus `NERVA_Modell/research` mit H141 als DATA, den Vorgängern
daneben und einem privaten Zielordner SETUP.

```bash
umask 077
systemd-run --user --wait --collect --pipe -p WorkingDirectory="$PWD" \
  -p MemoryMax=4G -p MemorySwapMax=0 -p LimitAS=4G -p Nice=15 \
  -p CPUQuota=200% --setenv=OPENBLAS_NUM_THREADS=1 \
  taskset -c 0-1 python3 -B -m intrinsic.trace_core "$DATA" "$SETUP/core.json"
```
