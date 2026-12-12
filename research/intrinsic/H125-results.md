# H125 · Welchen Anteil hat der Strom jeder Motorzelle?

Wird in der separaten Motorrechnung der aufgebaute Strom
weggelassen, ändert sich in **allen zwölf Prüfungen der beiden
geregelten Gruppen schon die erste freigegebene Wahl**. Ein
gemeinsamer Mittelwert für die 29 Zellen ändert mindestens eine
Wahl in zehn dieser zwölf Prüfungen. Bei der Kontrolle ohne
Regelung blieben alle sechs Verläufe gleich.

[Vorabplan nach H124](H125.md) · [Gastversuch](H124-results.md) ·
[Auswerter](regulate_contrast.py) ·
[Lean](https://github.com/SirGator/NERVA_Math/blob/14c2f8b3588ca7352727e036cda8a6f7a9a6260a/research/validation/CheckTerminalMeanCurrent.lean)

## Die erste abweichende Taste begrenzt die Aussage

Für alle 18 Prüfungen aus H124 reproduzierte die getrennte
Rechnung die ursprünglichen Impulse und Entscheidungen sowie
522 vollständige Motorendzustände. Am Start waren alle 29 Zellen
jedes der drei Endstände auf 82,4 Sekunden fortgeschrieben. Nur
in Kopien für den Nachlauf ersetzten wir den Strom vor der
gesperrten Vorschau. Die übrigen Größen jeder Zelle blieben
erhalten. Die Mittelwerte von 0, 4,23214 und 4,95654 wurden aus
den gespeicherten Werten berechnet und auf f32 gerundet.

Ohne Strom ersetzte bei den acht geregelten Prüfungen mit
sichtbarer Vorschau Stille das anfängliche Enter. Bei den vier
mit leerer Vorschau ersetzte I das T. In der Kontrollgruppe war
der Strom schon null. Beide Eingriffe erhielten dort sogar
die Endzustände exakt.

Erste Änderung zur Originalwahl ab eins in jeder Prüfung bei
einheitlichem Mittelstrom. Jede Zelle der Tabelle zeigt den
Versuch für den Inhalt und den für den Pfad.

| Rate beim Üben | Display | Show | Show nach leerer Vorschau |
|---|---|---|---|
| aus | keine / keine | keine / keine | keine / keine |
| 0,1 | 2 / 2 | 2 / 2 | keine / keine |
| 1 | 2 / 2 | 1 / 1 | 2 / 1 |

Bis einschließlich der ersten geänderten eigenen Wahl stehen
die gleichen Eingänge zur Verfügung. Danach könnten sich sowohl
die Kopie der eigenen Taste als auch das Bild ändern. Bei der
Frage nach **Unterschieden zwischen den Aufträgen** endet die
Auswertung spätestens mit der ersten verschiedenen Wahl im
Originalpaar. Wir schneiden früher ab, falls eine alternative
Wahl schon vorher von ihrem eigenen Original abweicht. Die
betreffende Wahl selbst zählt jeweils mit.

Bei den ursprünglichen Strömen gab es in beiden geregelten
Gruppen drei von drei verschiedenen Paaren. Bei Nullstrom gab es
bis zur ersten eigenen Abweichung keine verschiedene Wahl. Bei
Mittelstrom unterschied sich je Gruppe nur das Paar mit leerer
Vorschau in der jeweils noch vergleichbaren Zeit.

* Bei Rate 0,1 blieb dort die gesamte jeweilige Folge erhalten.
  Im fünften Fenster wählte der eine Zweig W, der andere blieb still.
* Bei Rate 1 unterschieden sich die beiden Zweige nach Mittelung
  bereits bei der ersten Wahl mit T und I. Im Original unterschieden
  sie sich erstmals im vierten Fenster mit P und Stille.

Die Beobachtungszeiten sind damit ungleich. Insbesondere endet
der Vergleich bei Nullstrom nach einer einzigen freien Entscheidung.
Daraus lässt sich keine sinkende Fähigkeit zur Wortunterscheidung
über acht Entscheidungen ableiten.

## Ankünfte bis zum Ende künstlich festhalten

Die folgenden Zahlen beschreiben nur die abgetrennte Rechnung bei
festen Originalankünften für alle 48 freien Fenster pro Gruppe.
Nur die erste Zahlenspalte entspricht tatsächlich gesendeten Tasten.

| Rate beim Üben | Original | Nullstrom | Mittelstrom |
|---|---:|---:|---:|
| aus | 2 | 2 | 2 |
| 0,1 | 25 | 11 | 22 |
| 1 | 41 | 3 | 38 |

Die Zahl der gewählten Tasten bleibt bei konstantem Mittelstrom
nahe am Original. Die konkrete Tastenfolge kann trotzdem schon
mit der ersten Entscheidung abweichen. Der Versuch isoliert die
Wirkung des gespeicherten Stroms unter der jeweiligen Vorgeschichte.
Er prüft weder ein erneutes Training noch eine semantische Fähigkeit.

## Warum ein gleicher Gesamtstrom nicht reicht

Lean zeigt für identische Zellparameter und ein gemeinsames
Zeitintervall vor der Schwellenentscheidung, dass die Summe der
Potentiale bei gleichem Gesamtstrom erhalten bleibt. Jede Zelle
behält ihren jeweiligen Startwert und Eingang. Bei 29 Zellen aus
Ruhe und 10 ms Integration lässt sich die Zahl der Impulse durch
Mittelung in beide Richtungen verändern. Das Beispiel verwendet
24 und 0 an den ersten zwei Zellen, sonst 12. Der Mittelwert
ist 12. Nur die beiden ersten Zellen erhalten Kontakte zu je 3/160.

| Ankünfte je erster und zweiter Zelle | Ursprüngliche Impulse | Nach Mittelung |
|---:|---:|---:|
| 45 | 1 | 0 |
| 50 | 1 | 2 |

Das ist ein Gegenbeispiel in reeller Arithmetik für einen
einzelnen Takt. Es sagt keine konkrete Wahl im gesamten Fenster
voraus. Der Nachlauf verwendet die gespeicherten Gleitkommawerte.

## Wiederholung

B und M sind das geprüfte Archiv und die getrennte Motorrechnung
aus H124. C ist ein neuer privater Ausgabeordner. Die Auswertung
braucht keinen laufenden Gast. Es gibt keine neuen Kamerabilder.

```bash
umask 077
python3 -B -m intrinsic.regulate_contrast "$B" "$M" "$C"
```
