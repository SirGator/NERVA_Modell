# Gestaffelte Bildung der Bildpfade

Auf 20 neuen Graphen löst die sofortige Bildung **575 von 960 Bildern**
in allen vier Zuordnungen. Dieselbe Kontaktliste in vier Schritten
eingebaut erreicht 489. Mit erneuter lokaler Bewertung nach jeder
Stufe sind es 414. Die Verbesserung aus der
[Tokenaufgabe](https://github.com/SirGator/Nerva-Token/blob/main/docs/benchmarks/direct-local-maturation.md)
überträgt sich unter den [geprüften Bedingungen](refinement-maturation-protocol.md)
nicht auf die Benennung der Bilder.

| Variante | Punkte | Vollständig / 960 | Einzeln / 3.840 | Ziel ohne Spike | Weitere aktive Ausgänge |
|---|---:|---:|---:|---:|---:|
| Sofort | 570 | 575 | 3.308 | 325 | 294 |
| Gleiche Liste in vier Schritten | 468 | 489 | 3.045 | 138 | 1.102 |
| Neue Wahl, zwei Schritte | 387 | 395 | 2.969 | 663 | 370 |
| Neue Wahl, vier Schritte | 402 | 414 | 2.958 | 727 | 284 |
| Neue Wahl, acht Schritte | 302 | 338 | 2.720 | 1.048 | 130 |
| Keine neuen Kontakte | −957 | 0 | 3 | 3.837 | 0 |
| Zufällige Quellen | −431 | 1 | 731 | 3.104 | 42 |
| Unabhängige Benennung | −902 | 0 | 58 | 3.709 | 198 |
| Neue E gesperrt | −960 | 0 | 0 | 3.840 | 0 |
| Neue I gesperrt | 508 | 523 | 3.163 | 136 | 903 |

Die lokale Auswahl in vier Schritten verliert 168 Punkte gegenüber
sofortiger Bildung und 66 gegenüber der verzögerten Liste. Jeweils
vier Graphen gewinnen. Keine der drei Vorgaben ist erfüllt.
Die beiden Sperren betreffen die Auswahl in vier Schritten.

## Zwei unterschiedliche Fehlermuster

Von 256 Verbindungen sind bei erneuter Auswahl und vier Stufen im
Mittel 158,55 auch in der ursprünglichen Liste. Die Zahl der
hemmenden Kontakte und die Summe ihrer Beträge sind Mittelwerte je
Ausgabeneuron nach der Übung. Beide Helligkeiten sind im Test neu.

| Bildung | I-Kontakte | Summe I | Helligkeit 190 / 480 | Helligkeit 235 / 480 |
|---|---:|---:|---:|---:|
| Sofort | 2,37 | 0,081 | 288 | 287 |
| Verzögerte Liste | 2,37 | 0,094 | 265 | 224 |
| Zwei Stufen | 4,29 | 0,179 | 193 | 202 |
| Vier Stufen | 6,37 | 0,280 | 182 | 232 |
| Acht Stufen | 7,05 | 0,303 | 124 | 214 |
| Vier, neue I gesperrt | 6,37 gesperrt | 0 wirksam | 295 | 228 |

Mit späterem Einbau derselben Quellen feuern häufig weitere
Ausgänge. Mit erneuter Auswahl verstummt dagegen häufiger das Ziel.
Die Sperre aller neuen I-Verbindungen wirkt auch auf die vier
Eingangsports. Sie isoliert deshalb keine einzelne Ausgabesynapse.
Weitere Unterschiede zur Tokenaufgabe sind die Anfangsbeträge,
die verbleibende Zeit zur Gewichtsanpassung und die gepulste
Übertragung. Diese Ursachen sind noch getrennt zu prüfen.

## Reproduktion

[Kontaktreihenfolge, Stufengrößen, Gewichte und Entscheidungen](refinement_maturation)
umfassen 20 Prozesse. Summe ihrer Laufzeiten 535,9 Sekunden,
maximal 17.096 KiB RSS je Prozess. Der Prüfer rekonstruiert die
Helligkeit, die vier Zuordnungen, die Obergrenzen pro Empfänger und
die zeitlich und im Vorzeichen angepasste Zufallskontrolle.

~~~sh
python3 -B research/token_ports/refinement_maturation.py
python3 -B research/token_ports/refinement_maturation.py --run /tmp/new-maturation
~~~
