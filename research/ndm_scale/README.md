# LR-0086 · Wo geht das Signal bei wachsendem N verloren?

Der native Kurzversuch erreichte alle fünf Stufen bis zu **65.536 Zellen
und 4.193.968 Synapsen**. Die direkte optische Anregung blieb im
Hauptdesign auf allen Stufen erhalten. Ab 16.384 Zellen antwortete in
zwei getrennten Serien bei den optischen Proben keine innere Zelle mehr
nach dieser ersten Entladung. Der Motorantrieb blieb aktiv. Das
untersuchte Problem entsteht hier bereits auf dem ersten synaptischen
Weg nach der Sensorik.

Diese Messung betrifft die stationäre Variante `static` des NDM-0 in
einer synthetischen Umgebung. Die Probe dauert nach einer Sekunde
geschlossener Rückkopplung weitere 1,4 Sekunden. Die große Stufe
belegt weder eine einsetzbare Desktop-Steuerung noch den tragfähigen
Dauerbetrieb des vollständigen Modells mit struktureller Entwicklung.

## Was tatsächlich verglichen wurde

[Hauptplan](PLAN.md) und [Zusatzplan](ROBUSTNESS.md) wurden jeweils vor
ihren Läufen festgelegt. Die Zusatzserie folgt auf die Auswertung der
ersten Starts. Im Hauptpfad hat jedes der B = N − 14 inneren Ziele 64
verschiedene innere Quellzellen. Der Anteil der möglichen Eingänge
sinkt deshalb von 26,56 % auf 0,098 %. Weitere 448 Kontakte enden an den
sieben Motoren, 112 beginnen an den sieben Kopiezellen. Beide Zahlen
bleiben gleich. Die 3D-Orte sind fest, über einem normierten
16 × 16-Raster kommen weitere Tiefen hinzu. Das Netz bei größerem N
wird für denselben Seed neu gezogen. Die früheren Kanten bleiben beim
Größenwechsel nicht als Teilgraph erhalten.

Der [Rust-Host](../examples/ndm_scale.rs) verwendet `GraphBuilder`,
`Simulation<PairStdp>`, `BudgetSide` und die
[NDM-0-Transduktion](../examples/ndm0/senses.rs). Innere Kontakte haben
1 ms Laufzeit, ein planares Anfangsprofil zwischen 0,024 und 0,394 und
räumliche Dämpfungslänge 5. Die Paarregel für erregende Kontakte hat
750 µs Fenster und die Gewichtsobergrenze 0,44. Damit kann in diesem
Versuch keine weit über das Fenster hinausreichende Kopplung aus einer
einzelnen Paarung erklärt werden.

Die Budgets stützen sich auf die anfänglichen lokalen Gewichtssummen.
Für den plastischen Anteil gelten ausgehend der Faktor 1,5 + 0,30 y
und eingehend 1,10 + 0,30 y bei normiertem y. Der feste Anteil wird
voll übernommen. Alle 200 ms wird zuerst der Ausgang und anschließend
der Eingang geprüft. Nur Zellen an geänderten Kanten müssen neu geprüft
werden, da beide Projektionen ausschließlich reduzieren und zwischen
den Prüfungen nur die Paarregel erhöhen kann. Die Obergrenzen wachsen
hier mit der Ausgangsverschaltung. Dieselbe Regel bedeutet also kein
gleiches absolutes Gewichtsbudget bei verschiedenen Graden.

Eine Ausgabe im 100-ms-Takt schaltet beim nächsten Takt die zugehörige
Kachel. Die letzte zeitlich eindeutige Motorentladung bestimmt die
Ausgabe. Bei gleichzeitigen letzten Impulsen oder Stille wird gewartet.
Die Kopie trifft 2 ms vor der optischen Änderung ein, funktioniert über
zufällig gewählte Zielkontakte und erhält keine Information über die
zugehörigen Pixel. Die zehn Takte enthalten höchstens neun beobachtete
Folgen. Die letzte Ausgabe wird vor dem Eintritt in die Prüffolge nicht
mehr ausgeführt. Die Prüffolge schaltet Lernen und Aktionen ab, lässt
den Antrieb und den bisherigen Zustand weiterlaufen und spielt sieben
vollständige und sieben um vier von 16 Stellen verkürzte Kacheln gegen
Schwarz ein. Diese serielle Prüfung kann Nachwirkungen enthalten.

## Messbefund bei konstantem Grad und Volumen

Je Reihe zwei Netzseeds gekreuzt mit zwei sensorischen Belegungen.
Vier Verläufe ergeben pro Größe 56 Proben und 28 Zuordnungen. Die
Kreuzungen teilen jeweils einen der Faktoren. Die Zahlen rechts zeigen
Wiederholbarkeit an weiteren Starts, keine Konfidenzintervalle für
unabhängige Bilder. Jeder Eintrag `erste / zweite` trennt Hauptserie
und Zusatzserie.

| N | Kanten | Innere Spikes bei +1 ms | Stille von 56 | Korrekt von 28 |
|---:|---:|---:|---:|---:|
| 256 | 16.048 | 72 / 60 | 13 / 20 | 11 / 9 |
| 1.024 | 65.200 | 11 / 7 | 46 / 49 | 3 / 1 |
| 4.096 | 261.808 | 1 / 2 | 55 / 54 | 0 / 0 |
| 16.384 | 1.048.240 | 0 / 0 | 56 / 56 | 0 / 0 |
| 65.536 | 4.193.968 | 0 / 0 | 56 / 56 | 0 / 0 |

In jeder Zeile und Serie gab es unmittelbar 784 innere Spikes, genau
4 × 7 × (16 + 12). Die anschließende Ähnlichkeitsprobe vergleicht
je Teilansicht die Zellmenge bei +1 ms per Jaccard mit den sieben
vollständigen Antworten derselben Sitzung. Nur ein positiver eindeutiger
Treffer zählt. Stille ist ein Misserfolg. Bei 256 Zellen wurden in der
ersten Serie sechs bis sieben verschiedene vollständige Antwortcodes
gemessen. Bei 4.096 blieben ein bis zwei, einschließlich der leeren
Menge. Die zusätzliche Auswertung aller späteren inneren Spikes bis zum
Taktende zeigt bei 16.384 und 65.536 in beiden Serien ebenfalls null.

Die laufende Aktivität verdeckt das Problem. In der ersten Serie lag
der Median der Spikes über die Sekunde bei 382, 372,5, 374, 373,5 und
373,5. Der mittlere rekrutierte Anteil je Takt sank im Median von
14,53 % auf 0,056 %. Die Zahl lokaler Gewichtsänderungen sank von
547,5 auf 3,5. Weder in der ersten noch der zweiten Serie gab es bei
den insgesamt je 180 tatsächlich folgenden Umweltänderungen im
Hauptpfad einen strikten natürlichen Voraktivierungstreffer. Dafür
hätten 1,5 ms nach der Kopie mindestens vier der ursprünglichen
16 Zielzellen mit strengem Vorsprung vor allen anderen Kacheln
antworten müssen. Eine Sekunde liefert hier keinen Erwerbsnachweis.

## Wie viele Ziele konnten überhaupt mehrere Beiträge erhalten?

Die nachträgliche [Graphprüfung](contacts.py) rekonstruiert mit einer
unabhängig implementierten Auswahl ohne Zurücklegen die Kanten und
vergleicht die Prüfsumme über alle geordneten Quell-Ziel-Paare. Zu
jeder einzelnen Probe werden die tatsächlich direkt aktiven Quellen
eingesetzt. Die Zählung umfasst zunächst alle Ziele einschließlich
refraktärer und hemmend angesteuerter Zellen.

| N | Ziel-Probe-Paare mit mindestens drei solchen Quellen, erste / zweite Serie | Obergrenze des Erwartungswerts im Vergleichsmodell bei 16 Quellen, pro Probe |
|---:|---:|---:|
| 256 | 10.175 / 10.222 | 242 |
| 1.024 | 3.098 / 3.016 | 138,0513 |
| 4.096 | 301 / 299 | 8,4139 |
| 16.384 | 23 / 17 | 0,5226 |
| 65.536 | 1 / 0 | 0,0327 |

Alle 84 bzw. 69 inneren Spikes bei +1 ms entfielen auf Ziele mit
mindestens drei solchen Quellen. Schon in der ersten Serie stehen
den 84 Entladungen jedoch 13.598 mögliche Ziel-Probe-Paare gegenüber.
Bei 256 ist die Seltenheit von Dreifachkontakten damit keine
vollständige Erklärung. Das Gewicht, die Polarität, die räumliche
Dämpfung, frühere Anregung und Refraktärzeiten sind weitere Faktoren.

Die zugehörigen Lean-Aussagen sind bedingt.

* `Research.ActionChoice.Relay.three_contacts` setzt für ein Ziel
  Schwelle mindestens 1, höchstens einen Beitrag je Kontakt, Beiträge
  bis 0,44 und eine sonstige Anregung strikt unter 0,12 voraus. Zwei
  Kontakte genügen dann nicht. Mit Rest 0,12 kann die Schranke bereits
  erreicht sein. Die Proben enthalten räumliche Nebenanregung. Der
  Rest wurde pro Zelle nicht gemessen.
* `Research.ActionChoice.Triples.triple_bound` zählt gleich große
  Teilmengen eines endlichen Pools. Bei B > 3, gleichverteilter Wahl
  von d verschiedenen Quellen je Ziel aus B−1 möglichen Quellen und
  vor der Wahl festliegenden höchstens m aktiven Quellen ergibt die
  Summation über die Ziele die Erwartungsschranke
  `min(B, B · C(m,3) · C(d,3) / C(B−1,3))`. Die Tabelle rundet
  aufwärts. Die Zielzellen müssen untereinander nicht unabhängig sein.
  Für die konkreten, deterministisch aus Seeds gezogenen Graphen und
  ihre zustandsabhängigen Aktivitäten ist dies eine Modellrechnung.
  Insbesondere ist sie keine punktweise Obergrenze für einen Lauf.

Bei festen m und d enthält der zweite Term der Erwartungsschranke
den Größenfaktor `6B / ((B−1)(B−2)(B−3))`. Dieser nimmt asymptotisch
wie `6/B²` ab. Mehr Zellen bedeuten in diesem Vergleichsmodell
gleichzeitig weniger gemeinsame Empfänger der begrenzten Quellgruppe.
Bei lokaler statt gleichverteilter Wahl, wachsendem d, voraktivierten
Zielen oder breiterer Projektion ändern sich die Voraussetzungen.
Der Faktor beschreibt weder eine gemessene Leistungskurve noch den
Bedarf eines Gewebes für eine Aufgabe.

## Kontrollen

Mit der ursprünglichen Projektion bleiben 16 bzw. 12 Stellen direkt
aktiv. `split` verteilt denselben Strom auf alle zusätzlichen Schichten.
Schon ab vier Schichten ist der stärkste Einzelimpuls höchstens
1,95 / 4. In den optischen Proben der gepaarten Einzelstarts gab es
dann keine direkten Spikes mehr. Ein Dosisvergleich allein kontrolliert
also die Zahl der erreichten Zellen nicht.

`repeat` gibt jeder gereizten Schicht ihren vollständigen Strom. Die
folgenden Zahlen stammen ausschließlich aus der vorab separat
angesetzten Zusatzserie, diesmal mit vier gepaarten Starts pro Größe.

| N | Ladungsfaktor | Korrekt unverändert → breiter von 28 | Differenz je Start von 7 | Spikes bei +1 ms, breiter |
|---:|---:|---:|---:|---:|
| 1.024 | 4 | 1 → 22 | +4 bis +6 | 236 |
| 4.096 | 16 | 0 → 28 | +7 | 943 |
| 16.384 | 16 | 0 → 25 | +5 bis +7 | 219 |
| 65.536 | 16 | 0 → 4 | 0 bis +3 | 18 |

Bei 65.536 blieben zwei der vier Starts ohne korrekte Zuordnung.
Die gemeinsame Änderung von Projektion, Dosis und Aktivität erlaubt
keinen isolierten Effekt der Zellzahl oder des Lernens. Es fehlt ein
eingefrorener breiter Arm. Eine Reihenfolge aus diesen Scores ist keine
optimale Dimensionierung.

Weitere gepaarte Einzelkontraste im ersten Netz 86101, Umwelt 8611,
stehen in [controls.csv](results/controls.csv).

* Ohne Lernen ergaben sich bei 256 zwei statt drei korrekte Zuordnungen.
  Ab 1.024 blieb die Zahl gleich. Für einen Lerngewinn reichen diese
  kurzen Einzelvergleiche nicht.
* Bei insgesamt 16.048 Kontakten haben 49.952 der 65.522 inneren Zellen
  der größten Stufe überhaupt keinen Eingang. Der komplementäre Arm mit
  festem Dichteanteil hat bei 256 nur 57 innere Kontakte. Diese beiden
  Reihen ergeben keine Verbesserung der Zuordnung.
* Bei konstanter Zelldichte wächst die mittlere physische Kantenlänge
  bei 65.536 von 0,691 auf 4,385. Bei fester Dämpfungslänge sinkt die
  Zahl aller Spikes in der Betriebssekunde von 373 auf 235. Die pro
  Synapse feste Laufzeit bleibt unverändert.
* Je nach y-Verteilung ändern sich die effektiven Massen der weichen
  Messfelder. Bei 65.536 verschiebt sich die erste Masse von 22.574 auf
  rund 34.768 bzw. 14.459. Die optische Folgeantwort bleibt leer. Die
  zugehörigen Budgets und Zellparameter ändern sich mit dem Ort. Es
  lässt sich keine biologische Zuständigkeit ablesen.

Ein nächster Versuch sollte bei festen 16 aktiven Quellen und gleichem
Gesamtgrad gezielt die räumliche Reichweite der Quellwahl verändern.
Dazu wären pro Start eine geometrisch bevorzugte Auswahl und eine
umverdrahtete Kontrolle bei gleicher Gradverteilung, abgeglichener
Gewichtsmasse und denselben Laufzeiten zu vergleichen. Zu prüfen wäre,
ob mehr gemeinsame Empfänger auch bei gleicher Dosis zur Antwort führen.
Die Reizklassen dürfen bei der Verschaltung nicht verwendet werden.

## Kosten und Reproduktion

Die Tabelle zeigt je vier Hauptläufe der ersten Serie. Alle Zeiten
sind getrennte Mediane in Sekunden, die RAM-Spitze das Maximum je
Prozess in MiB. Betrieb misst eine simulierte Sekunde und umfasst die
lokalen Gewichtsänderungen. Die gesamte Wandzeit umfasst zusätzlich
die Prüfung, Prozessstart, Serialisierung und Freigabe. Die
gleichzeitige Last der Versuchsmaschine variiert.

| N | Aufbau | Betrieb | Prüfung | Wandzeit | CPU | RAM |
|---:|---:|---:|---:|---:|---:|---:|
| 256 | 0,013 | 0,047 | 0,019 | 0,087 | 0,079 | 24,6 |
| 1.024 | 0,063 | 0,060 | 0,029 | 0,160 | 0,150 | 32,1 |
| 4.096 | 0,339 | 0,083 | 0,039 | 0,481 | 0,455 | 115,4 |
| 16.384 | 2,211 | 0,144 | 0,067 | 2,534 | 2,433 | 449,0 |
| 65.536 | 12,762 | 0,199 | 0,099 | 13,448 | 12,810 | 1.783,6 |

Ein einzelner CPU-Prozess pro Simulation, 5.566 MiB virtueller
Adressraum und 180 s je Start. Höchste beobachtete RSS über alle
95 Starts einschließlich Kontrollen, Anker und Wiederholungen
1.826.640 KiB. Der Aufbau dominiert bei hoher Zellzahl. Der geringe
Aufwand im Betrieb geht mit der geringen Aktivierung einher.

Ein technischer Start vor der Reihe adressierte durch einen
Standardparameter irrtümlich den alten NDM-0-Host. Dieser wies den
unbekannten Arm vor der Simulation ab. Der Aufruf setzt jetzt den
Pfad explizit. Das Laborverzeichnis `NDM-scale-01` bewahrt den
Fehlstart getrennt von `final` auf. Die endgültige Reihe enthält
keine fehlgeschlagenen oder ausgelassenen Fälle.
Ein zusätzlicher vollständiger Durchlauf aller 95 Starts mit demselben
Release-Binary stimmte in sämtlichen deterministischen Ausgaben
einschließlich der Spikereihen überein. Das Laborverzeichnis
`NDM-scale-01/replay` enthält die getrennten Laufzeitmessungen dazu.

Im Verzeichnis `NERVA_Modell/research` prüfen die folgenden Befehle
der Reihe nach die Tabellen samt LR-0085-Anker, zusätzlich die
Kontaktzählung und schließlich alle nativen Verläufe in einem neuen
temporären Verzeichnis.

```bash
bash ndm_scale/verify.sh
bash ndm_scale/verify.sh --contacts
bash ndm_scale/verify.sh --full
```

Der Anker prüft für 85101 × 8511 die archivierten Werte von NDM-0
`static` bei 256 Zellen einschließlich geordneter Spike-Prüfsumme,
Aktionen und Gewichtsänderungen. Fünf weitere identische Starts
vergleichen pro Größe die vollständige Ausgabe des ersten Hauptlaufs
ohne reale Zeitmessungen. Die Prüfung rekonstruiert aus den Zeitstempeln
zusätzlich die gewählten Motoren, die tatsächlich eingetroffenen
Kopien im Folgetakt und die Postcard-Prüfsumme der Spikefolge.
Absolute Reizzeiten ersetzen in dieser
statischen Variante das Abschließen ereignisloser Restintervalle per
Graphtransaktion. Es gibt keine Checkpoints, keine quadratische
Kandidatenliste, kein Wachstum und keine langsame Konsolidierung.

[results](results) enthält die Manifeste mit Quell- und Binärhashes
für `ladder`, `controls`, `repeat` und `fresh`. Die HEAD-Angaben erfassen
den Ausgangsstand. Hinzugekommene lokale Quellen sind per SHA-256
erfasst. `raw.json.gz` und `fresh_raw.json.gz` enthalten die
deterministischen Daten einschließlich aller Spikes mit Zellnummer
und Zeit in µs relativ zum Takt. `ticks` und `probes` zeigen die
Auslese, `fields` die drei fraktionalen Massen und Kantenübergänge,
`sessions` und `controls` die gepaarten Ergebnisse sowie `costs` die
Kosten je Start. `contacts` enthält die explorative Rekonstruktion,
wobei `available` lediglich die direkt aktiven Ziele aus der
Dreifachzählung ausnimmt. `fresh_` kennzeichnet die separate
Zusatzserie. Die Tabellen lassen sich nach einem vollständigen
Durchlauf aus dessen ausgegebenem Verzeichnis erneut berechnen.

```bash
python3 -m ndm_scale.metrics "$lauf" "$lauf/tabellen"
python3 -m ndm_scale.contacts "$lauf/tabellen"
python3 -m ndm_scale.audit --folder "$lauf/tabellen" --contacts
```
