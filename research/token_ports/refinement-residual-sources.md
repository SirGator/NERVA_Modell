# Welche hemmenden Quellen sind nach der ergänzenden Auswahl wichtig?

Auf weiteren 20 Graphen gelingt die Benennung bei allen vier Zuordnungen
für **776 von 960 Bildern**. Nach Ersetzen der neu gewählten hemmenden
Quellen durch Zellen mit ähnlicher mittlerer Aktivität sind es im Mittel
588,5. Die Ausgangszuordnung gewinnt bei der Punktzahl auf allen 20
Grundgraphen. Empfänger, Quellvorzeichen und Gewichte bleiben gleich.

Die [Auswahl ergänzender Kontakte](refinement-residual.md) verwendet jetzt
für beide Modelle dieselbe [Methode im Framework](https://github.com/SirGator/NERVA/blob/7bb5700/src/development/complementary.rs).
Auf den 30 ursprünglichen Entwicklungs- und Prüfgraphen reproduziert
sie beide Kontakt- und beide Ergebnisarchive einschließlich der
Reihenfolge der Kontakte und Endgewichte bytegenau. Die Laufzeiten
ändern sich. Diese Wiederholung lieferte 716 von 960 vollständig
gelösten Bildern auf den ursprünglichen Prüfgraphen. Die folgende
Tabelle betrifft ausschließlich die neuen Graphen 15541 bis 15560.

## Eingriffe nach der Übung

Das [Protokoll](refinement-residual-sources-protocol.md) legt die
Ersetzung nach ähnlicher Aktivität als Hauptvergleich fest. An jedem
Empfänger ziehen wir ohne Zurücklegen eine der fünf noch zulässigen
hemmenden Quellen mit dem ähnlichsten durchschnittlichen Zuwachs der
Spike-Spur während der 256 Übungsbilder. Die Gewichte werden in
absteigender Reihenfolge zugeordnet. Jede Zeile mit Ersatz oder
Vertauschung mittelt über vier Ziehungen. Die übrigen Zeilen verwenden
je eine Kopie des trainierten Graphen. Ein Punkt wird bei vier richtigen
Benennungen vergeben, ein Punkt bei vier Fehlern abgezogen.

| Eingriff | Punkte | Vollständig / 960 | Einzeln / 3.840 | Stumme Ziele | Zusätzliche aktive Ausgänge |
|---|---:|---:|---:|---:|---:|
| Unverändert | 775 | 776 | 3.612 | 177 | 85 |
| Neue I durch ähnlich aktive I ersetzt | 566,5 | 588,5 | 3.188,25 | 605,25 | 89,25 |
| Neue I zufällig ersetzt | 676,75 | 682,25 | 3.442,75 | 321,25 | 133 |
| I nur an Eingängen ersetzt | 756 | 758,5 | 3.576 | 206 | 95,25 |
| I nur an Ausgängen ersetzt | 700,25 | 703 | 3.496,75 | 275,5 | 121,75 |
| Neue I-Gewichte je Empfänger vertauscht | 775 | 776 | 3.612 | 176,25 | 86,5 |
| Neue I gesperrt | 724 | 725 | 3.545 | 153 | 234 |
| I nur an Eingängen gesperrt | 777 | 778 | 3.615 | 160 | 107 |
| I nur an Ausgängen gesperrt | 734 | 735 | 3.555 | 171 | 184 |
| Neue E gesperrt | −960 | 0 | 0 | 3.840 | 0 |
| Neue E zufällig ersetzt | −957,5 | 0 | 2,5 | 3.837,5 | 1,5 |

Der primäre Vorteil von 208,5 Punkten mit 20 positiven Graphen und
mehr Einzelantworten erreicht die vorgegebene Schwelle. Auch die
Qualitätsgrenze von 672 Bildern ist erreicht. Die Sperre der neuen
hemmenden Kontakte kostet im Mittel 51 Punkte, aber nur 13 Graphen
verlieren. Die Wirksamkeit einer bestimmten Quelle und der Gesamteffekt
der Hemmung sind unterschiedliche Fragen. Die gleiche Gesamtsumme
bei vertauschten Gewichten bedeutet keine Gleichheit aller Entscheidungen.

## Warum ähnliches Aktivitätsniveau schaden kann

Bei 9.728 Ersetzungen sinkt die mittlere absolute Aktivitätsdifferenz
von 0,470 bei rein zufälliger Wahl auf 0,039. Die ungewichtete mittlere
Aktivität der Originale ist 0,752, die der Ersatzquellen 0,354 bei
Zufall und 0,732 beim Abgleich. Der Abgleich entfernt also viele sehr
schwache Alternativen. Trotz ähnlicher mittlerer Aktivität verstummen
die Ziele wesentlich häufiger. Das ist mit einer Wirkung der zeitlichen
oder bildspezifischen Abstimmung vereinbar. Der Versuch trennt diese
Erklärungen noch nicht. Ersatzsynapsen starten in Ruhe. Rückkopplungen
und abweichende synaptische Vorgeschichten bleiben mögliche Einflüsse.
Die [frühere Ersetzung](refinement-sources.md) verwendete andere
Bilder, Quellwahl, Übungsdauer und Graphen.

## Reproduktion

[Messungen einschließlich Kandidaten, Gewichten und Ausgaben](refinement_residual_sources).
Der Prüfer rekonstruiert die Ersatzziehungen, kontrolliert die Gewichte
und wertet die Spuren der Testbilder aus. Die 20 neuen Prozesse
benötigten zusammen 353,64 Sekunden Laufzeit, höchstens 19.956 KiB
RSS je Prozess. Der erneute Lauf der früheren Studie mit der gemeinsamen
Methode benötigte für die Prüfung zusammen 447,90 Sekunden, höchstens
54.284 KiB RSS je Prozess.

~~~sh
python3 -B research/token_ports/refinement_sources.py --residual
python3 -B research/token_ports/refinement_sources.py --residual --run /tmp/new-i-sources
~~~
