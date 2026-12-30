# Vorabfestlegung · Die Folge einer eigenen Handlung

> **Nachträgliche Berichtigung zur Signalstärke.** In der
> [ursprünglichen Fassung](https://github.com/SirGator/NERVA_Modell/blob/0a6a158d5ee2f3c02a73f339a86436c08d37b56e/research/sensory_organization/FORECAST_PLAN.md)
> wurde ein einzelner Motorspike bei Gewicht 1,1 als ausreichend
> bezeichnet. Nach räumlicher Abschwächung bleiben an den 32
> Kontakten 0,902 bis 0,993 bei Schwelle 1. Die ursprüngliche
> Simulation berücksichtigt das bereits. Auswertung und
> Versuchsbedingungen bleiben unverändert.

Kann eine mit dem Motorweg verbundene Region die spätere sensorische
Wirkung einer eigenen Handlung vorhersagen? Die [Vorserie](forecast_search.py)
legt eine Bündelung von Bewegungssignalen nahe. Wir prüfen diese
Beobachtung auf neuen Netzen. Alle Handlungen betreffen ausschließlich
eine simulierte Umgebung.

## Eingänge und Reihenfolge

1. Ein Netz mit 640 Zellen lernt in 36 Übungen, bei den Bildern
   `i` und `m` je eine von vier motorischen Gruppen zu aktivieren.
   Die zwei belegten Gruppen werden pro Netz zufällig festgelegt.
   Beide Belegungen der gleichen Bilder werden separat geübt.
2. Wir übernehmen alle 11.520 Gewichte in einen erweiterten Graphen
   mit 948 Zellen und 18.480 Kontakten. Dessen elektrische Zustände
   beginnen neu. Die bisherigen Gewichte bleiben fest. Vier
   Auslöser empfangen jeweils die Aktivität einer Motorgruppe.
   Zwei gleichzeitige Spikes genügen. Nur ein einzelner aktiver, mit der
   Umgebung verbundener Auslöser kann eine der beiden Lampen betätigen.
3. In 48 Durchgängen sieht NERVA das Handlungsbild und auf einem
   zweiten Feld `c` oder `x` als Zustand der Umgebung. Welche Lampe
   folgt, hängt von diesem Zustand und der tatsächlich ausgelösten
   Handlung ab. Die beiden Belegungen der Lampen sind entgegengesetzt.
   Bei der Übung erhält jede der 32 sensorischen Zellen einen
   identischen Vorimpuls bei 801 µs. Bei 3.300 µs werden zunächst
   die Ereignisse ausgelesen. Erst danach wird die Folge eingegeben.
   Die Rückmeldung erfolgt gleich häufig nach 3.450, 3.650, 3.850
   oder 4.050 µs ab Bildbeginn, in zufälliger Folge.
4. Der Hauptversuch auf eingefrorenen Kopien enthält nur die zwei
   Bilder. Kein Vorimpuls, keine motorische Hilfe, keine Rückmeldung.
   Unter 16 Zellen je Lampe muss bis einschließlich 3.300 µs eine
   Gruppe mindestens vier aktive Zellen und mindestens zwei mehr
   als die andere haben. Zusätzliche Kopien mit normaler, vertauschter
   und verspäteter Rückmeldung müssen vorher exakt übereinstimmen.

## Hauptgröße und Kontrollen

Ein Treffer erfordert die zum Bild passende Handlung und die
korrekte Vorhersage bei **beiden** Belegungen der Lampen für dieselbe
Eingabe. Schweigen, eine mehrdeutige Bewegung und jede falsche
Vorhersage sind Fehler. Für jede der zwei Motorbelegungen zählen
zwei Handlungsbilder × zwei Zustände × drei neue Ansichten. Der
Nenner umfasst 24 Fälle je Netzstart, auch bei ausbleibender Handlung.

Bei der Bündelung erhält jede der 128 Zellen der Zusatzregion
16 visuelle Kontakte und sechs Kopien desselben Bewegungssignals.
Je 64 Zellen erhalten ihre Kopien von der einen oder der anderen
Handlung. Verglichen wird die Bündelung mit zwei Bedingungen.

* **Vertauschte Rückmeldungen** kehren bei jeder Kombination aus
  Bewegungsvorgabe, Zustand und Ansicht die Hälfte der vier Folgen
  um. Die Bildreihenfolge und die Zeitpunkte bleiben gleich.
* **Fünf zu eins** tauscht je einen Kontakt zwischen gepaarten
  Zellen mit gegenüberliegenden Bündeln. Alle Ein- und Ausgangsgrade
  sowie die Zahl, Stärke und Laufzeiten der Kontakte bleiben gleich.
  Das wirksame Signal pro Handlung kann sich ändern.

[32 weitere Starts](forecast_confirmation.py) 30040 bis 30071 ×
12 Bedingungen × 2 Motorbelegungen × 2 Lampenbelegungen ergeben
1.536 Simulationen. Wir schätzen für beide Vergleiche die Differenz
der richtigen Wechsel je Start und ziehen mit NumPy
`default_rng(20261230)` 99.999-mal vollständige Starts mit Zurücklegen
in aufsteigender Startreihenfolge. Für beide Vergleiche gelten
zweiseitige 97,5-%-Perzentilintervalle. Eine Untergrenze über null
stützt einen Vorteil der Bündelung, über fünf Prozentpunkten einen
praktisch bedeutsamen Unterschied. Keine Nachziehung.

Zusätzlich betrachten wir alle vier richtigen Kombinationen pro
Ansicht, den Anteil richtiger Handlungen, fehlende Eingaben,
Lernstopp, Verschiebungen der Handlungskopie, weitere Mischungen,
den Ausgleich geringerer Stärke bei fünf Signalen sowie ein und
vier Hauptteile. Die beschreibenden Intervalle haben 95 % Abdeckung.
Eine Vorhersage vor der Rückmeldung belegt noch keine Korrektur der
eigenen Handlung.

## Start nach Veröffentlichung

Aus `research` mit [Version 889c4aa][engine] und neuen Ausgabepfaden.

~~~sh
export OPENBLAS_NUM_THREADS=1
python3 -B -m sensory_organization.forecast_confirmation /tmp/effects.json.gz \
  --binary target/release/examples/sensory_organization --folder /tmp/nerva-effects \
  --jobs 6 --estimates /tmp/effects-estimates.json.gz
~~~

[engine]: https://github.com/SirGator/NERVA_Modell/tree/889c4aa45d8f75ef24cc956eb700752d9891e417/research/examples/sensory_organization/forecast
