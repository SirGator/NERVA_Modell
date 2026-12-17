# LR-0090-H · Vorabplan für eine mildere Dosisänderung

Die [erste Afferenzstudie](../afferent/README.md) zeigte bei einer
Viertelung der positiven Projektion häufig ausbleibende Motorquoren.
Dieser neue Pilot prüft, ob eine kleinere Verringerung bei gestreuten
Laufzeiten die Auswahl einer einzigen frühen Gruppe erleichtert.
Die bisherigen Versuchsarme, Schwellen und Ergebnisse bleiben erhalten.

## Faktoren und Einheiten

Vier frische Netzstarts 91041–91044 werden mit allen sechs
48-Schritt-Bildfolgen des Basisarms aus dem
[Debian-Aktionskopieversuch](../../baby1_action_copy/README.md)
gekreuzt. Diese Aufnahmen wurden in der ersten Afferenzstudie
nicht eingesetzt. Die drei ursprünglichen Netzstarts erzeugten
je eine Farb- und eine Formgeschichte. Die Startdarstellungen
und die Gastumgebung sind mit früheren Versuchen verwandt.
Nur die RGB-Folge gelangt in das Modell.

Das plastische Hauptnetz arbeitet mit schneller, früh ausgelöster
Hemmung, voller Stärke und gleichen 440 µs Laufzeit. Vor Schritt
1, 12, 24, 36 und 48 erhält jede von sechs verworfenen Kopien mit
eingefrorenen Gewichten dasselbe aktuelle Bild. Die Ausgangslage
umfasst alle bisherigen Aktivitäten und Gewichte. Variiert werden nur
die erregenden Verbindungen vom Assoziationsgewebe zu den Motorzellen.

* Faktoren 1, 0,875 und 0,75 auf den aktuellen Betrag.
* Laufzeit konstant 440 µs oder wie im ersten Pilot anatomisch
  symmetrisch verteilt über 80 bis 800 µs je Ziel.

Zahl und Identität der tatsächlich zugestellten Pakete werden je
Synapse geprüft. Nach Verrechnung der geplanten Laufzeit muss die
Emissionszeit übereinstimmen. Negative Assoziationspakete bleiben
unverändert. Für positive Amplituden gilt wegen der zweifachen
f32-Rundung eine relative Toleranz von 0,0000003. Gleicher Faktor
muss bei beiden Zeitplänen identische Einzelamplituden ergeben.
Verletzungen dieser Bedingungen sind technische Fehler. Es gibt
keine vorausgewählte Teilmenge erfolgreicher oder aktiver Fälle.

## Kriterium

Primär ist der Faktor **0,875 mit Streuung** gegenüber voller Stärke
mit Streuung. Die Hypothese erfordert mindestens zehn zusätzliche
Prozentpunkte isolierter Quoren und ein gepaartes 95-%-Intervall
oberhalb null. Gegenüber voller Stärke und gleicher Laufzeit sind
zugleich mindestens 20 Punkte verlangt. Warten darf gegenüber
keiner dieser beiden Kontrollen um mehr als zehn Punkte steigen.
Weder Faktor 0,75 noch ein nachträglicher Armwechsel kann diese
Entscheidung ersetzen.

Das erste Quorum aus zwei unterschiedlichen Motorzellen ist isoliert,
wenn bis einschließlich 390 µs danach kein zweites Gruppenquorum
eintritt. Gleichstand und kein Quorum zählen als Warten und
Misserfolg. Bei allen vier späteren Messpunkten werden sowohl
Kontexte als auch Zeiten innerhalb jedes Paars aus neuem Netzstart
und Aufnahmeseed gemittelt. Das Intervall resampelt beide Faktoren
4.000-mal getrennt. Das erste Bild wird separat ausgewertet.
Die übrigen Bedingungen, zugestellte Amplituden, Abstände und
Ereignisse außerhalb der Refraktärzeit sind Diagnostik.

Der Eingriff betrifft unmittelbar den motorischen Eingang im
Bildreplay. Die Kopien steuern keinen Gast. Weder ein verbessertes
Erlernen der Handlung noch deren Nutzen ist hier prüfbar.
