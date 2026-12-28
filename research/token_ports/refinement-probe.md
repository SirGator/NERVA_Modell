# Vor der Kontaktbildung reagieren einige Ausgänge auch auf fremde Zeichen

Nachträgliche Diagnose der [40 Grundgraphen](refinement-repeat.md).
Die vier Ausgänge pro Graph ergeben 160 physische Zellen. Über die
vier getrennt gelernten Benennungen soll jede von ihnen in insgesamt
48 Einzelversuchen feuern. Neun Zellen verfehlen mindestens zwölf
dieser Gelegenheiten. Auf sie entfallen **242 von 361** stummen
Zielantworten. Die Unterteilung verwendet die Prüfergebnisse und dient
nur zur Ursachenanalyse.

Wir haben die ersten 64 Bild-Zeichen-Paare je Benennung noch einmal
beobachtet. Alle 160 Quelllisten vor Einbau der Kontakte sind identisch
mit der ursprünglichen Messung. Die Werte sind mittlere Zuwächse der
Spike-Spur, nach Abzug der bis zum Fensterende abgeklungenen früheren
Spur. Pro Zelle 64 passende und 192 fremde Zeichen über alle vier
Lernläufe, vor jeder weiteren Übung.

| Zelle | Zahl | Ausgang passend | Ausgang fremd | Eingang passend | Eingang fremd |
|---|---:|---:|---:|---:|---:|
| Mindestens zwölf Ausfälle | 9 | 0,7497 | 0,1656 | 5,1510 | 0,0274 |
| Übrige | 151 | 0,7497 | 0,0019 | 5,1501 | 0,0102 |

Die deutlichere Differenz bei den verbundenen Eingängen ist ein
möglicher Ansatz für das Lernen. Bei den Eingängen überschreitet der
Zuwachs die [früher verwendete Schwelle von zwei](refinement-event.md)
bei 10.240 von 10.240 passenden und keinem der 30.720 fremden Zeichen.
In der früheren Untersuchung verbesserte die binäre Reaktion bei der
Gewichtsanpassung das Ergebnis gegenüber der ungekürzten Spur nicht.
Der jetzige Befund misst eine Assoziation. Ob die fremden Antworten die
späteren Fehler verursachen, ist offen.

[Messdaten](refinement_probe) mit 40.960 Fensterpaaren, den vorhandenen
Kontakten vor und nach ihrer lokalen Abschwächung und allen ausgewählten
Quellen. 32,99 Sekunden summierte Prozesslaufzeit, maximal 18.160 KiB
RSS pro Prozess.

~~~sh
python3 -B research/token_ports/refinement_probe.py
python3 -B research/token_ports/refinement_probe.py --run /tmp/new-probe --jobs 4
~~~
