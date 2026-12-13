# H205 · Warum eine feste Enter-Zelle beide Ausgaben verfehlt

[Fragestellung](H205.md) · [Auswertung](outcome_separation.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/2a1e6071c273ce601422c000614c75404c8c1ae1/research/validation/CheckOutcomeSeparation.lean)

**Die beiden vorgeführten Terminalausgaben unterscheiden sich an
39 Merkmalen. Um auf beide zu reagieren, dürfte eine einzige feste
Kontaktmenge zusammen höchstens 27 Abweichungen haben. Damit ist
diese Doppelreaktion bei der heutigen Schwelle ausgeschlossen.**

## Was tatsächlich zu sehen war

Wir rekonstruierten die Bildänderungen aus allen 544 Lernfenstern
von [H199](H199-results.md) und [H203](H203-results.md) und prüften
acht gespeicherte lokale Endstände. X bezeichnet die sichtbare Wirkung
der vorgeführten Eingabetaste nach `ls`, Y die nach `pwd`. Die jeweils
16 Wiederholungen ergaben pro Aufgabe dieselbe Merkmalsmenge. Bei
einer Vorführung gab es keine eigene Tastenkopie. Der Antrieb der
lokalen Enter-Zelle lag bei X zwischen −3 817 und −521, bei Y
zwischen −5 714 und −66. Keiner der 32 Werte erreichte acht.

| Gelernte Leitung nach acht Übungen | Kontakte für Enter | Antrieb X | Antrieb Y |
|---|---:|---:|---:|
| H199 view | 246 | −569 | −194 |
| H199 reset | 457 | −3 817 | −3 570 |
| H203 view | 238 | −537 | −66 |
| H203 reset | 239 | −521 | −82 |

Die beiden letzten Spalten wenden dieselbe jeweilige Endleitung
rechnerisch auf beide Bilder an. Während der Lernläufe konnte sie
sich bei eigenen Enter-Kopien ändern.

## Welche Leitung wäre überhaupt möglich?

Ohne Kopieabzug beträgt der Antrieb für das Bild X bei leitenden
Kontakten L genau `|X| − 16 · |X △ L|`. Die symmetrische Differenz
zählt fehlende wie überzählige Kontakte. Von den 247 Merkmalen
in X und 222 in Y sind 215 gemeinsam. Bei Schwelle 8 dürfen
höchstens 14 beziehungsweise 13 Merkmale abweichen. Jede der
39 unterschiedlichen Stellen muss jedoch in mindestens einer
der beiden Antworten als Abweichung zählen. Diese Grenze gilt
auch bei beliebig vielen Zwischenbildern, solange keine eigene
Enter-Kopie die Leitung ändern kann.

Für getrennte erfolgreiche Zustände müssten mindestens zwölf
Kontakte ihren Schaltzustand wechseln. Lean zeigt auch, dass
zwölf genügen, wenn man beide Leitungen frei wählen darf.
Für dieselbe feste Leitung ist der bestmögliche kleinere Antrieb
−82. Wir starteten rechnerisch bei X und wechselten die ersten
20 der 39 verschiedenen Stellen in aufsteigender Merkmalsnummer.

| Rein rechnerische Leitung | Abstand X / Y | Antrieb X / Y |
|---|---:|---:|
| X | 0 / 39 | 247 / −402 |
| Y | 39 / 0 | −377 / 222 |
| Beispiel mit 237 Kontakten | 20 / 19 | −73 / −82 |

Die kleinste gleichmäßige Anhebung für eine gemeinsame Antwort
beträgt 90. Im Beispiel ergäben sich damit 17 und 8. Das ist
eine Kapazitätsgrenze. Weder Anhebung noch Kontaktmengen wurden
in das Netz übernommen.

## Antworten auf eigene Eingaben

Bei 17 eigenen Enter-Kopien traten neun verschiedene Bildwechsel
auf. Die tatsächlich lernende Zelle feuerte bei drei von 17,
mit Antrieben über alle 17 Fälle von −5 969 bis 96. Ohne den
Kopieabzug von 128 wären es bei denselben Zuständen fünf gewesen.
Wir prüften auch die drei konstruierten Leitungen ohne Kopieabzug.

| Eingaben | Leitung | Treffer bei Schwelle 8 | Mit rechnerisch +90 | Davon verschiedene Muster |
|---|---|---:|---:|---:|
| Erlebte Bilder | X | 0/17 | 0/17 | 0/9 |
| Erlebte Bilder | Y | 0/17 | 10/17 | 5/9 |
| Erlebte Bilder | Beispiel | 0/17 | 0/17 | 0/9 |
| Vor Rücksetzung | X | 0/17 | 0/17 | 0/7 |
| Vor Rücksetzung | Y | 0/17 | 13/17 | 5/7 |
| Vor Rücksetzung | Beispiel | 0/17 | 0/17 | 0/7 |

In der letzten Gruppe wurden nur die drei vorzeitig geleerten
Schlussbilder gegen die aufgezeichnete Tastenauswirkung ausgetauscht.
Die Ergebnisse für die Beispielmenge gelten für diese Auswahl.
Andere gleich gute Leitungen können auf eigene Eingaben anders
reagieren.

## Vergleich mit den vorgeführten Buchstaben

Die jeweils zugehörige lokale Zelle feuerte bei l in 8/16,
bei p in 8/16, bei s in 4/16, bei w in 16/16 und bei d in 0/16
Fällen. Die Bildwechsel enthielten der Reihe nach 78, 106, 97,
105 und 111 Merkmale. Auch hier reicht für kein Paar eine einzige
feste Leitung. In der wirklichen Schaltung besitzen die Buchstaben
getrennte Zellen.

| Paar | Abstand | Kleinste gemeinsame Anhebung |
|---|---:|---:|
| l, p | 54 | 350 |
| l, s | 35 | 202 |
| l, w | 53 | 346 |
| l, d | 57 | 377 |
| p, s | 53 | 334 |
| p, w | 55 | 350 |
| p, d | 65 | 425 |
| s, w | 68 | 455 |
| s, d | 60 | 391 |
| w, d | 58 | 367 |

Eine Erkennung unterschiedlicher Terminalausgaben durch mehrere
Bahnen oder über andere Zeitabschnitte bleibt offen. Der lokale
Treffer allein sagt weder die nächste Taste noch das Verstehen
eines Befehls voraus. [H206](H206.md) untersucht, was Wiederholung
mit den tatsächlich verfügbaren Erfahrungen erreichen kann.

## Reproduktion

Ab `research/` mit den privaten Aufnahmen und einem freien Zielpfad.

```sh
python -B -m unittest intrinsic.test_outcome_separation
python -B -m intrinsic.outcome_separation "$INTR" "$INTR/setup-H205/results.json"
```

SHA-256 der Auswertung
`09d45dcf60316bea2e172f28c5d7e652034fdfecd455e7b018ec153a4bfa286f`.
