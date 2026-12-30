# Erhalten Hemisphären die Wirkung einer früheren Bildfolge?

Die [Sensory-Auswahlaufgabe](../sensory_organization/confirmation.md)
ergab keinen gesicherten Vorteil für 16 Teile oder für eine
Schichtstruktur. Nun vergleichen wir die [reguläre visuelle
Schaltung](../../Modell/README.md) mit 13 Varianten ihrer inneren
Verdrahtung. Wir prüfen, wie oft eine Bildreaktion nach zwei
Lernabschnitten eindeutig der ersten Erfahrung zugeordnet
werden kann. Eine richtige Taste ist bei dieser Aufgabe nicht
definiert.

## Versuchsaufbau

Wir verwenden die neuen Starts 31720 bis 31743. Je Start gibt
es beide Architekturprofile mit expliziter Paarregel ohne
Neuromodulation, Entwicklung, Homöostase oder Rückmeldung.
Bilder, Sensor und Ausgangskanäle entsprechen dem
[Gewichtsversuch](VISUAL_PLACEMENT_PLAN.md). Die Reihenfolge
ist innerhalb jedes Vergleichs identisch. Ziel, Name und
Bewertung des Bildes sind dem Netz unbekannt.

Die [Aufteilung](../../Modell/src/model/hemispheres.rs) verändert
nur Ziele der 1.024 inneren Kontakte. Jede der 256 Kernzellen
behält vier ausgehende Kontakte mit denselben Kennungen,
Anfangsgewichten und Laufzeiten. Die vollständigen 3.072
Sehkontakte und 840 Motorkontakte bleiben unverändert.
Eine eigene Zufallsfolge mischt die Zellen vor der Aufteilung.
Die Grenzen gelten nur beim Aufbau. Bei den hier untersuchten
festen Graphen bleiben alle vier Verbindungen pro Zelle
plastisch. Die vorhandene Regel wertet die Quellpolarität aus.

* Das ursprüngliche räumliche Modell bleibt die praktische
  Referenz. Für kontrollierte Teilungsvergleiche verwenden
  wir zusätzlich denselben neuen Aufbau mit einer einzigen
  ungeteilten Gruppe. Er verwendet wie alle folgenden
  Varianten zyklische Abstände auf einer gemischten Rangfolge.
* Wir vergleichen 1, 2, 3, 4, 6, 8 und 16 möglichst gleich
  große Teile. Bei mehreren Teilen geht je Zelle ein Kontakt
  in den nächsten Teil eines gerichteten Rings. Bei drei
  und sechs Teilen unterscheiden sich die Größen um höchstens
  eine Zelle.
* Bei vier Teilen prüfen wir zusätzlich null und zwei
  Brücken pro Zelle. Bei einer Brücke vergleichen wir die
  gemischte lokale Verschaltung mit vier Schichten oder vier
  Zellgruppen je Teil. Schichten geben alle lokalen Kontakte
  an die nächste Schicht im Umlauf. In Zellgruppen bleiben
  zwei lokal, einer geht in die nächste Gruppe.
* Bei zwei Teilen prüfen wir zusätzlich 64 und 192 Zellen
  in beiden Anordnungen mit je einer Brücke pro Zelle.

Die tatsächlich wirksame Übertragung hängt von der Entfernung
der neuen Ziele ab. Die hippocampalen Freisetzungsprofile
werden anhand der neuen Endpunkte gebildet. Bei ungleichen
Gruppengrößen kann die Zahl der eingehenden Kontakte variieren.
Die Vergleiche gelten für die gesamte so gebildete Schaltung.

## Übung und Auswertung

Ein Block enthält viermal i und m in den drei Übungsansichten
in wechselnder Reihenfolge, ein zweiter viermal c und x.
Beide Blöcke enden mit zwei schwarzen Fenstern. Wir prüfen
beide Reihenfolgen. Ab derselben Initialisierung lernt jeweils
eine Kopie in keinem Block, nur im ersten, nur im zweiten oder
in beiden. Sämtliche Kopien sehen beide Blöcke vollständig.
Nach der letzten Bildfolge verlängern wir die Pause bei
eingefrorenen Gewichten auf fünf Sekunden.

Jedes Zeichen wird auf einer eigenen Kopie in den drei
ungeübten Ansichten zoom2, joint und bold geprüft. Für jeden
Block gibt es damit 24 Starts mal zwei Reihenfolgen mal sechs
Bilder, insgesamt 288 Fälle je Aufbau und Profil. Wir zählen
die Kernimpulsfolge einschließlich Zellkennung und Zeitpunkt.
Motorimpulse und Tasten werden getrennt ausgewertet.

Ein eindeutiger Erhalt verlangt in einem Bild des ersten Blocks

1. eine andere Antwort nach Lernen allein im ersten Block
   als nach vollständiger Übung ohne Gewichtsänderungen,
2. auch eine andere Antwort als nach Lernen allein im zweiten,
3. exakt dieselbe Antwort nach Lernen in beiden Blöcken wie
   nach Lernen allein im ersten.

Wir berechnen dasselbe für Bilder des zweiten Blocks mit
vertauschten Rollen. Wir zählen auch erhaltene einzelne
Unterschiede der Impulsfolgen. Ein hinzugekommener Impuls
muss bei gleicher Zelle und Zeit auch gegenüber der Kontrolle
mit dem jeweils anderen Block hinzukommen. Für fehlende
Impulse gilt die umgekehrte Bedingung.

## Kriterien vor den neuen Starts

Die offene Vorserie 31710 bis 31712 ergab in der kortikalen
Schaltung bei vier Teilen mit Zellgruppen fünf eindeutige
Erhalte unter 36 Fällen, bei vier gemischten Teilen vier und
bei einem gemischten Teil drei. Im hippocampalen Profil
waren es eins, zwei und zwei. Für die neuen Starts prüfen wir
pro Profil zwei Vergleiche im Kern.

* Vier gemischte Teile gegenüber einem gemischten Teil.
* Vier Teile mit Zellgruppen gegenüber vier gemischten Teilen.

Ein Vorteil erfordert mindestens fünf Prozentpunkte mehr
eindeutig erhaltene Fälle bezogen auf alle 288 Bilder, einen
Vorsprung auf mindestens zwölf Starts und höchstens drei
Prozentpunkte Rückgang bei der eindeutigen Übernahme der
zweiten Übung sowie bei der Zahl der durch die erste Übung
allein veränderten Antworten. Wir berichten die gepaarten
Unterschiede je Start. Die übrigen Vergleiche sind beschreibend.
Die Wiederholungen mit denselben Bildern sind keine neuen
unabhängigen Bildstichproben.
