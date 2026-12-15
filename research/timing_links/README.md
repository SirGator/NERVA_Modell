# LR-0083 · Was bei zeitlicher Streuung verloren geht

Beim Abruf unter veränderten Zeiten kann eine Kette allein wegen
der gewählten Uhr unsichtbar werden. Beim **Lernen** zeitlich
gestreuter Reizpaare sinkt der Erwerb auch mit einer toleranteren Uhr.
Beide Effekte lassen sich hier trennen. Die Kombination aus gestreuter
Leitung, Eingangszeiten und Hintergrund verfehlt das vorab gesetzte
Kriterium in beiden Serien.

## Bezug und Messung

Der [Rust-Versuch](../examples/timing_links.rs) nutzt dieselben gerichteten
Kontaktlisten wie [LR-0080](../link_learning/README.md), 256 Zellen und
16 384 Kontakte. Das unveränderte LR-0080-Programm erzeugt die Quellenlisten. Ein eigener
Zufallsstrom variiert ausschließlich die Leitungszeiten. Rust bekommt
Zeitpunkte und Zelladressen, die Eingriffsliste einer Diagnosekopie sowie
die Lernkonfiguration. Ziele, Gruppen und Bewertungsfenster bleiben im
externen Versuch. Die Paarregel, Refraktärzeit, Schwellen, Zeitschritte
und Pulsstärke entsprechen LR-0080. Für die optionale Leitungsanpassung
kommt die lokale AESM-Regel ohne Budget oder Wachstum hinzu.

Von 640 Sitzungen sind 64 historische Lernläufe. Bei allen 64 stimmen
der SHA-256-Digest des kanonischen Eingabeobjekts und der vollständige
Ausgabedigest einschließlich Spikes und Gewichtsänderungen mit LR-0080
überein. Alle 256 alten Einzelbewertungen sind identisch. Punktgenau
und im breiteren Fenster ergeben sich jeweils 76/128 und 90/128
strenge Erfolge. Auch der AESM-Vergleich mit deaktivierter Zeitregel
liefert in allen zwölf Paaren dieselbe Ausgabe wie der direkte Simulator
mit derselben festen Streuung.

Die neuen Reihen kreuzen je vier Netzstarts mit drei Belegungen. Die
vier Fälle einer Sitzung teilen sich Netz, Belegung und Lernverlauf.
Intervalle resampeln Netzstarts und Belegungen getrennt mit 4000
gepaarten Ziehungen. Die geringe Anzahl unabhängiger Stufen begrenzt
die Aussagekraft. Der [Versuchsplan](PLAN.md) trennt primäre Prüfungen,
Einzelfaktoren und den kleineren Zusatzversuch.

* Ein Vollreiz stimuliert 16 Zellen. Die Ausfallprobe lässt vier davon
  weg und hält die verbleibenden Impulszeiten inklusive Störpulsen fest.
* Nur Zweierfolgen X→Y, Y→Z, Z→W werden nacheinander gelernt. Isolierte
  Hinweise prüfen die Antworten auf zustandsgleichen Kopien ohne Lernen.
  Zwei leere 32-ms-Fenster schließen jeden Lernblock ab. Nach dem dritten
  folgen zusätzlich 256 ms Ruhe.
* Pro Stufe gewinnt nur eine eindeutige Gruppe mit mindestens vier
  verschiedenen aktiven Zellen. Die Punktmessung prüft exakt bei 2500,
  4000 und 5500 µs ab Fensterbeginn. Die zweite Messung zählt dieselben
  Spikes in disjunkten Intervallen von ±700 µs um diese Punkte.
* **Streng** bezeichnet `strict_prior` aus LR-0080. Vor Beginn und direkt
  vor dem Erwerb muss jede direkte Zuordnung fehlen. Danach müssen alle
  jeweils erworbenen direkten Zuordnungen und die gesamte bisherige
  Kette in jeder Prüfung einschließlich der Ruheprobe stimmen. Beides
  gilt zugleich bei Vollreiz und Ausfall. Stille, Gleichstände und
  fehlgeschlagene Fälle bleiben im Nenner.

## Ergebnisse auf frischen Starts

Jede Tabellenzelle zeigt Fallzahlen für Serie 1 und Serie 2, jeweils
von 48. Die Endspalten zählen nur die vollständige Kette nach Ruhe bei
breiter Auslese. Sie lassen den früheren Lernverlauf außer Betracht.

| Geänderter Faktor | Streng punktgenau | Streng ±700 µs | Ende voll | Ende mit Ausfall |
|---|---:|---:|---:|---:|
| Basis | 28 / 31 | 28 / 31 | 39 / 38 | 29 / 32 |
| Leitung ±100 µs | 0 / 0 | 9 / 14 | 27 / 30 | 12 / 14 |
| Leitung ±300 µs | 0 / 0 | 9 / 12 | 24 / 30 | 9 / 14 |
| Paarabstand 1200 µs | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| Paarabstand 1700 µs | 39 / 42 | 39 / 42 | 42 / 45 | 39 / 43 |
| Paarabstand 2800 µs | 7 / 9 | 7 / 9 | 16 / 24 | 7 / 10 |
| Paarabstand 4000 µs | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| ±200 µs nur im Training | 9 / 13 | 9 / 13 | 30 / 31 | 11 / 13 |
| ±200 µs nur beim Test | 0 / 0 | 27 / 26 | 39 / 39 | 29 / 27 |
| ±200 µs in beiden | 0 / 0 | 7 / 9 | 27 / 31 | 10 / 10 |
| Vier Pulslagen über 900 µs | 0 / 0 | 1 / 0 | 6 / 7 | 1 / 1 |
| Acht Lernwiederholungen | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| Vier Hintergrundpulse | 25 / 28 | 25 / 28 | 37 / 39 | 29 / 34 |
| Kombination | 0 / 0 | 7 / 10 | 26 / 32 | 8 / 12 |

**Basis.** Beide Auslesen bestehen alle vorab festgelegten Gates.
Gegenüber den drei Kontrollen ohne Lernen, mit ausbalanciert
umgeordneten Reizpartnern und mit aufgelöster mittlerer Bindung
beträgt der Vorteil 58,3 und 64,6 Prozentpunkte. Alle drei Kontrollen
erreichen in beiden Reihen null strenge Erfolge. Die 95-%-Intervalle
der Differenzen reichen von 33,3 bis 79,2 und von 37,5 bis 91,7 Punkten.
Nach gezieltem Tausch der mittleren Zuordnung passen 40 und 42 volle
Endketten zur neuen, keine zur alten Zuordnung.

**Kombination.** ±100 µs Leitungsstreuung, ±150 µs Eingangsversatz in
beiden Phasen und zwei Hintergrundpulse zusammen reduzieren den strengen
Erfolg auch im breiten Fenster gegenüber der Basis jeweils um 43,75 Punkte
(95-%-Intervalle der Differenz −62,5 bis −20,8 und −62,5 bis −25).
Die erforderlichen 12/48 werden zweimal verfehlt. Vor dem dritten
Lernblock halten noch 20 bzw. 24 Fälle beide Bindungen streng, direkt
danach die ganze Kette 8 bzw. 11, nach Ruhe 7 bzw. 10. Kein strenger
Treffer in den drei Negativkontrollen. Beim Tausch stimmen 25 und 33
volle Endketten mit der neuen, keine mit der ursprünglichen Zuordnung.
Die Leerkontrollen ergeben keine eindeutige erste Y-Wahl.

**Pfadprüfung.** Gezielte Stummschaltung der Ausgänge der passenden
Y-Gruppe senkt den vollen Enderfolg in der Kombination gegenüber der
Scheinsperre von 26 und 32 auf jeweils null. Das erste Zeitfenster bleibt
in allen Fällen unverändert. Kontakte, Polaritäten und Gewichtsmasse
sind in der Summe über alle vier Fälle gleich. Allerdings entladen sich
die betroffenen Quellen bei der gezielten Sperre 502 und 507 Mal, bei der
Scheinsperre nur 12 und 4 Mal. Einzelne Sperren sind damit weder auf
Quellaktivität noch auf Kontaktzahl abgeglichen. Der Befund stützt eine
Abhängigkeit von diesen Ausgängen. Ob weitere gleichwertige Wege bestehen,
bleibt offen.

**Lernen und Abruf.** Bei reinem Testjitter sind alle regulären
Trainingsereignisse und Endgewichte gehasht identisch zur Basis. Der
Wechsel der Auslese gewinnt 27 und 26 strenge Fälle zurück. Dagegen
bleiben bei reinem Trainingsjitter gegenüber der Basis 39,6 bzw. 37,5
Punkte Verlust (95-%-Intervalle −62,5 bis −20,8 und −62,5 bis −18,75).
Die Folgen des zeitlich veränderten Lernens sind somit auch unter exakt
getakteten Proben messbar.

**Abstand.** Bei 1700 µs beträgt der beobachtete Vorteil gegenüber
2000 µs jeweils 22,9 Punkte. Die Intervalle reichen von 10,4 bis 37,5
und von 0 bis 45,9 Punkten. Ein eintreffendes Signal auf einem direkten
Kontakt liegt dann 200 statt 500 µs vor dem zweiten externen Puls.
Das passt zu einer stärkeren Paaränderung. Der Befund identifiziert
weder ein Optimum noch die Ursache für jede einzelne Änderung im
rekurrenten Graphen.

## Zusatzprüfung zur lokalen Laufzeitänderung

Die ersten drei Netzstarts und zwei Belegungen je Serie ergeben 24
Fälle pro Arm. Mit anfänglich ±300 µs Streuung erreicht das Gewebe
bei festen Leitungen und Paar-STDP im breiten Fenster 7 bzw. 6 strenge
Treffer. Bei zusätzlicher lokaler Zeitanpassung sind es 0 bzw. 1. Mit
Zeitanpassung allein oder mit beiden Regeln bei umgeordnetem Training
ergeben sich jeweils null. Die Regel verfehlt das vorgesehene Kriterium.
Insgesamt werden 39 732 und 38 888 lokale Schritte im kombinierten
Lernarm gezählt. Über beide Serien verlängern sich netto 7166 Kontakte,
279 verkürzen sich. Das sind Kontaktbeobachtungen über Sitzungen hinweg.

Die [nachträgliche Diagnose](results/diagnosis.csv) untersucht bei
verfehlter Endkette die erste fehlerhafte Stufe. Bei den 46 Fehlern
der adaptiven vollen Endprobe ist 43 Mal erst W betroffen. In 37 Fällen
erreichen mindestens vier Zellen der erwarteten Gruppe irgendwann im
32-ms-Verlauf eine Entladung, aber weniger als vier im erwarteten
Zeitfenster. Bei der Kombination ohne adaptive Leitung fehlen dagegen
in 36 von 38 Fehlschlägen schon über das ganze Fenster vier
unterschiedliche Zielzellen. Zeitliche Verschiebung und zu schwache
Rekrutierung sind hier unterscheidbar. Die nachträgliche Zählung selbst
erfüllt kein Erfolgskriterium.

## Folgetest mit neuen Graphen und Belegungen

Nach der ersten Diagnose wurde in [PHASE.md](PHASE.md) **vor den neuen
Starts** ein zweiter Takt festgelegt. Die lokale Regel verschiebt frühe
Ankünfte in Richtung eines späteren Post-Spikes und erlaubt höchstens
1800 µs pro Kontakt. Das zusätzliche Raster prüft daher bei 2800, 4600
und 6400 µs, jeweils wieder mit ±700 µs. Beide Raster lesen für jeden Arm
genau dieselben gespeicherten Spikefolgen. Zwei Serien mit je drei
Netzstarts und zwei Belegungen ergeben jeweils 24 Fälle je Arm.

| Bedingung | Streng bei 1500 µs je Stufe | Streng bei 1800 µs je Stufe |
|---|---:|---:|
| Feste Streuung ±300, Paar-STDP | 5 / 3 | 2 / 1 |
| Gleiche Anfangsstreuung, lokale Zeitanpassung und Paar-STDP | 2 / 0 | 16 / 12 |
| Nur lokale Zeitanpassung | 0 / 0 | 0 / 0 |
| Beide Regeln, umgeordnete Paarung | 0 / 0 | 0 / 0 |

**Die Rasterabhängigkeit bestätigt sich in beiden Serien.** Bei adaptiver
Leitung steigt der strenge Erfolg um 58,3 Punkte (95-%-Intervall 33,3
bis 91,7) und 50,0 Punkte (25,0 bis 91,7). Abzüglich des Rastereffektes
bei fest gestreuter Leitung beträgt der Unterschied 70,8 Punkte
(33,3 bis 116,7) und 58,3 Punkte (25,0 bis 116,7). Die Differenz zweier
Differenzen kann über 100 Punkte liegen. Mit späterem Raster erreicht
der adaptive Arm nach Ruhe 20 und 19 volle Ketten. Bei gezielter
Y-Sperre fallen beide Zähler auf null, bei Scheinsperre bleiben sie
unverändert. Die erste Maske bleibt in allen 48 Fällen identisch.

Diese Messung zeigt, dass sich bei aktiver Leitungsanpassung die zeitliche
Lage der auslesbaren Antworten verändert. Das zusätzliche Raster ist ein
explizit vorgegebener externer Beobachter. Die ursprüngliche negative
Prüfung bleibt bestehen. Eine interne Wahl des passenden Takts und ein
Vorteil gegenüber einer **von Beginn an** einheitlich auf 1800 µs
gesetzten Leitung sind offen. Ein folgender Vergleich sollte eine feste
1800-µs-Leitung, dieselbe Verteilung der erlernten Leitungszeiten mit
lokal vertauschten Kontakten und die intakte Anpassung bei unverändertem
Gewichtsstand vergleichen. Das würde einen gemeinsamen Zeitversatz von
einer spezifischen Zuordnung der Verzögerungen zu Pfaden abgrenzen.

**Der Abstandsvorteil bei 1700 µs ließ sich dagegen nicht bestätigen.**
Im separaten Vergleich bei einheitlich 1500 µs Leitung und punktgenauer
Messung erreichen die neuen Reihen 20 statt 19 bzw. 19 statt 14 Erfolge
von 24. Die Vorteile von 4,2 (0 bis 16,7) und 20,8 (0 bis 58,3) Punkten
verfehlen das Kriterium. Beide unteren Intervallgrenzen sind null, die
erste Differenz bleibt auch unter zehn Punkten.

## Gültigkeit und Reproduktion

Die beobachteten Ketten entstehen in einem kurz trainierten, disjunkten
Reizcode mit externer Wahl der Gruppen, des Beginns und der Zeitfenster.
Direkte Stimulation garantiert kräftigen Anfangsantrieb. Die Reizdauer
variiert als Spanne von 16 Einzelimpulsen. Sie entspricht keinem
analogen Dauerstrom. Der Ausfall betrifft vier vorab festgelegte
Adressen, der Hintergrund wenige unabhängige Pulse. Separate
Überlappungsversuche, unbekannte Bildinhalte, längerfristiger Erhalt und
die autonome Wahl eines Taktes erfordern eigene Prüfungen. Die
Paarabstände sind Umgebungsbedingungen. Kein Ergebnis legt eine
allgemeine optimale Leitungszeit oder ein neuronales Zielsignal fest.

Aus dem Ordner `NERVA_Modell/research` mit den vorhandenen Cargo-
Abhängigkeiten, Python und NumPy. Die beiden Skripte erstellen jeweils
ein temporäres Verzeichnis. Ein zusätzlicher Pfad zu einem neuen Ordner
behält die Rohdaten. Die Skripte laufen nacheinander.

```bash
PYTHON=python3 WORKERS=6 bash timing_links/verify.sh
PYTHON=python3 WORKERS=6 bash timing_links/verify_phase.sh
python3 -m timing_links.audit
```

Der [unabhängige Nachzähler](audit.py) benötigt nur die Standardbibliothek
und die archivierten Spikezeiten. Er rekonstruiert Gruppen, Sollpfade,
Zeitmasken und `strict_prior` sowie eine Vergleichszählung bei Konkurrenz
aller 16 Gruppen. Die strenge Entscheidung bleibt in allen 640 und
72 Sitzungen bei dieser Erweiterung identisch. Die voll simulierten
Vergleiche prüfen zusätzlich
kanonische Digests der Rohantwort jeder Sitzung, Fenster, Proben,
Einzelfälle, Punktschätzer, Intervalle und vorab gesetzte Kriterien.
Ressourcenverbrauch, Rechnerdaten und Buildinformationen sind
laufabhängig und vom Gleichheitsvergleich ausgenommen.

Die [Hauptdaten](results) enthalten 640 Sitzungen, 131 840
Trainings- und Ruhefenster sowie 85 120 Diagnoseproben. Jedes
Trainingsfenster dauert 32 ms, jede Sitzung 6,592 s simulierte Zeit
zuzüglich diagnostischer Kopien. Die nativen Sitzungsprozesse
beanspruchten summiert rund 1181 CPU-Sekunden. Die maximale gemessene
Speicherspitze eines Einzelprozesses betrug 48 400 KiB. Darin fehlen
Python-Analyse, Pilot, Quellenaufbau und Wiederholungen.

| Datei | Inhalt und Einheit |
|---|---|
| `manifest.json.gz`, `pilot.json` | Jobs, Ausgangscommits, Quelldigests des Simulationslaufs, Binärdigests und getrennte technische Probe |
| `runs.csv.gz` | Eine Zeile pro Sitzung, Prüfsummen für Aufgabe, Graph, Training, Gewichte, Leitung und vollständige Ausgabe, Kontaktänderungen und Laufzeiten in µs |
| `windows.csv.gz` | Fensterbeginn in µs, Eingänge, Entladungen, Ankünfte, Gewichts- und Delay-Schritte |
| `probes.csv.gz` | Spikezeiten als `µs:Zellnummer` ab Fensterbeginn, eindeutige Zellmasken in Hexadezimalform, unterbrochene Kontakte, Polarität, Gewicht und Quellaktivität |
| `cases.csv.gz` | Zeitraster, Sollpfade, einzelne Direkt- und Kettenantworten und strenger Erwerb pro Fall |
| `resources.csv.gz` | CPU- und Wanduhrzeit in µs, Spitzenbedarf in KiB je nativem Prozess |
| `summary.csv`, `effects.csv`, `gates.json` | Zähler mit Nennern, gekreuzte Intervalle auf der Anteilsskala, einzelne Kriterien |
| `cuts.csv`, `diagnosis.csv` | Summen über Pfadkontrollen und erster Fehler je Endkette in der Hauptreihe |

Die Spalten für Training und Intervention wiederholen sich bei
verschiedenen Auslesen. Sie beschreiben dieselbe Sitzung. Die getrennte
[Zusatzreihe](results/phase) verwendet eigene Starts und Ausgaben.
