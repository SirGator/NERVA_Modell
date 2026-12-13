# H257 · Der richtige Buchstabe kam zwölfmal an zweiter Stelle

[Plan](H257.md) · [Gastlauf](https://github.com/SirGator/NERVA_Modell/blob/bc8eb3e645feef318363e1984586ef6b8487cbcf/research/intrinsic/edge_study.py) · [Auswertung](https://github.com/SirGator/NERVA_Modell/blob/19b827867f1665cd83b2f215da7b9c9d7923b998/research/intrinsic/edge_audit.py)

**Keine der zwölf Doppelaufgaben war gelöst.** Die eigene
Anzeige mit `ls` und Enter gelang jedes Mal. Auf die Frage
erschienen jedes Mal zwei Buchstaben am Prompt. Der erste
war sechsmal richtig, der zweite zwölfmal. Das erste Zeichen
blieb stehen. Die zweite Taste zählt daher weder als richtige
Gesamtlösung noch als eigenständige Korrektur.

## Was in Debian sichtbar war

A fordert das erste Zeichen des letzten Ordners, B das letzte
Zeichen des ersten Ordners. Die erste Spalte enthält die zwei
vom Labor vor jeder Prüfung in Thunar angelegten Ordner. Das
Labor wechselte nach der Anzeige den sichtbaren Auftrag in der
bereits geöffneten Aufgabe.txt. Alle Prüfungen starteten beim
selben H248-Lernstand mit dem [H254-Abruf](H254-results.md).

| Erster und letzter Ordner | A erwartet | A sichtbar | B erwartet | B sichtbar |
|---|---|---|---|---|
| Brinxx und Ymint | y | yy | x | xx |
| Brinxy und Ymint | y | yy | y | xy |
| Brinyy und Xmint | x | xx | y | yy |
| Brinyx und Xmint | x | xx | x | yx |
| Brinax und Ymint | y | hy | x | cx |
| Brinay und Xmint | x | hx | y | cy |

Die Auswertung prüft beide Zeichen anhand der einzeln
aufgenommenen Terminalbilder aus H136 einschließlich der
Cursorposition. Die sichtbaren Namensbestandteile wurden
gegen die älteren Aufnahmen von H248 und H249 geprüft.

## Wann die sechste Stelle zur Geltung kam

In vier Paaren unterschied sich im ersten Fragebild nur die
sechste Stelle des ersten Namens. Jeweils 82 Werte der gedämpften
Farbsumme änderten sich. Keine veränderte Binärstelle lag auf der
unverschobenen Maske. Auch die **vollständigen** Treffer und
Versätze der beweglichen Auslese waren im ersten Fragefenster
je Paar identisch. Bei B hätte das richtige erste Zeichen in
zwei Paaren wechseln müssen. Die tatsächliche erste Wahl blieb
jeweils gleich. Ein fester Leser allein dieser identischen
Treffer könnte beide Fragen eines solchen Paares nicht richtig
beantworten. Andere Wege des Beobachters sehen weitere Bildstellen.

Bei x oder y an Stelle fünf erkannte der Zusatzweg zuerst
eine vertraute Vorlage mit drei Versätzen null. Bei B ergab
sich der fünfte Buchstabe, auch wenn der sechste abwich.
Im nächsten Bild hatte sich der Cursor um eine Terminalzelle
bewegt. Die Gruppe mit 409 Stellen passte nun sowohl am
alten Ort zu einer Ruhevorlage als auch zehn Pixel weiter
rechts zu einer Buchstabenvorlage. In allen acht Fällen
war die Hemmung aktiv und es entstand genau ein Motorimpuls.
Die zweite Taste entsprach jeweils dem Vorschlag an der
verschobenen Position. Die [Gegenrechnung H258](H258.md)
untersucht, wie die Motorentscheidung ohne die bewegliche
Suche ausgefallen wäre.

Bei a an Stelle fünf gab es für das erste Fragebild keinen
Treffer im Zusatzweg. Das System tippte h bei A und c bei B.
Auch die Antwort zu A änderte sich, obwohl der dafür gefragte
letzte Ordner gleich blieb. Nach dem Anschlag erschien jeweils
eine einzelne passende Buchstabenvorlage bei zehn Pixeln
Versatz der 409er-Gruppe und kein Ruhekontakt aus diesem
Weg. Es folgten 42 bis 47 Motorimpulse im zweiten Fenster.

Die Positionsänderung des Cursors ist mit der Verschiebung
des Namensendes vereinbar. Für das gesamte System ist damit
kein Verständnis von „last“ und keine bewusste Fehlererkennung
nachgewiesen. Die erste und zweite Wahl trennen außerdem
unterschiedliche Vorgeschichten. [H259](H259.md) untersucht
nachträglich den Einfluss zusätzlicher Nachbarstellen.

## Wiederholung und Aufzeichnung

Der vollständige Nachlauf reproduzierte alle 204 neuronalen
Antworten sowie zwölf gespeicherte Endzustände. Die Aufnahme
enthält 3 232 Bilder in 323,2 Sekunden, davon 104 Wiederholungen.
Alle 204 Sensorbilder zeigten die richtige Aufgabe. Bei 947
geprüften Kamerabildern betrug der größte Helligkeitsfehler 9.
Die 60 eigenen Anschläge sind getrennt von der Einrichtung
und dem Wechsel des Auftrags protokolliert.

Ab research mit den privaten Vorgängern und eigenem Debian-Gast.

```sh
export OPENBLAS_NUM_THREADS=1
mkdir "$INTR/H257"
python -B -m intrinsic.edge_study "$INTR/H257" --guest "$GUEST"
python -B -m intrinsic.edge_audit "$INTR/H257"
```

| Privater Nachweis | SHA-256 |
|---|---|
| Versuch | `647db09668e7d7863ad6f1de2263f6b95cfc3dc30e107e60d3898312d759dae3` |
| Gastfilm | `1445e54f8f83270460596b0977dabe358320d30f8fa68579016da42e7ac975e7` |
| Messverlauf | `91d5d87c88fa4afcf7ebb022ea31faeac1f1fccbdbffccb2a7c80321556588f3` |
| Nachprüfung | `4ba05a6e3ba3fe837e7319141419c9bb3d6d6b9b188617f89939dcf1606e9023` |
