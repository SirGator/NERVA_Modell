# Die Auswahl eines Bildes lässt sich auf neue Inhalte übertragen

Nach 96 Übungen mit **einzelnen** Zeichen kann NERVA in 645 von
648 Fällen eine Frage zu einem **neuen Paar** vollständig beantworten.
Bei vorher nie gezeigten Zeichen kommt in 324 von 324 Fällen das genau
angefragte Muster an. Das Ergebnis gilt bei zwei bekannten Fragebildern
und zwei vorgegebenen Bildzeiten. Wechseln die Fragebilder ebenfalls,
bleibt derselbe Aufbau in jeder neuen Prüfung stumm.

![Getrennte Auswertung von Weitergabe und motorischer Antwort](figures/temporal.svg)

## Was das Netz tun muss

Ein w oder g erscheint vor zwei Bildern. In einer Welt verlangt w
das erste Bild und g das zweite, in der anderen Welt gilt das Gegenteil.
Dieselben 128 Elektroden übermitteln alle drei Reize. Ein Test enthält
ausschließlich Elektrodenadressen und Zeitpunkte. Wir wechseln für
jedes Paar die Reihenfolge, die Frage und die Welt. Eine vollständige
Entscheidung verlangt alle acht Antworten. Eine feste Reaktion auf ein
bestimmtes Zeichen kann diese Prüfung nicht bestehen.

Im Unterricht ist jeweils nur eine der beiden Stellen besetzt. Wenn
die gefragte Stelle ein Zeichen enthält, zeigt eine Demonstration
die dazugehörige Bewegung. Andernfalls bleibt sie aus. Die vier
Motorgruppen werden je Start neu zugeordnet. Die beiden Lernblöcke
enthalten je 48 Übungen mit i, m, c und x aus drei Ansichten. Das i
erregt bei `base` und `font` dieselben Elektroden. Die zwölf
Übungsbilder enthalten also elf verschiedene Muster. Alle zwölf
Zeichenmuster der drei Prüfaufnahmen sind neu.

## Welche Struktur vorgegeben ist

Die [native Schaltung][engine] hat 640 Zellen und 15.904 Kontakte.
Der [frühere Versuch](conditioned.md) mit 11.520 Kontakten ergab keinen
vollständigen Transfer auf die dort zurückgehaltenen Paare. Wir ändern
hier mehrere Eigenschaften zugleich. Nur die Vergleiche innerhalb der
neuen Schaltung halten das Budget konstant.

| Zellen | Aufgabe der Projektionen |
|---|---|
| 128 Bildzellen | Alle Bilder teilen sich dasselbe Feld. |
| 32 Demonstrationszellen | Nur während des Lernens erhält eine von vier Gruppen gegebenenfalls ein Signal. |
| 32 Detektoren | Jede Zelle bekommt 32 Bildkontakte und reagiert auf Belegung. |
| 2 × 16 Auswahlzellen | Eine kurze oder lange Laufzeit bündelt die Belegung einer Bildstelle. Die Kontakte für die Frage sind lernfähig. |
| 2 × 128 Weiterleitungszellen | Jeder Weg enthält eine räumliche Kopie des vollständigen Felds. Das Bild und die Aktivität der Auswahlzellen wirken zusammen. |
| 128 gemeinsame Zellen | Beide Wege münden auf denselben Bildadressen. |
| 32 Motorzellen | Vier Gruppen mit je acht Schwellenstufen lernen vom gemeinsamen Feld. |

Die Bildzeiten 2.400 und 3.600 µs nach der Frage sind in den beiden
Leitungswegen berücksichtigt. Ein Bild erreicht seinen passenden Weg
bei 7.701 µs. Die Aktivität der zugehörigen Auswahlzellen kann genau
dann eintreffen. Alle Demonstrationsgruppen erreichen die Auswahlzellen
mit derselben Stärke. Der Unterricht vermittelt durch das **Auftreten**
der Demonstration, wann die gezeigte Frage und die besetzte Stelle
zusammenpassen. Die Schaltung kennt die zeitliche Aufteilung von Anfang
an. Die Bedeutung der beiden Fragebilder ergibt sich erst aus den Übungen.

Die Verbindungen vom Bildfeld zu den Auswahlzellen und vom gemeinsamen
Feld zu den Motorzellen lernen mit `PairStdp`. Ein gemeinsamer motorischer
Vorimpuls sorgt während der Übung dafür, dass die Motorzellen erst zur
Demonstration wieder erregbar sind. Jede Testkopie arbeitet mit
eingefrorenen Gewichten, ohne Demonstration und ohne Vorimpuls.

## Ergebnisse auf 36 neuen Starts

Die [Vorabfestlegung][plan] folgt einer [Vorserie](results/routed.json.gz)
mit sechs Starts und 14 Bedingungen. Die [Hauptserie](results/cued.json.gz)
umfasst 576 Simulationen und 166.464 einzelne Testkopien einschließlich
der Leerkontrollen. Die [Schätzungen](results/cued-estimates.json.gz)
gewichten jeden Netzstart gleich.

| Bedingung | Richtige Einzelantworten / 5.184 | Bewegungen 8/8 / 648 | Exaktes Muster 8/8 / 648 | Neue Zeichen h, r, y exakt / 324 |
|---|---:|---:|---:|---:|
| Abgestimmte Wege | 5.172 | 645 | 648 | 324 |
| Motorlernen gesperrt | 0 | 0 | 648 | 324 |
| Fragelernen gesperrt | 0 | 0 | 0 | 0 |
| Gleiche Laufzeiten auf beide Gruppen verteilt | 0 | 0 | 0 | 0 |
| Bedeutung im ersten Block verkehrt | 1.400 | 0 | 0 | 0 |
| Bedeutung im zweiten Block verkehrt | 1.939 | 0 | 0 | 0 |
| Wechselnde Fragebilder | 0 | 0 | 0 | 0 |
| Wechselnde Fragebilder, Schwelle 1,09 | 4.739 | 348 | 269 | 135 |

Alle zwölf Einzelfehler der ersten Zeile betreffen Start 30402,
Ansicht `bold` und Ziel x. Für i, m, c und x feuern dort 1, 3, 2 und 3
Motorzellen. Der Gleichstand zwischen m und x zählt als Fehler.
Das gemeinsame Feld enthält jedes Mal exakt das angefragte x. Die
versperrte Motorplastizität lässt die Auswahl ebenfalls intakt.
Umgekehrt kann eine Bewegung trotz unvollständiger Weitergabe gelingen,
wie bei der abgesenkten Schwelle.

Bei h, r und y fehlen Bewegungsbeispiele. Hier zählen nur die 24
angefragten Elektroden ohne Auslassungen und Zusätze. Auch zufällige
Mengen von 24 Elektroden gelangen bei bekannten Fragen in 108 von
108 Fällen vollständig durch den richtigen Weg. Das grenzt die
Leistung ein. Das Netz kann eine Position anhand einer gelernten
Frage auswählen und ihren Inhalt weiterleiten. Welche Bedeutung ein
neuer Inhalt hat, bleibt offen.

In jedem der drei Hauptvergleiche überschreiten 36 von 36 Starts den
Mindestvorteil von fünf Prozentpunkten. Die einseitige Binomialsumme
beträgt jeweils 2⁻³⁶. Der mittlere Vorteil bei vollständigen
Bewegungen gegenüber gemischten Laufzeiten sowie gegenüber dem
Mittel der widersprüchlichen Lernblöcke beträgt jeweils 99,54 Punkte
(98,33-%-Intervall 98,15 bis 100). Bei der exakten Weitergabe neuer
Zeichen gegenüber gesperrtem Fragelernen sind es 100 Punkte in jedem
Start. Die Starts variieren die Netze und die Zuordnungen. Sie
vergrößern den Bildbestand nicht.

## Unabhängige Prüfung und Reproduktion

Die [zweite Rechnung](temporal_replay.py) bildet Abstände, Eingänge,
Laufzeiten, Membranzerfall und die gedämpften Gewichtsschritte
unabhängig in NumPy nach. Die Eingänge sind die gemessenen Bild-
und Demonstrationsspikes. Sie verwendet die beobachteten Zielspikes
für die Lernschritte und prüft diese Spikes ihrerseits gegen alle
Eingänge und die jeweils vorherigen Gewichte. In der Hauptserie
stimmen 38.785.585 protokollierte Spikes in Adresse und Zeitpunkt,
12.185.688 Gewichtsänderungen in ihrer Anzahl je Weg und Übung
sowie 4.718.592 Endgewichte bis auf 10⁻⁷ überein. Vorimpulse werden
im Rust-Programm gesondert geprüft und nicht mitgezählt. Eine
[getrennte Auswertung](audit_temporal.py) prüft Bilder, Unterricht,
Einzelergebnisse und Hauptintervalle.

Aus `research` mit NumPy und für die Grafik Matplotlib ausführen.
Die [Anleitung für neue Simulationen](TEMPORAL_PLAN.md) verwendet
`temporal_confirmation` für die Hauptserie und `temporal` für die
Vorserie, jeweils mit eigenem Zielordner.

~~~sh
export OPENBLAS_NUM_THREADS=1
p=sensory_organization/results
python3 -B -m sensory_organization.audit_temporal "$p/routed.json.gz" "$p/routed-estimates.json.gz"
python3 -B -m sensory_organization.audit_temporal "$p/cued.json.gz" "$p/cued-estimates.json.gz" --confirmation
python3 -B -m sensory_organization.temporal_figure
~~~

[engine]: https://github.com/SirGator/NERVA_Modell/blob/94a1b087c8c9916e07da63a843562a54ce572731/research/examples/sensory_organization/timed_visual/graph.rs
[plan]: https://github.com/SirGator/NERVA_Modell/blob/394bba37db7a621fc6b1f9f56f8353b02b8755fd/research/sensory_organization/TEMPORAL_PLAN.md
