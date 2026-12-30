# Erreicht der Rundungsverlust auch den räumlichen Kern?

In der [VGA-Sitzung](visual_guest.md) auf Start 42 fielen
schon im ersten 50-ms-Fenster 408.656 einzelne Lernbeiträge
an. Die Dreifaktorregel mit direkter Speicherung änderte
kein Gewicht, die Regel mit Restbeträgen änderte Gewichte
108 Mal. Wir prüfen, wie häufig dieser Befund bei anderen
Anfangswerten und anderer innerer Verschaltung eintritt.

## Fester Aufbau

Wir verwenden genau das erste P6-Bild des VGA-Gastes. Die
Prüfsumme der gesamten Datei lautet
`796029bc04b8131b7ec77a1ae93e502ea91e53832aac31c4bcdc54ba2c9de77d`.
Wir lesen es mit der normalen Bildfunktion der Anwendung ein.
Das erste Modellfenster endet vor einer Rückmeldung ausgeführter
Tasten. Wir benötigen deshalb für diese Einzelmessung weder Gast
noch Tastatur. Alle Optionen, die Modellkonstruktion, das
50-ms-Fenster und die Gewichtsbilanz sind dieselben wie im
laufenden Modell.

Eine Gegenprobe muss für Start 42 in beiden Verfahren
die erste Messung im Gast wiederholen. Wir vergleichen
die Anzahl an Sensorimpulsen, die Anzahlen je Kernzelle
und Motorkanal, die Tastenauswahl und alle beobachteten
Lernbeiträge je Kontakt.

## Neue Starts und Vergleiche

Die 24 Starts 31800 bis 31823 durchlaufen vier Schaltungen.
Wir verwenden das hippocampale Profil mit Neuromodulation,
fester Topologie, Rückmeldung und Homöostase sowie 64 mal 64
Helligkeitseingänge und 256 Kernzellen.

* Der reguläre räumliche Kern.
* Vier gemischte Teile mit je einer Brücke pro Zelle.
* Vier Teile mit je vier Schichten und einer Brücke pro Zelle.
* Vier Teile mit je vier Zellgruppen und einer Brücke pro Zelle.
  Dies ist die Schaltung aus dem ersten Gastversuch.

Jeweils ein Netz verwendet die direkte Speicherung der
automatischen Dreifaktorregel und sein Gegenstück die
vorhandene Dreifaktorregel mit Akkumulation. Es gibt
192 Messungen zusätzlich zu den beiden Gegenproben auf
Start 42. Die Paarung erfolgt innerhalb derselben Schaltung
und desselben Starts.

## Vorab festgelegte Auswertung

Zuerst prüfen wir die Zellgruppen aus dem Gastversuch und
den räumlichen Kern. Wir sprechen in der jeweiligen Schaltung
von einem häufigen vollständigen Rundungsverlust bei diesem
Bild, wenn mindestens zwölf von 24 Starts alle Bedingungen
erfüllen.

1. Direkte Speicherung und Akkumulation erhalten an denselben
   Kontakten dieselben positiven und negativen Summen und
   Anzahlen an Aufträgen. Mindestens ein Beitrag ist ungleich null.
2. Direkt ändert sich kein Gewicht. Kein Beitrag wird durch
   eine Gewichtsgrenze abgeschnitten. Die Rundung erklärt die
   gesamte angeforderte Änderung je Kontakt bis auf 10⁻¹².
3. Bei Akkumulation hat am Ende mindestens ein Kontakt ein
   anderes Gewicht als am Anfang.

Die beiden weiteren Schaltungen dienen der Beschreibung.
Wir berichten auch, wie oft ohne lokale Lernaufträge gar
keine Änderung zu erwarten ist und wie oft direkte Änderungen
auftreten. Für alle vier Schaltungen vergleichen wir die
vollständigen Impulsfolgen mit Identität und Zeitpunkt sowie
die ausgegebenen Tasten zwischen den beiden Verfahren.
Die Stichprobe variiert die Anfangswerte bei genau einem
Bild. Ein Schluss auf andere Bilder, längere Übung oder den
Erwerb einer richtigen Zielbewegung ist damit nicht möglich.
