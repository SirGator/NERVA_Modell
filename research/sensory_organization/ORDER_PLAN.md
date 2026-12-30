# Vorabfestlegung · Reihenfolge vollständig gezeigter Bilder

Die [Entwicklung](full_frames.md) legt eine prüfbare Vermutung nahe.
Wenn dieselbe Zelle schnelle und langsame Eingänge erhält, können
verzögerte Impulse aus dem ersten Bild mit frühen Impulsen des zweiten
zusammentreffen. Verbessert das die Reihenfolgeerkennung? Und bleibt
ein möglicher Vorteil auf neuen Darstellungen erhalten?

## Feste Bedingungen

Vor dem ersten Lauf der Starts 29300 bis 29339 sind
[Schaltung][engine], [Versuch](order_confirmation.py) und
[Messung](order_task.py) festgelegt. Die vier Hauptbedingungen
benutzen die Einstellung `relay30-split` mit zwei Hemisphären und
zwei zusätzlichen Regionen. Die regionalen Laufzeiten von 240 und
960 µs werden auch in umgekehrter Verteilung geprüft. Nur die
motorischen Synapsen lernen. Die Gruppen besitzen paarweise dieselben
Quellen, unabhängige Gewichte und je acht Zellen.

Der Unterschied liegt in der Verteilung der sensorischen Laufzeiten
von 350 und 1.550 µs. Pro Elektrode sind es immer je 15 Verbindungen.
Entweder hat jede Empfängerzelle acht Kontakte jeder Dauer oder alle
16 Kontakte derselben Dauer. Die unabhängige Graphprüfung verlangt
gleiche Kontaktendpunkte, Polaritäten und regionale Laufzeiten
innerhalb jedes Vergleichs. Der Mittelwert der motorischen Aktivität
ist eine zusätzliche Messgröße. Die Entwicklung wählte ein Paar mit
ähnlichen Werten aus. Die künftige Aktivität ist frei.

Die Übung umfasst alle acht gerichteten Schritte auf dem
[Zeichenkreis](order.md) in drei Ansichten, drei Runden und zwei
entgegengesetzten motorischen Zuordnungen in getrennten Netzen.
Jedes Bild löst 24 Impulse aus, das zweite folgt nach 1,2 ms.
Getestet wird auf eingefrorenen Kopien mit den drei Übungsansichten
und den drei neuen Darstellungen `zoom2`, `joint`, `bold`.
Kein Zeichen, keine Richtung, kein Ziel und kein Messergebnis wird
über einen weiteren Kanal an das Netz übergeben.

## Zwei Hauptvergleiche

Die Messgröße ist der Anteil vollständig richtiger Gruppen aus
zwei aufeinanderfolgenden Kanten, jeweils in beiden Richtungen
und unter beiden Zuordnungen. Alle acht Wahlen müssen stimmen.
Pro Ansicht werden vier überlappende Gruppen geprüft. Ein einzelnes
Bild oder die ungeordnete Vereinigung reicht für keine Gruppe.
Stille und Gleichstände sind Fehler.

Je Start mitteln wir die Gruppen und beide Orientierungen der
regionalen Laufzeiten, dann bilden wir die Differenz zwischen
gemischten und einheitlichen **sensorischen** Laufzeiten pro Zelle.

1. Erwerb auf den Übungsansichten.
2. Übertragung auf die drei neuen Darstellungen.

Beide vergleichen dieselben 40 vollständigen Starts. Es gelten
zweiseitige 97,5-%-Perzentilintervalle mit 99.999 Ziehungen ganzer
Starts in aufsteigender Nummerierung und NumPy `default_rng(20261230)`.
Eine untere Grenze über fünf Prozentpunkten gilt als deutlicher
Vorteil. Bei einer gesamten Spanne innerhalb ±5 Punkten bleibt der
Effekt in dieser Aufgabe klein. Weitere Fälle bleiben offen, wenn
die Obergrenze keinen klaren Nachteil unter −5 Punkten anzeigt.
Die Aussagen gelten für dieses feste Bildermaterial und die
vorgegebene Schaltung.

## Kontrollen

- Einzeln gezeigte Bilder, die gleichzeitige Vereinigung und eine
  richtungsblinde Aufteilung derselben 48 Impulse auf zwei Zeitpunkte
  müssen jeweils null vollständige Gruppen der Kreisaufgabe liefern.
  Auch bei eingefrorenem Lernen darf kein vollständiger Wechsel gelingen.
- Das Netz wird mit halbem und doppeltem Bildabstand getestet. Die
  Zeitkonstanten und Laufzeiten bleiben dabei unverändert.
- Drei weitere Bedingungen verwenden beide Laufzeiten an jeder Zelle
  und die ursprüngliche Zuordnung der beiden Zusatzregionen. Sie
  prüfen richtungsblinde Übung, vollständig festgesetzte Gewichte
  und die leichtere Einteilung nach der Identität des ersten Bildes.
- Als Ergänzungen berichten wir Einzelwahlen, Paare, ganze Kreise,
  motorische Aktivität, Stille und Sättigung. Ihre 95-%-Intervalle
  sind beschreibend. Technische Abweichungen werden auf denselben
  Eingaben untersucht. Es werden keine Starts nachgezogen.

Insgesamt entstehen 40 × 7 × 2 = 560 Simulationen. Es gibt keine
Anpassung anhand dieser Ergebnisse.

~~~sh
export OPENBLAS_NUM_THREADS=1
python3 -B -m sensory_organization.order_confirmation /tmp/order.json.gz \
  --binary target/release/examples/sensory_organization \
  --folder /tmp/nerva-order --jobs 6 --estimates /tmp/order-estimates.json.gz
~~~

[engine]: https://github.com/SirGator/NERVA_Modell/tree/d7fb4666ff769900344d741f158f70d14408933c/research/examples/sensory_organization
