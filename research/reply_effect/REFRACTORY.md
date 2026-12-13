# Warum ändert die Antwort manchmal die nächste Taste?

Bei fünf von 144 [einzelnen Rückmeldungen](README.md#einzelne-rückmeldungen-in-echo-e8)
in Echo E8 wechselt die Wahl vom Leerbild zur echten Rückmeldung.
Vier dieser fünf Wechsel lassen sich rechnerisch bereits durch das
frühere Feuern derselben Reizsensoren hervorrufen. In zwei dieser vier
Fälle reicht alternativ die Aktivierung zusätzlicher Sensoren aus.

## Welcher Impuls gelangt zur Entscheidung?

Das [Modell im Versuch E8](../echo/E8-results.md) erhält die Rückmeldung
bei 0 µs, den Reiz bei 300 µs und eine mögliche Vorführung bei 600 µs.
Innerhalb der Refraktärzeit von 1.000 µs kann jede Sensorzelle nur einmal
feuern. Ein Sensor, den die Rückmeldung schon aktiviert hat, kann daher
beim Reiz oder der Vorführung keinen zweiten Impuls senden. Sein früherer
Impuls klingt bis zur Auslese bei 610 µs länger ab.

Die [Prüfung](refractory.py) rekonstruiert für jede Entscheidung die
Verbindungsgewichte aus den vorangegangenen Schritten des jeweiligen
Versuchszweigs. Blindproben bleiben außerhalb der Lerngeschichte.
Die Aufteilung erfolgt nach der ersten möglichen Aktivierung ohne
Rückmeldung. Ein Sensor, den sowohl der Reiz als auch die Vorführung
aktivieren, gehört dabei zum Reiz.

| Ursprung der frühen Impulse bei einer echten Rückmeldung | Summe über 144 Fenster | Fenster mit mindestens einem solchen Impuls |
|---|---:|---:|
| Zusätzlich aktivierte Sensoren | 9.232 | 144 |
| Vorgezogen vom späteren Reiz | 1.938 | 144 |
| Vorgezogen von der Vorführung | 350 | 46 |

Pro Fenster ergeben sich damit 80 frühe Impulse. Wiederkehrende Sensoren
werden in jedem Fenster neu gezählt. Alle 576 Motorwertpaare und
Tastenentscheidungen für Original, Leerbild, erhaltenen Cursor und
Spiegelung stimmten exakt mit den Nachläufen des archivierten Programms
überein. Dabei gilt die jeweilige physische Tastaturbelegung.

## Was reicht für einen Wechsel?

Für jeden Paarvergleich übernimmt die Rechnung von der zweiten Variante
wahlweise nur die zusätzlichen Sensoren oder nur das frühere Feuern
derjenigen Sensoren, die auch auf den Reiz oder die Vorführung ansprechen.
Die jeweils andere Gruppe bleibt wie in der ersten Variante. Bei beiden
Eingriffen erhält jede Zelle höchstens einen Impuls vor der Entscheidung.
Die Spalten in der Mitte zählen, welche Änderung allein zur Wahl der
zweiten Variante führt, wenn die beiden Endpunkte verschieden sind.

| Erste → zweite Variante | Wahl wechselt | Nur zusätzliche Sensoren genügen | Nur geänderte Zeiten genügen | Jede Änderung genügt einzeln | Gleiche Endwahl, abweichende Zwischenwahl |
|---|---:|---:|---:|---:|---:|
| Leerbild → Original | 5 | 1 | 2 | 2 | 0 |
| Leere Zeichenfelder mit erhaltenem Cursor → Original | 6 | 0 | 5 | 1 | 1 |
| Gespiegelte Schrift → Original | 0 | 0 | 0 | 0 | 0 |
| Leerbild → leere Zeichenfelder mit erhaltenem Cursor | 3 | 1 | 2 | 0 | 3 |

Alle fünf Wechsel in der ersten Zeile betreffen die kurze Reihe, jeweils
ohne Vorführung und von D zu A. In allen 144 Vergleichen dieser Zeile
veränderte jeder der beiden Einzeleingriffe mindestens einen der zwei
analogen Motorwerte. Eine Änderung der Werte führt also selten zu einer
anderen Wahl.

Die beiden gemischten Impulsfolgen pro Vergleich sind rechnerische
Eingriffe. Sie müssen keinem physisch möglichen Terminalbild entsprechen.
Bei drei Mischungen mit erhaltenem Cursor und 62 mit gespiegelter Schrift
treten sogar mehr als 80 frühe Sensoren auf. Keiner dieser Fälle betraf
eine abweichende Wahl. Die Aufteilung erklärt die unmittelbare Wirkung im
gegebenen Netz. Ob eine Erklärung verstanden wurde oder spätere
Lernschritte verändert hat, bleibt offen.

## Reproduktion

Aus `NERVA_Modell/research` verweist `E` auf das lokale Archiv
`Messungen/Symbolerwerb/08` und `REF` auf die JSON-Ausgabe von
[`reply_effect.terminal`](README.md#einzelne-rückmeldungen-in-echo-e8).
Die Prüfung verwendet das Programm nur zur Kontrolle der Prüfsumme.

```bash
python3 -B -m unittest reply_effect.test_terminal reply_effect.test_refractory
umask 077
out=$(mktemp -d "$E/Impulszeit-XXXXXXXX")
python3 -B -m reply_effect.refractory --binary "$E/echo" --report "$REF" \
  "$E"/781{1-normal,3-reverse} "$E"/long/781{1-normal,3-reverse} > "$out/report.json"
```
