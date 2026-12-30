# Welche Regionsfunktionen helfen NERVA Sensory?

**Die stärksten Verhaltensbefunde betreffen die Hemmung konkurrierender
Antworten und die zeitgerechte Weiterleitung.** Eine längere
Membranzeit in einer einzelnen Zellgruppe machte einen früheren
Bildhinweis deutlich besser aus den Impulsen dieser Gruppe ablesbar.
Die A/D-Ausgabe konnte daraus nach 80 ms keine stabile Zuordnung bilden.

[Gemeinsamer Test aller vier Funktionen](REGIONEN_ZUSAMMENSPIEL.md) ·
[Zusammenspiel am VM-Modell](sensory_model/region_interaction.md)

Stand 30. Dezember 2026 · [Architektur und Literatur](REGIONEN_UND_GEWEBE.md) ·
[Kleinhirnhypothese](KLEINHIRN_MATHEMATIK.md) ·
[Motorausgabe im Debian-Gast](SENSORY_TIEFENRECHERCHE.md)

| Priorität | Getestete Funktion | Stärkster Befund | Einschränkung |
|---|---|---|---|
| Sehr hoch · Kleinhirn | Zeitliche Bündelung von Handlungskopien | Bei verschobener Ankunft 21 von 288 vollständigen Ansichten gegenüber 8 bei Mischung | Ein einheitlicher Weg erreicht 12. Gegenüber ihm ist der Vorteil unsicher. |
| Sehr hoch · Basalganglien | Konkurrierende Handlung hemmen | Bei schwachem Ziel 84,81 % richtige Bewegungen gegenüber 59,64 % | Eine höhere Schwelle allein erreicht 79,86 % und löst leere Ziele besser. |
| Hoch · Thalamus | Den jeweils unpassenden Zeitkanal unterdrücken | Bei passender Ankunft 432 von 432 vollständigen Fällen gegenüber 108 ohne diesen Hemmweg | Schon 150 µs Verspätung lassen im Standardnetz nur einen vollständigen Fall übrig. |
| Hoch · Präfrontaler Cortex | Einen früheren Hinweis über eine Pause erhalten | Bei 64 langsameren Zellen in Teil 2 dort 20 von 48 Positionspaaren erkennbar gegenüber 4 bei Verteilung über alle Teile | Nach 80 ms gelang bei keinem der 24 Starts eine über alle Lagen stabile Tastenwahl. |

Die Namen bezeichnen Funktionshypothesen. Die ersten drei Versuche
benutzen die vorhandenen lernenden NERVA-Schaltungen für visuelle
Aufgaben. Die anschließenden drei Reihen laufen direkt mit dem
[regulären Modell der virtuellen Maschine](../Modell/src/model.rs)
an synthetisch erzeugten Bildern. Alle Versuche
liefen offline. Kein Gast erhielt Tasten. Die Modellvorgaben für den
normalen Betrieb bleiben unverändert.

## 1. Was die einzelnen Aufgaben zeigen

**Vorhersage.** Eine Abgabe muss vor dem Aufleuchten der Lampe erfolgen.
In beiden Welten muss die Bewegung stimmen und die vorhergesagte
Folge der jeweiligen Zuordnung entsprechen. Die Hauptfrage war,
ob dieselben 384 schnellen und 384 langsamen Eingänge besser nach
Empfängerzellen getrennt oder auf jeder Zelle gemischt werden.
Bei getrennten Gruppen stieg die Erfolgsrate für komplette Ansichten
um 4,51 Prozentpunkte. Das gepaarte 95-%-Intervall reicht von
+1,04 bis +8,68. Sieben Starts gewannen, 15 blieben gleich, zwei
verloren. Bei später Kopie sanken durch Abklingen in der Mischung
6.263 sonst ausreichende Summen unter die Schwelle, bei Trennung
1.271. Der [Lampenversuch mit 480 Netzen](sensory_model/cerebellum_test.md)
zeigt auch die Gegenprobe mit konstanter Laufzeit. Sie bewältigte
545 einzelne Aufgabenpaare, die Trennung 538 von jeweils 1.152.
Einzelne Erfolge und vollständig beherrschte Kombinationen ergeben
hier verschiedene Rangfolgen.

**Handlungsauswahl.** Einem Reiz fehlte ein Viertel seiner aktiven
Elektroden, der konkurrierende Reiz blieb vollständig. Bei gleicher
Schwelle stieg die Zahl richtiger Bewegungen durch Gegenhemmung
von 2.061 auf 2.931 von 3.456. Alle 24 Starts gewannen, das
gepaarte 95-%-Intervall reichte von +20,78 bis +29,60 Punkten.
Von den 525 verbleibenden Fehlern waren **489 Konflikte und 36
stumme Antworten**. Bei 519 dieser Fehler hatte der interne Weg
das Zielmuster exakt weitergeleitet. Bei leerem Ziel blieb das Netz
in 814 von 1.152 Fällen korrekt still. Eine höhere Schwelle ohne
diese Hemmung schaffte alle 1.152. Der [Vergleich von 288
Schaltungen](sensory_model/basal_test.md) enthält auch eine
Kontrolle mit Hemmung des eigenen statt des konkurrierenden Wegs.

**Weiterleitung und Verzögerung.** Bei passendem Takt verhinderte
die selektive Hemmung alle 382 zuvor beobachteten Fehlreaktionen
auf leere Ziele. Bei 600 µs Verspätung war der frühere Hinweis in
7.488 von 7.488 Prüfungen noch richtig im Vergleichssignal enthalten.
Die Auswahlzellen blieben trotzdem vollständig still. Eine separat
für diese Verspätung geübte Schaltung mit angepassten Laufzeiten
erreichte wieder 432 von 432 vollständigen Fällen. Das ist keine
spontane Anpassung desselben Netzes. Die [Zeitrechnung und die
192 Versuchsnetze](sensory_model/context_test.md) zeigen auch,
wie sich der Fehler bei 1.200 µs verschiebt. In 1.728 von 1.728
Folgen mit zwei bekannten Zeichen gelangte dann bei der Frage
nach dem zweiten Zeichen das erste zur inneren Ausgabe.

## 2. Welche Effekte im regulären Sehmodell ankommen

[Vorabplan](sensory_model/REGION_JOINT_PLAN.md) ·
[Versuch in Rust](examples/region_joint.rs) ·
[Prüfer](sensory_model/region_joint.py) ·
[408 Protokolle](sensory_model/results/region-joint.json.gz)

In 24 neuen Starts haben wir vier Eingriffe vollständig gekreuzt.
Die 16 Kombinationen und eine zusätzliche Referenz haben je 518 Zellen
und 2.080 Kontakte. 256 Pixelzellen speisen einen Kern aus vier Teilen
zu je 64 Zellen. Dazu kommen zwei Motorzellen, zwei Handlungskopien
und zwei Zellen zur Hemmung der Gegenbewegung. Der Kern hat 1.024
rekurrente Kontakte. Gewichte lernen nach der Paarregel. Umbau und
Homöostase bleiben aus, damit der Aufbau während des Vergleichs
gleich bleibt. Die Zusatzreferenz verwendet die ursprünglichen
Kerngewichte dieses vierteiligen Aufbaus.

**Was ein Netz erlebt.** Bei jedem der acht Durchgänge sieht es
ein helles Rechteck links oder rechts, dann eine Dunkelpause und
einen gemeinsamen Mittelstreifen. Die beim Rechteck getroffene
A/D-Wahl wird als ausgeführt zurückgemeldet. Der Versuch enthält
keine vorgegebene richtige Taste und keine Belohnung. Es geht darum,
ob der Hinweis die spätere Wahl reproduzierbar verändert.

**Was wir messen.** Der Mittelstreifen löst in jeder Prüfung dieselben
576 visuellen Impulse aus, einschließlich Zeitpunkt, Amplitude und
Kanal. Aus den ersten 20 ms der Kernantwort zählen wir die Impulse
der 64 Zellen des zweiten Teils. Als Vorlagen dienen die Antworten
nach dem linken und dem rechten Rechteck in der geübten Höhe.
Wir verschieben das Rechteck bei neuen Prüfungen eine Zeile nach
oben und unten. Für jede Höhe müssen die beiden Antworten der jeweils
eigenen Vorlage näher sein als der anderen. Maß ist die Summe der
quadrierten Differenzen pro Zelle. Gleichstand zählt als Fehler.
Diesen Vergleich führt die Auswertung außerhalb des Netzes durch.

**Was in der Motorik zählt.** Eine stabile Wahl verlangt zwei
verschiedene eindeutige A/D-Ausgaben für links und rechts, in allen
drei Höhen mit derselben Zuordnung. Beide Zuordnungen sind zulässig.
Der Decoder gewichtet die Impulszahl und entscheidet bei Gleichstand
nach dem eindeutig ersten Impuls. Eine entschiedene Wahl kann
daher auch bei zwei aktiven Motorzellen vorkommen.

| Eingriff und Messpunkt | Kontrolle | Eingriff | Differenz in Prozentpunkten und 95-%-Intervall | Starts besser / gleich / schlechter |
|---|---:|---:|---:|---:|
| Handlungskopie verstärkt, Hinweis nach 16 ms ablesbar | 76,56 % | 76,82 % | +0,26 [−1,56 bis +2,08] | 2 / 20 / 2 |
| Gegenhemmung, genau eine Motorzelle beim Hinweis aktiv | 16,32 % | 45,66 % | +29,34 [+18,40 bis +41,15] | 18 / 6 / 0 |
| Starke Brücken von Teil 1 nach 2, Hinweis nach 16 ms ablesbar | 74,22 % | 79,17 % | +4,95 [−5,47 bis +15,10] | 11 / 7 / 6 |
| Starke lokale Schleifen in Teil 2, Hinweis nach 80 ms ablesbar | 6,25 % | 9,38 % | +3,13 [−5,21 bis +13,54] | 2 / 21 / 1 |

Beim Übergang von 32 auf 64 starke Brücken in Teil 1 wird jeweils
die Stärke mit einem lokalen Kontakt derselben Quelle getauscht.
In Teil 2 wird umgekehrt ein lokaler Kontakt bevorzugt. Die beiden
anderen Eingriffe verändern die Gesamtstärke auf den jeweiligen
Wegen. Die Gewichte der projizierten Handlungskopie wechseln von 0 auf
1,5, die Gegenhemmung von 0 auf 2. Dies prüft die Beiträge der
Wege im gemeinsamen Netz. Für die Funktionsfragen nach korrekter
Vorhersage und Auswahl sind die Aufgaben aus Abschnitt 1 maßgebend.

Die Mittelung erfolgt je Start über alle acht Hintergründe des
jeweiligen Eingriffs. Die Referenz bleibt dabei außen vor. Mit
Gegenhemmung stieg die Zahl der Prüfungen mit genau einem aktiven
Motorkanal von 188 auf 526 unter je 1.152 Hinweisprüfungen. Die Zahl der dekodierten
Wahlen stieg nur von 988 auf 1.014. Die über Bildhöhen stabile
Wahl direkt beim Hinweis sank von 28 auf 26 von je 192 Konfigurationen.
**Weniger Konkurrenz bedeutet hier noch keine bessere Unterscheidung.**

Über alle 384 Kombinationen waren nach 16 ms 76,7 % der verschobenen
Hinweispaare intern unterscheidbar, nach 80 ms 7,8 %. Beim Folgebild
nach 16 ms trafen zehn Kombinationen eine stabile A/D-Wahl. In allen
60 zugehörigen Prüfungen feuerten beide Motorzellen. Nach 80 ms gab
es keine stabile Zuordnung. Die zusätzliche Referenz erreichte intern
58,3 % bzw. 4,2 % und zu beiden Zeitpunkten keine stabile Wahl.

## 3. Kann eine längere Membranzeit den Hinweis erhalten?

[Nachprobe](sensory_model/REGION_DELAY_PLAN.md) ·
[Auswertung](sensory_model/region_delay.py) ·
[192 Protokolle](sensory_model/results/region-delay.json.gz)

In 24 weiteren Starts mit allen vier Eingriffen blieben beim Abruf
Zellen und Gewichte dieselben. Nur während der Pause erhöhten wir auf
einer Kopie die Membranzeit des Kerns von 20 auf 40 ms. Auf zwei
anderen Kopien setzten wir jeweils 192 lokale Verbindungsgewichte
in Teil 2 oder 4 vorübergehend auf null. Bereits abgesendete Impulse
behalten dabei ihre Amplitude. Vor dem Folgebild stellten wir die
Parameter wieder her. Jede Bedingung wurde zusätzlich mit Netzen
geprüft, die dieselben Bilder mit festen Gewichten erlebt hatten.

| Pause | Paarlernen, 16 ms | Paarlernen, 80 ms | Feste Gewichte, 16 ms | Feste Gewichte, 80 ms |
|---|---:|---:|---:|---:|
| Unverändert | 33 / 48 | 2 / 48 | 35 / 48 | 1 / 48 |
| Längere Membranzeit | 43 / 48 | 18 / 48 | 43 / 48 | 16 / 48 |
| Lokale Kontakte in Teil 2 stumm | 31 / 48 | 1 / 48 | 29 / 48 | 1 / 48 |
| Lokale Kontakte in Teil 4 stumm | 32 / 48 | 2 / 48 | 35 / 48 | 1 / 48 |

Die längere Membranzeit erhöhte die Unterscheidbarkeit nach
80 ms bei lernenden Netzen um **33,33 Prozentpunkte** [16,67 bis
50,00]. Zehn Starts gewannen, 14 blieben gleich. Mit festen Gewichten
lag der Unterschied ebenfalls bei +31,25 Punkten [14,58 bis 50,00].
Damit kann ein erheblicher Teil der Leistung schon aus der Dynamik
der Zellen entstehen. Beim Vergleich der beiden gleich großen
Eingriffe an lokalen Kontakten beträgt der Unterschied −2,08 Punkte
[−12,50 bis +6,25]. Die Zahl der gesperrten Kontakte ist gleich,
ihre Wirkung auf den Empfänger kann sehr verschieden sein.

**Die Information hängt von der Auslese ab.** Zusätzlich haben wir
nach der ersten Auswertung die Membranpotentiale der 64 Zellen direkt
vor dem Folgebild betrachtet. Eine private Kopie jeder Zelle wird
bis zur letzten Mikrosekunde der Pause fortgeschrieben. Auf den
unveränderten, zuvor lernenden Netzen waren nach 80 ms alle 48 Paare
an den exakten Spannungen zu unterscheiden. Auf 0,1 gerundet blieben
40 Paare, in den Impulszahlen beim Folgebild zwei. Die mittlere
quadratische Abweichung mit anschließender Wurzel, je Start über alle
Zellen und drei Lagen berechnet, sank von 0,3642 nach 16 ms auf 0,0148
nach 80 ms. Bei verlängerter Membranzeit blieben 0,1064 nach 80 ms.
Die exakte Auslese in einer deterministischen Umgebung kann sehr
kleine Restspannungen ausnutzen. Sie belegt keine robuste Erinnerung
im Verhalten. Nur Start 32702 erreichte eine stabile dekodierte
Wahl nach 80 ms bei verlängerter Membranzeit. Das gelang auch ohne
Lernen. In drei der sechs Prüfungen feuerten beide Motorzellen.

**Korrektur der Zeitgrenze.** Beim ersten Lauf der Nachprobe fiel
auf, dass die Restspannungen selbst im langsamen Arm über den
zusätzlichen Abstand von 64 ms mit der kurzen Zeitkonstante abnahmen.
Der Ereignissimulator vermerkt bei Stille die Zeit des letzten
verarbeiteten Ereignisses. Die alte Diagnose hatte die Membranzeit
an diesem früheren Zeitpunkt zurückgestellt. Wir haben die
[optionale Diagnose am Fensterende](../Modell/src/model.rs)
ergänzt und mit einem [unabhängig berechneten Abklingverlauf](../Modell/tests/checkpoint_dynamics.rs)
geprüft. Sie schließt die Zeit bis zur letzten Mikrosekunde des
Beobachtungsfensters ohne künstliche Eingabe ab. Alle 192 Protokolle
wurden neu berechnet. Die 144 ohne Zeitwechsel blieben identisch,
die 48 mit Zeitwechsel änderten sich. Die Tabelle enthält ausschließlich
den korrigierten Lauf. Der bestehende Aufruf zum letzten Ereignis
und die laufende Simulation bleiben verfügbar wie zuvor.

## 4. Reichen 64 gezielt veränderte Zellen?

[Plan der Ortskontrolle](sensory_model/REGION_LOCAL_PLAN.md) ·
[Prüfer](sensory_model/region_local.py) ·
[120 Protokolle](sensory_model/results/region-local.json.gz) ·
[Grafikprogramm](sensory_organization/region_test_figure.py)

![Nach 80 ms bleiben im zweiten Teil 20 von 48 Hinweispaaren bei lokaler und vier bei verteilter Verlängerung der Membranzeit erkennbar.](sensory_organization/figures/region-test.svg)

Mit 24 weiteren Starts haben wir jeweils 64 Zellen ausgewählt.
In einem Arm lagen alle im zweiten Teil, im anderen je 16 in jedem
Teil. Das vorab bestimmte Maß im zweiten Teil stieg nach 80 ms von
4 auf **20 von 48 Paaren**, um 33,33 Prozentpunkte [16,67 bis 52,08].
Elf Starts gewannen, zwölf blieben gleich, einer verlor. Mit
langsamerer Dynamik im gesamten Kern waren es dort 21 von 48.

Der Messort ist entscheidend. Die Veränderung in Teil 2 verbesserte
nach 80 ms ausschließlich dessen eigene Anzahl erkennbarer Paare
gegenüber der unveränderten Schaltung. Die gleiche Behandlung von
Teil 4 hob den Wert dort von einem auf zwölf Paare. Über alle Teile
zusammen lag der Unterschied zwischen lokaler Veränderung in Teil 2
und verteilter Änderung bei +7,29 Punkten [0,00 bis 15,10].
Der Vorteil für das Gesamtnetz ist damit unsicher. Keine der fünf
Varianten erreichte bei 80 ms eine stabile dekodierte Tastenwahl.
Die Ergebnisse stützen regionale Unterschiede in der zeitlichen
Integration. Ein eigenständig entwickeltes Arbeitsgedächtnis ist
damit noch offen.

## 5. Folgerung für die nächste Architektur

1. **Handlungswahl und Auslassung gemeinsam prüfen.** Die
   Gegenhemmung wirkt bei Konkurrenz. Eine zusätzliche gelernte
   Unterdrückung für fehlende Ziele ist wegen der unterschiedlichen
   Fehlerbilder eine sinnvolle Gegenprobe.
2. **Variable Zeitfenster prüfen.** Getrennte schnelle und langsame
   Empfänger in derselben Aufgabe gegen das beste einheitliche
   Zeitfenster antreten lassen. Verspätungen einschließlich bisher
   unbekannter Zwischenwerte testen. Der starke Einbruch bei 150 µs
   macht starre Verzögerungen für wechselnde Aufgaben riskant.
3. **Den erhaltenen Hinweis nutzbar machen.** Zuerst eine lernfähige
   Projektion von der langsameren Zellgruppe zur Auswahl unter
   identischem Kontaktbudget gegen eine verteilte Projektion testen.
   Die zwei gegensätzlichen Zielbelegungen müssen auf neuen
   Darstellungen zu jeweils angemessenen Handlungen führen. Die
   nachträgliche Auslese der Spannungen darf kein Eingang werden.

Jede der sechs Reihen verwendet eigene 24 Startwerte. Die Zahl der
Prüfungen ist keine Zahl unabhängiger Netze. Die Intervalle in den
Abschnitten 2 bis 4 beruhen auf 100.000 gepaarten Ziehungen ganzer
Starts. Sie sind beschreibend und nicht für die Gesamtheit aller
Vergleiche korrigiert. Die nachfolgenden Eingriffe wurden jeweils
erst nach dem vorherigen Ergebnis festgelegt. Die Abstände in den
beiden Aufgabentypen folgen unterschiedlichen Zeitplänen.

## Reproduktion

Die drei Aufgaben in Abschnitt 1 haben eigene Anleitungen im
jeweils verlinkten Bericht. Für Abschnitte 2 bis 4 aus `research`
mit Python und NumPy auswerten. Nur die Grafik benötigt Matplotlib.

```sh
python3 -B -m sensory_model.region_joint
python3 -B -m sensory_model.region_delay
python3 -B -m sensory_model.region_local
python3 -B -m unittest sensory_model.test_region_joint
python3 -B -m sensory_organization.region_test_figure
```

Ein kompletter neuer Simulationslauf erfordert zusätzlich den
[festgeschriebenen NERVA-Stand](sensory_model/build.py) im
benachbarten Git-Repository und Rust mit lokal zwischengespeicherten
Abhängigkeiten. Die Programme vergleichen neu berechnete Datensätze
mit den Archiven und lehnen Abweichungen ab. Die Befehle starten
keine virtuelle Maschine.

```sh
export CARGO_TARGET_DIR="$PWD/target/region-joint"
python3 -B -S -m sensory_model.build --offline --region-joint --test
for test in region_joint region_delay region_local
do
  python3 -B -m "sensory_model.$test" \
    --binary "$CARGO_TARGET_DIR/release/examples/region_joint" --workers 6
done
```
