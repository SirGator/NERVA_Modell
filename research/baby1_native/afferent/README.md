# LR-0090-H · Stärke und Zeitstreuung der Motorprojektion

**Die Kombination aus verringerter Anregung und Zeitstreuung verfehlte
beide praktischen Grenzwerte.** In 58 von 64 späteren Proben erreichte
keine Motorgruppe ein Quorum. Bei voller Anregung und alleiniger
Zeitstreuung ergab sich ein kleinerer, günstigerer Effekt auf die
zeitliche Trennung. Ob er die Handlungswahl in der VM verbessert,
bleibt offen.

## Versuchsaufbau

[Vorabplan](PLAN.md) · [Rust-Host](../../examples/baby1_afferent.rs) ·
[Fork und Messung](native.rs) · [Auswertung](metrics.py)

Die [vorausgehende Hemmungsstudie](../competition/README.md) zeigte
häufige gleichzeitige Rekrutierung. Deren schnell auslösender,
kurzer Hemmweg bleibt hier in allen Bedingungen gleich. Der laufende
Baby-1-Graph lernt 96 Schritte auf einer aufgezeichneten RGB-Folge.
Vor den Schritten 1, 25, 49, 73 und 96 verarbeitet jede von vier
unabhängigen Kopien desselben Zustands dasselbe Bild bei deaktivierter
Plastizität. Das Ergebnis jeder Kopie wird verworfen. Die gemessenen
Unterschiede betreffen den akuten Eingriff in die Projektion.
Das Training selbst erfolgte stets mit der unveränderten Projektion.

Die Kontrolle nutzt 440 µs Laufzeit. Die Alternative verteilt die
Laufzeiten erregender Kontakte vom Assoziationsgewebe zu jeder
Motorzelle zwischen 80 und 800 µs. Die zufällige Zuordnung bleibt je
Netzstart konstant. Das arithmetische Mittel pro Ziel beträgt exakt
440 µs. Ereignis- und amplitudengewichtete Mittel können abweichen.
Unabhängig davon behalten die Kontakte ihre am jeweiligen Prüfpunkt
erlernten Gewichte oder erhalten ein Viertel davon. Hemmende Quellen
bleiben unverändert. Alle Varianten besitzen 1.539 Zellen und 26.852
Kontakte.

Ein Quorum entsteht beim zweiten verschiedenen aktiven Neuron einer
Vierergruppe. **Isoliert** bedeutet ein erstes Quorum ohne zweites
innerhalb von einschließlich 390 µs. Kein Quorum und ein Gleichstand
führen zu Warten. Auch ein zweites Quorum nach mehr als 390 µs erfüllt
das Isolationskriterium. Dieses Maß bewertet keine Aktion als richtig.

## Messungen

Der [technische Pilot](results/pilot/groups.csv) verwendete vier
plastische G-Bildfolgen. Die Aktionen und Quorumzeiten der Hauptlinie
entsprachen in 384/384 Schritten dem zuvor gemessenen Modell mit
schneller Hemmung. Die spätere Trennung gelang bei ursprünglicher
Projektion in 0/16, mit Viertelung in 3/16, mit Streuung in 4/16 und
kombiniert in 1/16 Proben. Maßgeblich für den zweiten Teil war die
technische Übereinstimmung, unabhängig von der Wirkungsrichtung.

Die [getrennte Prüfung](results/holdout/groups.csv) kreuzte vier
neue Netzstarts mit den vier früheren Bildfolgen zufällig ausgeführter
Aktionen aus G. Das ergibt 16 Läufe mit jeweils vier späteren
Messpunkten. Die vier Bildfolgen stammen aus zwei Zufallsaktionsfolgen
mit je zwei Bildschirmkontexten. Alle vier Forks eines Prüfzeitpunkts
verwenden dieselbe Vorgeschichte.

| Arm | Isoliert | Zweites Quorum ≤390 µs | Kein Quorum | Warten | Andere Ausgabe als Referenz |
| --- | ---: | ---: | ---: | ---: | ---: |
| Referenz | 0/64 | 64 | 0 | 6 | 0 |
| Viertelung | 18/64 | 1 | 45 | 45 | 61 |
| Streuung | 10/64 | 51 | 3 | 3 | 47 |
| Beides | 6/64 | 0 | 58 | 58 | 58 |

Bei der Kombination betrug der [gepaarte Effekt](results/holdout/effects.csv)
+9,38 Prozentpunkte beim isolierten Quorum mit einem
95-%-Bootstrapintervall von +1,56 bis +17,19. Die Wartequote stieg
um 81,25 Punkte. Vorgesehen waren mindestens +20 Punkte bei der
Trennung und höchstens +10 Punkte beim Warten. Die sechs Wartefälle
der Referenz waren exakte Gleichstände.

Bei reiner Streuung stieg der Anteil isolierter Quoren um 15,63
Prozentpunkte [+6,25 bis +25,00]. Die vier Netzstarts lieferten
jeweils 3, 1, 3 und 3 zusätzliche isolierte Quoren. In sieben Fällen
folgte das zweite Quorum nach mehr als 390 µs. In drei Fällen blieb es
aus. Die Viertelung allein lieferte 18 isolierte Quoren ohne weiteres
Quorum, zugleich stieg die Wartequote um 60,94 Punkte. Diese
Einzelkontraste dienen der Diagnose. Für die Kombination beträgt
die Differenz der Differenzen −34,38 Punkte. Die beiden Effekte sind
unter diesen Bedingungen nicht additiv.

Vor der ersten Lernerfahrung lieferten Referenz und Streuung je
6/16 isolierte Quoren und 8/16 Wartefälle. Mit Viertelung blieben
sämtliche ersten Quoren aus. Unterschiede zwischen dem ersten und
späteren Bildern können auch durch Bildinhalt, zugrundeliegende
Aktivität und die laufende Vorgeschichte entstehen.

Die [Einzelwerte](results/holdout/probes.csv) sind gepaart. Für die
4.000 Bootstrapziehungen werden zunächst die beiden Kontexte und die
vier späteren Prüfzeitpunkte innerhalb jeder Netzstart-Aktionsfolge-
Kombination gemittelt. Netzstarts und Ausgangsseeds der Aktionen werden
dann getrennt und mit Zurücklegen gezogen. Mit nur vier bzw. zwei
Ausprägungen ist die Unsicherheit eingeschränkt abschätzbar.

## Zustellung und zeitliche Konkurrenz

Pro Arm wurden an den 64 späteren Messpunkten **28.607 erregende
Assoziationsimpulse** zugestellt. Für jede Synapse wurden Anzahl,
Signum, Ziel, Lieferzeit und gedämpfte Amplitude geprüft. Die Streuung
allein bewahrte die gesamte erregende Eingangssumme von 2.974,85
Modelleinheiten. Die Viertelung erzeugte je Impuls exakt ein Viertel der
Amplitude. Es gab keine bereits laufenden oder am Ende ausstehenden
Impulse der behandelten Kontakte. Die Spikehashes vom Sensor bis zum
Assoziationsgewebe stimmten in allen Kopien überein.

Die Streuung erhöhte die Zahl positiver Impulse außerhalb der
Refraktärzeit von 16.000 auf 21.365. Ihre Amplitudensumme stieg
nur von 2.327,99 auf 2.351,83. Eine Zustellung außerhalb der
Refraktärzeit bedeutet noch keine kausal ausgelöste Entladung.
Die Refraktärzeit hängt selbst von früheren Entladungen im
jeweiligen Fork ab.

Der [Median des Abstands](results/holdout/timing.csv) zwischen
erstem und zweitem Quorum stieg von 20 auf 136 µs. Er ist nur für
Proben mit beiden Quoren definiert, hier 64 bzw. 58 Fälle. Die
Zeitdiagnose summiert zusätzlich die positiven Eingänge, den Betrag
der konkurrierenden Motorhemmung und deren außerhalb der Refraktärzeit
zugestellte Impulse über alle 28 Motorzellen in den jeweils letzten
390 µs einschließlich des Quorumzeitpunkts. Bei nahen Quoren
überlappen diese Messfenster.

Ein nächster Versuch kann eine feinere Abstufung der erregenden
Dosis nahe dem Ausgangswert mit der reinen Streuung vergleichen.
Er sollte eine Abnahme des Wartens und die Wirksamkeit geschlossener
Handlungen getrennt prüfen. Die hier ausgewählten Aktionen bestimmen
kein Folgebild und erlauben keine Aussage über verbesserte Exploration.

## Reproduktion

In `NERVA_Modell/research` werden die [Pilotdaten](results/pilot/observations.json.gz)
und [Prüfdaten](results/holdout/observations.json.gz) samt Tabellen lokal
ausgewertet. Die Archive enthalten keine RGB-Bilder oder Checkpoints.
Je Motorpaket sind relative Ankunftszeit in µs, Synapsen-ID,
Quell- und Ziel-ID, signierte Amplitude und Verfügbarkeit unmittelbar
vor der zeitgleichen Akkumulation gespeichert. Der Zustandswert ist
eine 64-Bit-Prüfsumme der gemeinsamen Ausgangslage.

```bash
bash baby1_native/afferent/verify.sh
```

Der zweite Aufruf erfordert das private G-Verzeichnis mit den
zwölf ursprünglichen Sitzungen. Er startet keine VM, baut nur
das Beispiel `baby1_afferent` und vergleicht neue Läufe in temporären
Verzeichnissen mit allen archivierten Messungen.

```bash
bash baby1_native/afferent/verify.sh "$G_GUEST_RUNS"
```
