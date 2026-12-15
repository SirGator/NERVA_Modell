# LR-0082 · Festlegung vor den Messungen

Ausgangspunkt ist der Einbruch beim [Verketten von Reizpaaren](../link_learning/OVERLAP.md).
Für k = 4 gemeinsame Stellen bei X, Y, Z und W überstanden 20 bzw. 13
von je 72 Ketten alle Prüfungen. Die Reizgruppen behalten ihren
gemeinsamen Anteil. Keine Versuchsvariante gibt den Zellen Auskunft
über Zugehörigkeit, Verknüpfungen, Antwortgüte oder Auswertung.

## Hypothesen und primäre Prüfung

Wenn ein Kontakt häufig Anregung ohne anschließende zeitnahe Entladung
liefert, könnte ein lokaler Abbau seiner früheren Verstärkung die
Interferenz bei gemeinsam genutzten Stellen mindern. Deshalb auf jeder
plastischen erregenden Kante bei Ankunft unmittelbar vor der bisherigen
Paarregel höchstens 0,012 des Überhangs über dem Startgewicht 0,065
abziehen. Keine Anhebung niedriger Gewichte. Die Paarverstärkung
A+ beträgt 0,055. Bei 0,5 ms Abstand von Ankunft und Zielspike beträgt
die Änderung ab ausreichend großem Überhang ohne weitere Updates oder
Clipping ungefähr 0,055 exp(−0,5/3) − 0,012 = 0,0346, gegenüber 0,0313
bei A+ = 0,037. Dieser Unterschied verlangt Kontrollen.

Primär bei k = 4 und allen Stufen. Zwei disjunkte Serien mit 6 × 3
Sitzungen und je vier Zuordnungen. Gegen die ursprüngliche Paarregel,
gegen A+ = 0,055 ohne Abzug und gegen die separat an das Aktivitätsniveau
der neuen Regel angenäherte Paarregel je mindestens zehn Prozentpunkte
mehr strenge Erfolge und positive untere 95-%-Grenze der Differenz.
Gegen Einfrieren sowie ausgeglichene Durchmischung mit lokaler Regel
je mindestens 25 Prozentpunkte und positive Untergrenze. Das Kriterium
zum Aktivitätsvergleich unten muss ebenfalls erfüllt sein. Alle Bedingungen
in beiden Serien verlangen. Die Zahl der erfolgreichen Ketten allein
entscheidet keine der Fragen. Bei Fehlschlag einzelne Kontraste und
Störgrößen getrennt berichten. Keine kontrollierte Bestätigung durch
die vorgeschalteten kleinen Raster oder durch Auswahl anderer Stufen.

Gepaarter gekreuzter Bootstrap wie bei LR-0080, 4.000 Ziehungen mit
Seed 8209. Netzstarts und Eingangsbelegungen separat mit Zurücklegen
ziehen, Sitzungen über die vier Hinweise mitteln, Vergleichsarme
gemeinsam ziehen. Perzentilgrenzen 2,5 und 97,5 %. Bei nur drei
Belegungen sind die Intervalle grobe Unsicherheitsmaße.

## Aufbau und Eingriffe

[Referenzplan](../link_learning/PLAN.md), unveränderter Zufallsgraph,
256 feste Zellen, 64 Eingänge je Zelle, alle Laufzeiten 1,5 ms.
Alle Parameter, Zeiten und Eingangsladungen entsprechen dortigen
Werten, außer den hier benannten Eingriffen. Eine technische Brücke
wiederholt auf 80601/8601 die fünf LR-0080-Geometrien des lernenden
Arms einschließlich der damaligen Diagnosekopien und verlangt exakte
Ausgabehashes. Kein solcher Start fließt in neue Effekte ein.

X→Y, Y→Z und Z→W getrennt je 16 Durchgänge mit vier Zuordnungen.
32 ms je Fenster, Impulse nach 1 und 3 ms, zwei Leerfenster je Block
und acht abschließende. Insgesamt 206 fortgesetzte Fenster.
Lernfreie Probekopien wie bisher vor Erwerb, nach jedem Block und
nach Ruhe, ohne Sperren. Originalbelegung und Permutationen gemäß
LR-0080. Nur physische Impulse, Lernparameter und Kopiensteuerung
gelangen zum nativen Gewebe.

* Raster k = 0, 2, 4, 6, 8, 10, 12, 14, 16. Je k gemeinsam genutzte
  Stellen in den vier Gruppen einer Stufe, entweder nur bei X oder an
  allen vier Stufen. Bei k = 0 genau ein gemeinsamer Referenzlauf.
  Je Gruppe weiter 16 Impulse zu 1,6, gleiche physische Summe 25,6.
  Die letzten k Stellen jeder Gruppe kommen von der ersten der vier
  Alternativen. Stufen teilen untereinander keine Orte.
* Konstante acht exklusive Stellen pro Gruppe an allen Stufen über
  das gesamte Raster. Die k stabilen gemeinsamen Stellen aus den
  freien Positionen der ersten und dann der zweiten Alternative
  nehmen. Pro Reiz 8+k Adressen, jede mit Stärke 25,6/(8+k).
  k = 8 ist dieselbe Darstellung wie im ersten Raster bei k = 8.
  Die kleinere Ladung pro Stelle bleibt über der Einzelschwelle 1.
* Für die Brücke zu k = 4 zusätzlich konstante zwölf exklusive Stellen
  und 0, 2 oder 4 gemeinsame, gleichmäßig 25,6/(12+k) verteilen.
  Als zusätzliche Kontrolle zwölf feste exklusive und vier je
  Präsentation neu gezogene Stellen aus dem Rest derselben Stufe,
  jeweils 1,6. Zufallsfolge separat für Trainings- und Prüfkopien,
  jede Probe zieht vier Plätze unabhängig vom Ziel. In dieser
  Kontrolle zählen auch wechselnde Hintergrundorte nie zum Ziel.
* Referenz A+ = 0,037, neue Regel wie oben. Zusätzlich die vorhandene
  kurzfristige synaptische Depression an allen erregenden Kontakten
  mit voller Ausnutzung, 64 ms Erholung, ohne Bahnung, A+ = 0,037.
  Weitere Kontrolle nur Abzug ohne A+-Erhöhung. Einfrieren schaltet
  jede Gewichtsänderung aus. Durchmischung verschiebt den Nachfolger
  je Durchgang zyklisch durch alle vier Möglichkeiten, unveränderte
  Anzahl, Dosis und Reihenfolge der Ausgangsreize.

## Auslese und unidentifizierbare Fälle

Das primäre strenge Kriterium von LR-0080 bleibt unverändert. Nur
exklusive Zellkennungen zählen. Mindestens vier verschiedene Treffer
und strikter Vorsprung vor den anderen drei Alternativen nach exakt
einer, zwei und drei Laufzeiten. Direkte Antworten müssen vor dem
ersten Block fehlen, ab Erwerb bis zur letzten Kontrolle erhalten
sein und alle jeweils möglichen Folgen ab X stimmen. Sowohl beim
vollen Hinweis als auch beim Ausfall der ersten vier Stellen.
Leere und gleichauf liegende Antworten zählen als Fehlschlag.

Bei Überlappung aller Stufen und k > 12 fehlen die vier möglichen
eindeutigen Antwortstellen. Ab k = 12 lässt die feste Auslassung
keine exklusiven Hinweisstellen übrig. Dann erhalten alle vier
Alternativen eines Starts identische Hinweise, und eine deterministische
Antwort kann höchstens einer davon entsprechen. Bei k = 16 gilt dies
bereits vor Auslassung. Solche Grenzen und beobachtete Zahlen getrennt
kennzeichnen. Kein Aussortieren einzelner Zuordnungen.

Ergänzend dieselbe Prüfung mit mindestens einem Viertel der möglichen
exklusiven Zielzellen, aufgerundet und mindestens eine. Die ergänzende
Auslassung entfernt über die geordnete Liste gleichmäßig verteilte
Stellen ab Index 0, bei 16 Stellen also 0, 4, 8, 12. Jeweils ein
Viertel der Liste aufgerundet. Bei einem anderen Umfang skaliert
die Restladung je Ort auf 19,2 geteilt durch die verbleibende Anzahl.
Auch bei der primären Auslassung wird diese Summe beibehalten.
Beide Auslassungen sind Auswertungen auf getrennten Kopien. Für die
Standardgeometrie erfasst die ergänzende Prüfung bei k = 14 noch
eine exklusive Hinweisstelle. Damit ist das Kriterium leichter
und sein Erfolg separat zu interpretieren.

## Aktivität und Datenteilung

* Kalibrierung 82001–82003 × 8201–8202, alle Stufen. Aus sauberem
  isoliertem X nach Ruhe je Sitzung mittlere Anzahl aktiver Zellen
  in der Vereinigung der drei Antwortzeitpunkte, Stilleanteil
  (keine) und Anteil hoher Rekrutierung (mindestens 64 von 256).
  Alle Orte zählen unabhängig von Reizzugehörigkeit. Für jedes k
  A+ aus 0,021 / 0,029 / 0,037 / 0,045 / 0,055 / 0,067 / 0,080
  wählen, um der Referenz bei k = 0 nahezukommen. Zusätzlich bei
  k = 4 an die neue Regel angleichen. Minimieren der Summe der
  absoluten Abweichungen für Aktivitätsanteil, Stilleanteil und
  hohe Rekrutierung. Gleichstand zugunsten der Nähe zu 0,037 und
  dann des kleineren A+. Keine Zieltabelle oder Trefferquote im Fit.
  Auf neuen Daten gilt eine Annäherung nur bei Abweichung von jeweils
  höchstens 0,03 in allen drei Anteilen. Natürliche Arme separat.
  Auch der Spikeumfang des fortgesetzten Lernens wird berichtet.
* Screening 82101–82104 × 8211–8213. Raster nur X, alle und feste
  acht exklusive Stellen mit Referenz. An allen Stufen zusätzlich
  neue Regel und aktivitätskalibrierter Arm über alle neun k.
  Dazu die zwölf exklusiven Stellen und die Hintergrundkontrolle.
  Bei k = 4 im Standardaufbau außerdem alle gezielten Kontrollen.
  Keine Verwendung zur Auswahl für die nachstehenden Serien.
* Zwei weitere Serien 82201–82206 × 8221–8223 und 82301–82306 ×
  8231–8233. Bei k = 4 auf allen Stufen Referenz, neue Regel,
  höheres A+ allein, Abzug allein, Aktivitätskontrolle der neuen
  Regel, kurzfristige Depression, eingefrorene Gewichte und
  Durchmischung mit neuer Regel. Außerdem Referenz bei k = 0, nur X
  mit k = 4, bei zwölf exklusiven Stellen mit Umverteilung auf
  dieselben zwölf oder mit wechselndem Hintergrund und bei k = 8
  auf allen Stufen sowohl Referenz als auch neue Regel.
