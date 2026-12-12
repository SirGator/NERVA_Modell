# H158 · Die Vorlage überdeckt die Wirkung des ersten Bilds

[Plan](H158.md) · [Berechnung](context_lag.py) · [Lean](https://github.com/SirGator/NERVA_Math/blob/e7aa24105e854593fa176cbdfd119f68f324db11/research/validation/CheckContextLag.lean) · [Gastprüfung und Wiederholung](H159-results.md)

Die ersten vier Prüfungen des passenden Zweigs von
[H156](H156-results.md) lieferten den Hinweis für diese
explorative Nachrechnung. Die Zelle, die für die Vorlage
zuständig ist, erhielt beim Gegenauftrag zunächst einen
negativen Strom. Als der Buchstabe erschien, änderte sich
das Vorzeichen. Damit klang die Ladung bei beiden Aufträgen
langsam ab. Der Abstand der beiden Ströme allein entscheidet
also nicht über die Wirkung auf den Motor.

| Vorlage | Auftrag | Vorher | Mit Vorlage | Änderung |
|---|---|---:|---:|---:|
| w | Kopie | 1 540 746 016 | 5 491 880 992 | 3 951 134 976 |
| w | Stille | −3 861 434 336 | 338 750 752 | 4 200 185 088 |
| x | Kopie | 1 527 793 392 | 5 317 875 696 | 3 790 082 304 |
| x | Stille | −3 631 453 584 | 453 225 072 | 4 084 678 656 |

## Was folgt mathematisch?

Für den festen lokalen Koeffizientenvektor C nach n Bildern
ist die Änderung beim Wechsel des Eingangs von x zu y exakt
n mal das Skalarprodukt von C und y − x. Die Abklingrate
pro 10 ms ist 56/64 bei negativem Strom und sonst 63/64.
Wenn ein gemeinsamer positiver Beitrag die negative Seite
mindestens auf null hebt, verschwindet die Trennung der Raten.

In **keinem der 30 Paare** war der Beitrag der Vorlage exakt
gleich. Der Spezialfall eines gemeinsamen Beitrags kann also
hier nicht als Beweis dienen. Der Lean-Satz `vorher` erfordert
nur verschiedene Seiten der Grenze im vorigen Bild. Bei einer
um ein Bild verzögerten Ablesung gelten diese beiden Raten im
Vorlagenfenster. Eine Aufhebung der Trennung kann entsprechend
später eintreten. Ohne Ladung oder neue Impulse können selbst
unterschiedliche Raten dieselbe Motorwirkung haben. Lean prüft
auch die Rechnung für die beiden Gegenaufträge. Die gemessenen
Eingangswerte bleiben empirische Angaben.

## Prognose für die erste freie Wahl

Wir nutzten die gespeicherten Motorzustände und die gemessenen
Ankünfte und Impulse bis zur ersten freien Wahl. Das Original
traf alle 60 ersten Wahlen. Für die verzögerte Ablesung an allen
29 Zellen folgten aufeinander das letzte Unterrichtsbild, die
Vorschau und die noch sichtbare Vorlage. Der aktuelle Eingang
zu den übrigen Zellen blieb erhalten. Eine zusätzliche Kontrolle
tauschte allein im zweiten Fenster das Kontextbild gegen die
Vorschau aus. Sie ergab dieselben 60 ersten freien Wahlen wie
die durchgehende Verzögerung.

| Vorführung | Vorzeichenwechsel im Original von Vorschau zu Vorlage | Andere erste Wahl bei Verzögerung | Passende Paare | Umgekehrte Paare |
|---|---:|---:|---:|---:|
| Passend | 6/20 | 6/20 | 6/10 | 0/10 |
| Umgekehrt | 12/20 | 12/20 | 0/10 | 4/10 |
| Gemischt | 12/20 | 12/20 | 0/10 | 0/10 |

Bei passender Vorführung lagen die prognostizierten Erfolge bei
vertrautem Text, Einzug und Kindly. Nach umgekehrter Vorführung
lagen die vertauschten Antworten beim vertrauten Text und Kindly.
Bei kleiner Schrift sollte jede Gruppe schweigen. Beim neuen
Satzbau sollte keine Gruppe unterscheiden. Diese Auswertung
beantwortet weder die drei folgenden Wahlen noch die Frage, was
auf dem Gast tatsächlich erscheint.

Die Rechnung war vor der Anlage des [H159](H159.md)-Protokolls
gespeichert. Dieses enthält die SHA-256 der gesamten Prognose
`b8d023c063de6a7013c80180f75f59927c59e2ec6bf52fe7f352938fe4b12666`.
Es handelt sich um eine Vorhersage auf bereits bekannten
Aufgaben und Zuständen.
