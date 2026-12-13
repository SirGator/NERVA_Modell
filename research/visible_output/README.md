# Welche Tasten waren im Editor zu sehen?

Das letzte Sensorbild entsteht vor der letzten Entscheidung. Ein
Anschlag im letzten Fenster kann deshalb erst im Kameranachlauf sichtbar
werden. Diese Offline-Prüfung vergleicht den angezeigten Text mit den
gesendeten Tasten in [REST](../observatory/REST.md) und
[PACED](../observatory/PACED.md). Sie startet keinen Gast.

## Reproduktion

Im Verzeichnis `NERVA_Modell/research` mit Python, Pillow, NumPy und
FFmpeg ausführen. `OUT` bezeichnet den privaten Ordner mit den fertigen
Läufen. Für die Buchstabenmuster müssen in den Aufgaben der gewählten
Läufe zusammen ein kleines a und ein kleines d vorkommen.

```bash
python3 -B -m unittest visible_output.test_audit
python3 -B -m visible_output.audit "$OUT"/rest{R,F,K,Z}{a7,d7}71
python3 -B -m visible_output.audit "$OUT"/pbl{F,S,I,M}{aid,did}71 \
    "$OUT"/pbl{M,D,K,I,B,X,laterK,laterX}count71
```

Die JSON-Ausgabe enthält pro Lauf den Namen, Prüfsummen und Messwerte.
Die Fensternummern in `input_mismatches`, `unreadable_inputs` und
`last_press_window` beginnen bei 1. Die Kamerabildnummern in
`final_frames` beginnen wie in `clock.jsonl` bei 0.

## Zwei getrennte Prüfungen

1. [Die Geräteprüfung](../observatory/audit_task.py) rekonstruiert den
   Auftrag und prüft die tatsächlichen Tastenereignisse. In jedem der
   24 verlustfreien Eingabebilder erwarten wir genau die bis zum
   vorigen Schritt übertragenen Zeichen. Zurückgehaltene Vorschläge
   und die aus dem Ausgangszustand übernommene Aktionskopie zählen
   nicht mit. Unlesbare und abweichende Eingaben werden einzeln gemeldet.
2. Für den Endstand zählen die letzten zwei echten Aufnahmen nach der
   letzten Entscheidung und dem letzten Geräteereignis. Die vom
   [Recorder](../observatory/rig.py) eingefügten Wiederholungen werden
   übersprungen. Die Auswahl erfolgt nach decodierter Bildnummer.
   Beide Aufnahmen müssen dieselbe lesbare Folge zeigen.

Bei übereinstimmenden Schlussbildern gibt `matches_sent` an, ob die
vollständige sichtbare Folge mit den gesendeten Tasten übereinstimmt.
Auch ein stabiles leeres Feld kann zu null Anschlägen passen. Fehlende
Nachlaufbilder, unbekannte Zeichen oder widersprüchliche Endstände
ergeben `null`. Beschädigte Protokolle und Abweichungen zwischen
Film- und Protokolllänge bei der Bildauswahl brechen die Prüfung ab.
Die Endprüfung ist unabhängig von den Abweichungen in den Sensoreingaben.

## Bildvergleich und Grenzen

Das Verfahren gilt für das vorgeöffnete Mousepad auf dem aufgezeichneten
Debian-13-Desktop mit 1280 × 800 Pixeln. Die erste Zeile beginnt bei
(8, 86). Wir prüfen 70 Zellen von je 9 × 18 Pixeln. Die Vorlagen für a
und d stammen ausschließlich aus den Aufgabentexten im ersten Sensorbild.
Den Aufgabenbereich vergleichen wir mit diesem Anfangsbild. Dahinter
akzeptieren wir nur eine geschlossene Buchstabenfolge, einen optionalen
blinkenden Cursor am Ende und Leerraum.

Die Graustufen der Sensorbilder müssen exakt passen. Wegen der
Videokompression tolerieren wir je Zelle eine mittlere absolute
Abweichung von höchstens 5 auf der Skala von 0 bis 255. Die Vorlagen
müssen untereinander mehr als 10 Einheiten Abstand haben.

| Reihe am 12. Dezember 2026 | Läufe | Geprüfte Eingabebilder | Sichtbare Zeichen am Ende | Letzte Taste in Fenster 24 |
| --- | ---: | ---: | ---: | ---: |
| PACED | 16 | 384 | 72 | 16 |
| REST einschließlich Z | 8 | 192 | 136 | 6 |

Alle 576 Eingabebilder und alle 24 Endstände stimmten mit den
Geräteereignissen überein. In den 48 geprüften Kamerabildern lag die
größte mittlere Abweichung einer Zelle unter 2,36. Der kleinste Abstand
zwischen den vier Vorlagen betrug 26,39. Bei REST endeten die Anschläge
in K bei a7 in Fenster 22 und bei d7 in Fenster 23. Alle übrigen
Läufe hatten noch einen Anschlag in Fenster 24.

Die Prüfung belegt den sichtbaren Editorinhalt. Ob die gesamte Folge
den Auftrag erfüllt, prüft die jeweilige Versuchsreihe gesondert.
Der Kameranachlauf gehört nicht zu den Eingaben des Modells.
