# Zusatzvergleich nach dem Öffnen des deutschen Ergebnisses

Die bisherige Vorhersagedatei (SHA-256
`73a7b0d13bea221ed1456b1529880d9b15732e3549e9415e41cd555b7fc6d607`)
enthält 2 424 NERVA-Treffer. Qwen hat nur sehr wenige Beispiele
im Kontext erhalten. Das rechtfertigt einen weiteren Vergleich
mit gleichem Zugang zu den gekennzeichneten Daten.

Ein vortrainierter deutscher [GELECTRA-Encoder](https://huggingface.co/deepset/gelectra-base/tree/bda804fa52cf5c8205159fb622a436291f88b38f)
erhält alle 11 514 Lernfälle. Ein neuer Ausgang mit 60 Klassen
liest den Mittelwert der letzten Schicht ohne Auffüllung und
Randmarken, mit Dropout 0,1. Alle Parameter werden vier Epochen
mit Kreuzentropie und AdamW gelernt. Lernrate linear auf 0,00003
in 10 Prozent der Schritte, danach linear auf null, Gewichtszusatz
0,01 für Matrizen, Gradientenbegrenzung eins, 32 Beispiele pro
Schritt, gleiche Reihenfolge wie beim NERVA-Lauf, Start 12960.
Kurze Stapel am Ende werden beibehalten. Keine Kürzung der
Äußerungen. Die höchste Entwicklungsgenauigkeit nach vollständiger
Epoche bestimmt den Stand, bei Gleichstand die frühere.
Eine Trainingsfolge. Keine weitere Parameterauswahl.

Die Ausgaben für alle Prüffälle werden getrennt gespeichert,
erneut aus den gespeicherten Gewichten erzeugt und erst danach
ausgewertet. Vergleich auf identischen Eingaben und Gruppen nach
[LANGUAGE.md](LANGUAGE.md). Auch das ist ein Vergleich für
Absichtsklassifikation. Unterschiedlich bleiben das Vortraining,
die Architektur, die Optimierung, Parameterzahl und Rechenzeit.
Das Referenzmodell bleibt getrennt von NERVAs Lernkontakten.

## Nachträgliche Ausdauerprüfung

Nach 2 253 Testtreffern des Viererplans ist dessen beste
Entwicklungsleistung am letzten Prüfpunkt erreicht. Daher ein
zweiter, separat ausgewiesener Lauf vom selben vortrainierten
Stand mit zwölf Epochen und über zwölf Epochen gestrecktem
Lernratenplan, sonst identisch. Auswahl wieder nur auf Entwicklung.
Dieser Zusatzvergleich wurde nach Einsicht in beide ersten
Testergebnisse beschlossen. Er ist explorativ.
