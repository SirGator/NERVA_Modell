# Vorabfestlegung · Gezielte Hemmung nach Erholung der Auslöser

Der [Versuch zur zweiten Handlung](motor_return.md) zeigt, wie die
Sperrzeit allein eine scheinbar gezielte Reaktion auf eine unerwartete
Lampe erzeugen kann. Wir verkürzen die Sperrzeit beider
Antwortauslöser auf 1.200 µs und prüfen nach vollständiger Erholung
der Motorzellen. Kann ein zusätzlicher gelernter Weg Wiederholungen
unterdrücken und die Reaktion auf eine andere Lampe durchlassen?
Genügt dafür bereits eine einfache motorische Rückkopplung?

## Zusätzliche Region und Vorserie

Die [neue Schaltung][engine] fügt 16 hemmende Zellen mit je 32
lernenden Eingängen aller Lampenzellen hinzu. Jede Motorzelle der
beiden Antwortgruppen erregt über einen eigenen Kontakt nach 200 µs
eine dieser Zellen. Während der acht isolierten Zielübungen lernt
die neue Region so aus den tatsächlichen Motorspikes. Sie erhält
keinen eigenen Zielimpuls. Ihre hemmenden Ausgänge bleiben während
der Übung auf Gewicht null. Alle 964 Zellen und 19.536 Kontakte
verwenden dieselbe NERVA-Ereigniswarteschlange.

Im Test trennen wir die 16 motorischen Eingänge der hemmenden
Zellen durch Nullsetzen ihrer Gewichte. Die gelernten sensorischen
Kontakte können die Hemmung jetzt allein auslösen. Jede dieser
Zellen hemmt nach 8.500 µs die ihr zugeordnete Motorzelle. Das
Gewicht beträgt 4 vor räumlicher Abschwächung, die Schwelle der
hemmenden Zelle 0,9. Keine Gewichtsänderungen während der Prüfung.

Die [Vorserie](results/inhibition-estimates.json.gz) umfasst acht
Starts und 15 Varianten. In 44/96 neuen Fällen gelingt die unten
beschriebene Folge mit lokaler Hemmung, ebenso häufig mit bloßer
motorischer Rückkopplung. Ohne lernende Eingänge bei getrenntem
Motorweg, bei ausgeschalteten Ausgängen oder bei vertauschten
Hemmzielen sind es jeweils null. Diese Starts bleiben außerhalb
der Hauptprüfung.

## Acht Bedingungen

* **Lokal** verwendet die gelernte sensorische Projektion wie oben.
* **Fest** hält alle 512 sensorischen Kontakte der Zusatzregion auf
  ihrem Anfangsgewicht von 0,001. Der motorische Eingang fällt im
  Test ebenfalls weg.
* **Gekreuzt** behält die gelernten Gewichte. Die 16 hemmenden
  Ausgänge treffen die jeweils andere Antwortgruppe an der
  entsprechenden Position.
* **Rückkopplung** hält die sensorischen Gewichte auf 0,001 und
  lässt den erregenden Weg von der Motorik zur Hemmung im Test aktiv.
* **Entwickelt** kombiniert die lokale Hemmung mit den
  [aus Bewegungsaktivität entwickelten Eingangsbündeln](formation.md).
* **Entwickelt mit Rückkopplung** verwendet dieselben Bündel und
  die reine motorische Rückkopplung.
* **Gemischt** kombiniert lokale Hemmung mit dem Tausch nach
  unabhängig gemischten Aktivitätsgeschichten der Bewegungsquellen.
* **Verstärkt** verwendet lokale Hemmung und die unveränderte
  zufällige Verteilung bei Kontaktstärke 0,160.

## Vollständige Folgen und Vergleiche

Jede Eingabe wird auf sieben eingefrorenen Kopien geprüft.
Ohne Lampenreiz müssen die richtige erste Bewegung bis 3.300 µs
und genau die passende zweite Bewegung zwischen 3.301 und 5.199 µs
erfolgen. Für jede der Zeiten 12.000, 14.000 und 16.000 µs prüfen
wir die erwartete und die entgegengesetzte Lampe. Bei der erwarteten
muss der Verlauf der Antwortauslöser bis zum Ende bei 64 ms exakt
gleich bleiben. Bei der anderen muss innerhalb von 2.500 µs genau
die andere Antwort hinzukommen. Der gesamte Verlauf vor dem Reiz
muss jeweils identisch sein. Nur wenn alle sieben Verläufe für
**beide** Lampenbelegungen stimmen, zählt ein Fall.

Die [32 neuen Starts](inhibition_confirmation.py) 30320 bis 30351
umfassen je acht Bedingungen, zwei erste Motorbelegungen, zwei
Belegungen der Antwort und zwei entgegengesetzte Lampenbelegungen.
Das ergibt 2.048 Simulationen. Je Bedingung zählen wir 48 neue
Fälle pro Start einschließlich aller Fehlschläge und stillen Verläufe.
Die drei vorab festgelegten Differenzen sind

1. Lokal gegenüber fest,
2. lokal gegenüber motorischer Rückkopplung,
3. entwickelt gegenüber gemischt.

Für jeden Vergleich ziehen wir mit NumPy `default_rng(20261230)`
99.999-mal vollständige Starts in aufsteigender Startreihenfolge
mit Zurücklegen. Wir verwenden zweiseitige Perzentilintervalle mit
Abdeckung 1 − 0,05/3. Bei den Vergleichen eins und drei gilt eine
Untergrenze über fünf Prozentpunkten als praktisch bedeutsamer
Vorteil. Bei Vergleich zwei stützt ein vollständig innerhalb von
±3 Prozentpunkten liegendes Intervall ähnliche Leistung auf dieser
Aufgabe. Ein Intervall jenseits dieses Bereichs stützt einen praktisch
bedeutsamen Unterschied. Alle anderen Lagen bleiben unentschieden.
Weitere Vergleiche, Einzelzeiten und alle vier Kombinationen pro
Ansicht sind beschreibend. Kein Nachziehen weiterer Starts.

~~~sh
export OPENBLAS_NUM_THREADS=1
python3 -B -m sensory_organization.inhibition_confirmation /tmp/inhibited.json.gz \
  --binary target/release/examples/sensory_organization --folder /tmp/nerva-inhibited \
  --jobs 8 --estimates /tmp/inhibited-estimates.json.gz
~~~

[engine]: https://github.com/SirGator/NERVA_Modell/blob/1688932936445b78dd61593222e4bc0860ee6d8a/research/examples/sensory_organization/forecast/return_path/inhibition.rs
